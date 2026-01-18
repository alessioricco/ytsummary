from pathlib import Path
import yt_dlp
import re

VTT_TIMESTAMP_RE = re.compile(r"\d+:\d+:\d+\.\d+ --> .*")


def vtt_to_text(vtt_path: Path) -> str:
    lines = []
    for line in vtt_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("WEBVTT"):
            continue
        if VTT_TIMESTAMP_RE.match(line):
            continue
        lines.append(line)
    return " ".join(lines)


def fetch_with_ytdlp(
    video_id: str,
    out_dir: Path,
    *,
    lang: str | None,
) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)

    ydl_opts = {
        "skip_download": True,
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitleslangs": [lang] if lang else ["en"],
        "subtitlesformat": "vtt",
        "outtmpl": str(out_dir / "%(id)s"),
        "quiet": True,
        "no_warnings": True,
        "sleep_interval": 30,
        "max_sleep_interval": 120,
        "retries": 1,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:  # type: ignore
        ydl.download([video_id])

    # find downloaded VTT
    candidates = list(out_dir.glob("*.vtt"))
    if not candidates:
        raise RuntimeError("No subtitles found via yt-dlp")

    vtt_path = candidates[0]
    text = vtt_to_text(vtt_path)

    txt_path = out_dir / f"transcript.{lang or 'auto'}.txt"
    txt_path.write_text(text, encoding="utf-8")

    return txt_path
