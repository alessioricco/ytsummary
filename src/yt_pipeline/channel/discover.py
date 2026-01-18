from pathlib import Path
from typing import List
import feedparser
import re
from yt_pipeline.channel.resolve import resolve_handle_to_channel_id
from pathlib import Path

CHANNEL_ID_RE = re.compile(r"(UC[a-zA-Z0-9_-]{22})")


def extract_channel_id(channel: str, *, cache_base: Path) -> str:
    if channel.startswith("UC"):
        return channel

    if channel.startswith("@"):
        return resolve_handle_to_channel_id(channel, cache_base=cache_base)

    m = CHANNEL_ID_RE.search(channel)
    if m:
        return m.group(1)

    raise ValueError(
        "Unsupported channel format. Use UCxxxx, @handle, or /channel/ URL."
    )


def fetch_channel_videos(channel_id: str) -> List[str]:
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
    feed = feedparser.parse(url)

    if feed.bozo:
        raise RuntimeError("Failed to parse channel feed")

    video_ids = []
    for entry in feed.entries:
        if "yt_videoid" in entry:
            video_ids.append(entry.yt_videoid)

    return video_ids

def fetch_latest_video(channel_id: str) -> str | None:
    """
    Return the latest video_id for a channel, or None if feed empty.
    """
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
    feed = feedparser.parse(url)

    if feed.bozo or not feed.entries:
        return None

    entry = feed.entries[0]
    return entry.get("yt_videoid") # type: ignore