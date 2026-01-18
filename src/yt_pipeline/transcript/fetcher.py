#!/usr/bin/env python3
"""
yt_transcript.py

Download YouTube transcripts (captions) and save them to a text file.

Compatible with youtube-transcript-api:
- New API (>=1.2.x): YouTubeTranscriptApi().list/.fetch
- Old API (<1.2.x): YouTubeTranscriptApi.list_transcripts/.get_transcript

Install:
  pip install youtube-transcript-api
"""

from __future__ import annotations


import re

from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

from youtube_transcript_api import (
    YouTubeTranscriptApi,
    NoTranscriptFound,
)


VIDEO_ID_PATTERNS = [
    r"(?:v=|/videos/|embed/|youtu\.be/|shorts/)([A-Za-z0-9_-]{11})",
]

# Regex to remove non-speech markers commonly found in captions (case-insensitive)
# Examples: [Music], [Applause], [Laughter], [Inaudible]
CLEANUP_RE = re.compile(
    r"\[(?:music|applause|laughter|inaudible|silence|background.*?|"
    r"instrumental|cheering|gasps|crosstalk|speaker\d+|.*?)\]",
    flags=re.IGNORECASE,
)


def fetch_with_api(
    url_or_id: str,
    out_dir: Path,
    *,
    lang: Optional[str] = None,
    translate_to: Optional[str] = None,
    fallback_any: bool = True,
    with_timestamps: bool = False,
    timestamp_ms: bool = False,
    join: str = "newline",
    clean: bool = True,
    filename: Optional[str] = None,
) -> Path:
    video_id = extract_video_id(url_or_id)

    opts = FetchOptions(
        lang=lang,
        translate_to=translate_to,
        fallback_any=fallback_any,
    )

    entries = fetch_transcript_entries(video_id, opts)

    text = build_text(
        entries,
        with_timestamps=with_timestamps,
        timestamp_ms=timestamp_ms,
        line_join=" " if join == "space" else "\n",
        do_clean=clean,
    )

    out_dir.mkdir(parents=True, exist_ok=True)

    lang_tag = translate_to or lang or "auto"
    name = filename or f"transcript.{lang_tag}.txt"
    path = out_dir / name

    path.write_text(text, encoding="utf-8")
    return path

def extract_video_id(url_or_id: str) -> str:
    s = url_or_id.strip()
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", s):
        return s
    for pat in VIDEO_ID_PATTERNS:
        m = re.search(pat, s)
        if m:
            return m.group(1)
    raise ValueError(f"Could not extract video id from: {url_or_id}")


def format_timestamp(seconds: float, ms: bool = False) -> str:
    if not ms:
        return str(timedelta(seconds=int(seconds)))
    whole = int(seconds)
    millis = int(round((seconds - whole) * 1000))
    if millis >= 1000:
        whole += 1
        millis -= 1000
    return f"{timedelta(seconds=whole)}.{millis:03d}"


def safe_filename(name: str) -> str:
    name = re.sub(r"[^\w\-. ]+", "", name).strip()
    return name or "transcript"


def clean_text(text: str) -> str:
    text = text.replace("\n", " ")
    text = CLEANUP_RE.sub("", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


@dataclass
class FetchOptions:
    lang: Optional[str]
    translate_to: Optional[str]
    fallback_any: bool


def pick_default_transcript(tlist) -> Optional[Any]:
    manuals = [t for t in tlist if getattr(t, "is_manually_created", False)]
    if manuals:
        return manuals[0]
    generated = [t for t in tlist if getattr(t, "is_generated", False)]
    return generated[0] if generated else None


def _list_transcripts_compat(video_id: str):
    """
    New API: ytt_api.list(video_id)
    Old API: YouTubeTranscriptApi.list_transcripts(video_id)
    """
    ytt_api = YouTubeTranscriptApi()
    if hasattr(ytt_api, "list"):
        return ytt_api.list(video_id)  # >=1.2.x
    return YouTubeTranscriptApi.list_transcripts(video_id)  # type: ignore # legacy


def fetch_transcript_entries(video_id: str, opts: FetchOptions) -> List[Dict[str, Any]]:
    """
    Prefer manually-created transcript in requested language; fall back to generated.
    If requested lang is missing and fallback_any=True, pick best available.
    Optionally translate to target language.
    """
    tlist = _list_transcripts_compat(video_id)

    transcript_obj = None

    if opts.lang:
        try:
            transcript_obj = tlist.find_manually_created_transcript([opts.lang])
        except NoTranscriptFound:
            try:
                transcript_obj = tlist.find_generated_transcript([opts.lang])
            except NoTranscriptFound:
                transcript_obj = None

        if transcript_obj is None and opts.fallback_any:
            transcript_obj = pick_default_transcript(tlist)
    else:
        transcript_obj = pick_default_transcript(tlist)

    # if transcript_obj is None:
    #     raise NoTranscriptFound(video_id)
    if transcript_obj is None:
        raise ValueError("No transcript available for requested language(s)") 
    
    if opts.translate_to:
        if not getattr(transcript_obj, "is_translatable", False):
            raise ValueError("Selected transcript is not translatable.")
        try:
            transcript_obj = transcript_obj.translate(opts.translate_to)
        except Exception as e:
            raise ValueError(f"Translation failed: {e}") from e

    fetched = transcript_obj.fetch()

    # New API returns FetchedTranscript with to_raw_data(); old API returns list[dict].
    if hasattr(fetched, "to_raw_data"):
        return fetched.to_raw_data()
    return fetched # type: ignore


def build_text(
    entries: List[Dict[str, Any]],
    with_timestamps: bool,
    timestamp_ms: bool,
    line_join: str,
    do_clean: bool,
) -> str:
    lines: List[str] = []
    for e in entries:
        raw = e.get("text", "")
        text = clean_text(raw) if do_clean else raw.replace("\n", " ").strip()
        if not text:
            continue

        if with_timestamps:
            ts = format_timestamp(float(e.get("start", 0.0)), ms=timestamp_ms)
            lines.append(f"[{ts}] {text}")
        else:
            lines.append(text)

    return line_join.join(lines).strip() + "\n"

