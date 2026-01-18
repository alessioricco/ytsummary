#!/usr/bin/env python3

import argparse
import sys
from pathlib import Path
from yt_pipeline.runner.prompt_runner import PromptRunner
from yt_pipeline.transcript.backends import TranscriptBackend
from yt_pipeline.transcript.fetch import fetch_transcript
from yt_pipeline.transcript.fetcher import extract_video_id

from youtube_transcript_api import (
    TranscriptsDisabled,
    NoTranscriptFound,
    CouldNotRetrieveTranscript,
)

from yt_pipeline.channel.discover import (
    extract_channel_id,
    fetch_channel_videos,
    fetch_latest_video,
)

def cmd_transcript(args: argparse.Namespace) -> None:
    try:
        video_id = extract_video_id(args.video)
    except ValueError as e:
        sys.exit(str(e))

    out_base = Path(args.out).expanduser().resolve()
    video_dir = out_base / video_id

    backend = TranscriptBackend(args.backend)

    try:
        out_path = fetch_transcript(
            video=args.video,
            out_dir=video_dir,
            backend=backend,
            lang=args.lang,
            translate_to=args.translate_to,
            fallback_any=args.fallback_any and not args.strict_lang,
            with_timestamps=args.with_timestamps,
            timestamp_ms=args.timestamp_ms,
            join=args.join,
            clean=args.clean,
        )

    except TranscriptsDisabled:
        sys.exit("Transcripts are disabled for this video.")
    except NoTranscriptFound:
        sys.exit("No transcript found for this video.")
    except CouldNotRetrieveTranscript as e:
        sys.exit(f"Could not retrieve transcript: {e}")
    except Exception as e:
        sys.exit(f"Unexpected error: {e}")

    print(out_path)
    
def cmd_prompt(args: argparse.Namespace) -> None:
    video_dir = Path(args.video_dir).expanduser().resolve()

    if not video_dir.exists():
        sys.exit(f"Video directory not found: {video_dir}")

    transcript_path = video_dir / args.transcript
    if not transcript_path.exists():
        sys.exit(f"Transcript not found: {transcript_path}")

    prompt_path = Path(args.prompt).expanduser().resolve()
    if not prompt_path.exists():
        sys.exit(f"Prompt not found: {prompt_path}")

    prompt_name = prompt_path.stem
    out_path = video_dir / f"prompt.{prompt_name}.md"

    runner = PromptRunner()
    runner.run(
        transcript_path=transcript_path,
        prompt_path=prompt_path,
        out_path=out_path,
        force=args.force,
    )

    print(out_path)


def cmd_channel_fetch(args: argparse.Namespace) -> None:

    out_base = Path(args.out).expanduser().resolve()

    try:
        channel_id = extract_channel_id(
            args.channel,
            cache_base=out_base,
        )
    except ValueError as e:
        sys.exit(str(e))

    out_base = Path(args.out).expanduser().resolve()
    channel_dir = out_base / channel_id
    channel_dir.mkdir(parents=True, exist_ok=True)

    try:
        video_ids = fetch_channel_videos(channel_id)
    except Exception as e:
        sys.exit(f"Failed to fetch channel feed: {e}")

    downloaded = 0
    backend = TranscriptBackend(args.backend)

    for video_id in video_ids:
        video_dir = channel_dir / video_id
        if video_dir.exists():
            continue

        try:
            fetch_transcript(
                video=video_id,
                out_dir=video_dir,
                backend=backend,
                lang=args.lang,
                translate_to=args.translate_to,
                fallback_any=args.fallback_any and not args.strict_lang,
                with_timestamps=args.with_timestamps,
                timestamp_ms=args.timestamp_ms,
                join=args.join,
                clean=args.clean,
            )
            downloaded += 1
            print(f"Downloaded transcript for {video_id}")
        except Exception as e:
            print(f"Skipping {video_id}: {e}")

    print(f"\nNew videos processed: {downloaded}")


def cmd_channel_fetch_latest(args: argparse.Namespace) -> None:
    out_base = Path(args.out).expanduser().resolve()

    try:
        channel_id = extract_channel_id(
            args.channel,
            cache_base=out_base,
        )
    except ValueError as e:
        sys.exit(str(e))

    channel_dir = out_base / channel_id
    channel_dir.mkdir(parents=True, exist_ok=True)

    try:
        video_id = fetch_latest_video(channel_id)
    except Exception as e:
        sys.exit(f"Failed to fetch channel feed: {e}")

    if not video_id:
        print("No videos found in channel.")
        return

    video_dir = channel_dir / video_id
    if video_dir.exists():
        # already processed
        return
    backend = TranscriptBackend(args.backend)
    try:
        fetch_transcript(
            video=video_id,
            out_dir=video_dir,
            backend=backend,
            lang=args.lang,
            translate_to=args.translate_to,
            fallback_any=args.fallback_any and not args.strict_lang,
            with_timestamps=args.with_timestamps,
            timestamp_ms=args.timestamp_ms,
            join=args.join,
            clean=args.clean,
        )
        print(f"Downloaded transcript for {video_id}")
    except Exception as e:
        sys.exit(f"Failed to fetch transcript: {e}")


