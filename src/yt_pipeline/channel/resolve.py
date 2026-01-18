from pathlib import Path
import re
import requests
from yt_pipeline.channel.cache import ChannelCache

CHANNEL_ID_RE = re.compile(r'"channelId":"(UC[a-zA-Z0-9_-]{22})"')


def resolve_handle_to_channel_id(
    handle: str,
    *,
    cache_base: Path,
) -> str:
    if not handle.startswith("@"):
        raise ValueError("Handle must start with @")

    cache = ChannelCache(cache_base)
    cached = cache.get(handle)
    if cached:
        return cached

    url = f"https://www.youtube.com/{handle}"
    r = requests.get(url, timeout=10)
    r.raise_for_status()

    m = CHANNEL_ID_RE.search(r.text)
    if not m:
        raise RuntimeError(f"Could not resolve channel ID for {handle}")

    channel_id = m.group(1)
    cache.set(handle, channel_id)
    return channel_id