from pathlib import Path
from typing import Optional
from yt_pipeline.transcript.backends import TranscriptBackend
from yt_pipeline.transcript.yt_dlp_fetcher import fetch_with_ytdlp
from yt_pipeline.transcript.fetcher import fetch_with_api


def fetch_transcript(
    video: str,
    out_dir: Path,
    *,
    backend: TranscriptBackend,
    lang: Optional[str] = None,
    translate_to: Optional[str] = None,
    fallback_any: bool = True,
    with_timestamps: bool = False,
    timestamp_ms: bool = False,
    join: str = "newline",
    clean: bool = True,
    filename: Optional[str] = None,
) -> Path:

    if backend == TranscriptBackend.YT_DLP:
        # yt-dlp ignores unsupported features by design
        return fetch_with_ytdlp(
            video,
            out_dir,
            lang=lang,
        )

    if backend == TranscriptBackend.API:
        return fetch_with_api(
            url_or_id=video,
            out_dir=out_dir,
            lang=lang,
            translate_to=translate_to,
            fallback_any=fallback_any,
            with_timestamps=with_timestamps,
            timestamp_ms=timestamp_ms,
            join=join,
            clean=clean,
            filename=filename,
        )

    raise ValueError(f"Unsupported backend: {backend}")