def main() -> None:
    ap = argparse.ArgumentParser(prog="yt", description="YouTube transcript utilities")
    sub = ap.add_subparsers(dest="command", required=True)

    # ---------------- transcript ----------------
    t = sub.add_parser("transcript", help="Download transcript for a video")
    t.add_argument("video", help="YouTube URL or video ID")
    t.add_argument("--lang", help="Preferred transcript language (e.g. en, it)")
    t.add_argument("--translate-to", help="Translate transcript to language code")
    t.add_argument(
        "--fallback-any",
        action="store_true",
        help="Fallback to any available transcript if preferred lang is missing",
    )
    t.add_argument(
        "--strict-lang",
        action="store_true",
        help="Fail if --lang is not available",
    )
    t.add_argument(
        "--with-timestamps",
        action="store_true",
        help="Prefix each line with [HH:MM:SS]",
    )
    t.add_argument(
        "--timestamp-ms",
        action="store_true",
        help="Use millisecond timestamps",
    )
    t.add_argument(
        "--join",
        choices=["space", "newline"],
        default="newline",
        help="Join transcript lines",
    )
    t.add_argument(
        "--clean",
        action="store_true",
        help="Remove caption artifacts like [Music]",
    )
    t.add_argument(
        "--out",
        default="./data/youtube",
        help="Base output directory",
    )
    t.add_argument(
        "--backend",
        choices=[b.value for b in TranscriptBackend],
        default=TranscriptBackend.YT_DLP.value,
        help="Transcript backend to use (default: yt-dlp)",
    )
    t.set_defaults(func=cmd_transcript)

    # ---------------- prompt ----------------
    p = sub.add_parser("prompt", help="Apply a prompt to a video transcript")
    p.add_argument("video_dir", help="Directory containing transcript")
    p.add_argument("prompt", help="Prompt markdown file")
    p.add_argument(
        "--transcript",
        default="transcript.en.txt",
        help="Transcript filename inside video_dir",
    )
    p.add_argument("--force", action="store_true")

    p.set_defaults(func=cmd_prompt)

    # ---------------- channel fetch ----------------
    c = sub.add_parser("channel", help="Channel operations")
    csub = c.add_subparsers(dest="subcommand", required=True)

    f = csub.add_parser("fetch", help="Fetch new videos from a channel")
    f.add_argument("channel", help="Channel ID or URL")
    f.add_argument("--lang", help="Preferred transcript language")
    f.add_argument("--translate-to", help="Translate transcript to language code")
    f.add_argument("--fallback-any", action="store_true")
    f.add_argument("--strict-lang", action="store_true")
    f.add_argument("--with-timestamps", action="store_true")
    f.add_argument("--timestamp-ms", action="store_true")
    f.add_argument("--join", choices=["space", "newline"], default="newline")
    f.add_argument("--clean", action="store_true")
    f.add_argument("--out", default="./data/youtube")
    f.add_argument(
        "--backend",
        choices=[b.value for b in TranscriptBackend],
        default=TranscriptBackend.YT_DLP.value,
        help="Transcript backend to use (default: yt-dlp)",
    )


    f.set_defaults(func=cmd_channel_fetch)

    # ---------------- channel fetch latest ----------------
    l = csub.add_parser("fetch-latest", help="Fetch latest video only")
    l.add_argument("channel", help="Channel ID, URL, or @handle")
    l.add_argument("--lang", help="Preferred transcript language")
    l.add_argument("--translate-to", help="Translate transcript to language code")
    l.add_argument("--fallback-any", action="store_true")
    l.add_argument("--strict-lang", action="store_true")
    l.add_argument("--with-timestamps", action="store_true")
    l.add_argument("--timestamp-ms", action="store_true")
    l.add_argument("--join", choices=["space", "newline"], default="newline")
    l.add_argument("--clean", action="store_true")
    l.add_argument("--out", default="./data/youtube")
    l.add_argument(
        "--backend",
        choices=[b.value for b in TranscriptBackend],
        default=TranscriptBackend.YT_DLP.value,
        help="Transcript backend to use (default: yt-dlp)",
    )

    l.set_defaults(func=cmd_channel_fetch_latest)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
