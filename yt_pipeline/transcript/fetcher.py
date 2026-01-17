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

import argparse
import re
import sys
import os
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

from youtube_transcript_api import (
    YouTubeTranscriptApi,
    TranscriptsDisabled,
    NoTranscriptFound,
    CouldNotRetrieveTranscript,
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


def fetch_and_write_transcript(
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

    entries = fetch_transcript(video_id, opts)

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
    return YouTubeTranscriptApi.list_transcripts(video_id)  # legacy


def _fetch_transcript_compat(video_id: str, languages: Optional[List[str]] = None):
    """
    New API: ytt_api.fetch(video_id, languages=[...])
    Old API: YouTubeTranscriptApi.get_transcript(video_id, languages=[...])
    """
    ytt_api = YouTubeTranscriptApi()
    if hasattr(ytt_api, "fetch"):
        if languages:
            return ytt_api.fetch(video_id, languages=languages)
        return ytt_api.fetch(video_id)
    # legacy
    return YouTubeTranscriptApi.get_transcript(video_id, languages=languages) if languages else \
           YouTubeTranscriptApi.get_transcript(video_id)


def fetch_transcript(video_id: str, opts: FetchOptions) -> List[Dict[str, Any]]:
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

    if transcript_obj is None:
        raise NoTranscriptFound(video_id)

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
    return fetched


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


def main() -> None:
    ap = argparse.ArgumentParser(description="Download YouTube transcripts to a text file.")
    ap.add_argument("url_or_id", help="YouTube video URL or 11-char video id.")
    ap.add_argument("--lang", default=None, help="Preferred transcript language code (e.g., en, it).")
    ap.add_argument(
        "--fallback-any",
        action="store_true",
        help="If requested language not found, fall back to any available transcript.",
    )
    ap.add_argument("--translate-to", default=None, help="Translate transcript to this language code.")
    ap.add_argument("--with-timestamps", action="store_true", help="Prefix each line with [HH:MM:SS].")
    ap.add_argument(
        "--timestamp-ms",
        action="store_true",
        help="Use millisecond timestamps (requires --with-timestamps).",
    )
    ap.add_argument("-o", "--outdir", default=None, help="Output directory (default: LOCAL_DATA_PATH/transcript).")
    ap.add_argument(
        "--join",
        choices=["space", "newline"],
        default="newline",
        help="Join transcript lines with spaces or newlines.",
    )
    ap.add_argument("--clean", action="store_true", help="Remove common caption artifacts like [Music].")
    ap.add_argument(
        "--filename",
        default=None,
        help="Output filename (default: <video_id>_<lang_or_auto>.txt).",
    )
    ap.add_argument(
        "--strict-lang",
        action="store_true",
        help="Fail if --lang is not available. Overrides --fallback-any.",
    )

    args = ap.parse_args()
    line_join = " " if args.join == "space" else "\n"

    try:
        video_id = extract_video_id(args.url_or_id)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        sys.exit(2)

    opts = FetchOptions(
        lang=args.lang,
        translate_to=args.translate_to,
        fallback_any=(args.fallback_any and not args.strict_lang),
    )

    try:
        entries = fetch_transcript(video_id, opts)
    except TranscriptsDisabled:
        print("Transcripts are disabled for this video.", file=sys.stderr)
        sys.exit(1)
    except NoTranscriptFound:
        try:
            langs = [t.language_code for t in _list_transcripts_compat(video_id)]
        except Exception:
            langs = []
        if args.lang:
            print(
                f"No transcript found for language '{args.lang}'. "
                + (f"Available: {langs}" if langs else ""),
                file=sys.stderr,
            )
        else:
            print(
                "No transcript found for this video. "
                + (f"Available: {langs}" if langs else ""),
                file=sys.stderr,
            )
        sys.exit(1)
    except CouldNotRetrieveTranscript as e:
        print(f"Could not retrieve transcript: {e}", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error fetching transcript: {e}", file=sys.stderr)
        sys.exit(1)

    text = build_text(
        entries,
        with_timestamps=args.with_timestamps,
        timestamp_ms=args.timestamp_ms,
        line_join=line_join,
        do_clean=args.clean,
    )

    base_path = os.getenv("LOCAL_DATA_PATH", "./data")
    default_outdir = Path(base_path).parent / "transcript"
   
    outdir = Path(args.outdir) if args.outdir else default_outdir
    outdir.mkdir(parents=True, exist_ok=True)

    lang_tag = args.translate_to or args.lang or "auto"
    default_name = f"{video_id}_{lang_tag}.txt"
    filename = safe_filename(args.filename) if args.filename else default_name

    # outpath = outdir / filename
    # if outpath.suffix.lower() != ".txt":
    #     outpath = outpath.with_suffix(".txt")
    # outpath.write_text(text, encoding="utf-8")
    # print(str(outpath))
    
    outpath = fetch_and_write_transcript(
        args.url_or_id,
        outdir,
        lang=args.lang,
        translate_to=args.translate_to,
        fallback_any=args.fallback_any and not args.strict_lang,
        with_timestamps=args.with_timestamps,
        timestamp_ms=args.timestamp_ms,
        join=args.join,
        clean=args.clean,
        filename=args.filename,
    )

    print(outpath)



if __name__ == "__main__":
    main()