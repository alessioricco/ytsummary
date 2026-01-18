Good call. We’ll do two things, cleanly and without breaking anything:
	1.	Add a handle → channel_id cache (filesystem-based, trivial, robust)
	2.	Write user-facing documentation for the CLI commands as a Markdown file

No changes to the command menu. No behavior regressions.

⸻

1️⃣ Add handle → channel_id cache

Design (simple, explicit)
	•	Cache lives on disk
	•	Keyed by handle
	•	Value = channel_id
	•	Used transparently by yt channel fetch

Cache location

data/youtube/.channels/
├── @openai.json
├── @lexfridman.json

Each file contains:

{
  "handle": "@lexfridman",
  "channel_id": "UCxxxx",
  "resolved_at": "2026-01-17T21:10:00Z"
}

This is:
	•	human-readable
	•	inspectable
	•	trivial to delete if needed

⸻

Implementation

File: yt_pipeline/channel/cache.py

from pathlib import Path
from datetime import datetime, timezone
import json


class ChannelCache:
    def __init__(self, base_dir: Path):
        self.dir = base_dir / ".channels"
        self.dir.mkdir(parents=True, exist_ok=True)

    def get(self, handle: str) -> str | None:
        path = self.dir / f"{handle}.json"
        if not path.exists():
            return None

        data = json.loads(path.read_text(encoding="utf-8"))
        return data.get("channel_id")

    def set(self, handle: str, channel_id: str) -> None:
        path = self.dir / f"{handle}.json"
        path.write_text(
            json.dumps(
                {
                    "handle": handle,
                    "channel_id": channel_id,
                    "resolved_at": datetime.now(timezone.utc).isoformat(),
                },
                indent=2,
            ),
            encoding="utf-8",
        )


⸻

Update resolver to use cache

Modify yt_pipeline/channel/resolve.py:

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


⸻

Update extract_channel_id

In yt_pipeline/channel/discover.py:

from yt_pipeline.channel.resolve import resolve_handle_to_channel_id
from pathlib import Path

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


⸻

Update CLI call site

In cmd_channel_fetch (CLI):

out_base = Path(args.out).expanduser().resolve()

try:
    channel_id = extract_channel_id(
        args.channel,
        cache_base=out_base,
    )
except ValueError as e:
    sys.exit(str(e))

That’s it.

⸻

Result
	•	First run with @handle → resolves HTML + caches
	•	All future runs → zero HTTP calls
	•	Cache survives restarts
	•	Fully transparent to user

⸻

2️⃣ User documentation (Markdown)

Create this file:

docs/CLI.md

(or README.md if you prefer)

⸻

docs/CLI.md

# yt — YouTube Transcript & Prompt CLI

`yt` is a small command-line tool for:
- downloading YouTube video transcripts
- applying prompt-based text analysis
- discovering new videos from YouTube channels

It is designed to be:
- simple
- composable
- filesystem-based
- automation-friendly

---

## Installation

From the project root:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

All commands must be run from the project root using:

python -m yt_pipeline.cli.yt ...


⸻

Command overview

yt transcript <video>
yt prompt <video_dir> <prompt.md>
yt channel fetch <channel>
yt channel fetch-latest <channel>]

Each command does one thing and can be composed with the others.

⸻

1. Download a video transcript

yt transcript <video_url_or_id> [options]

Example

python -m yt_pipeline.cli.yt transcript \
  "https://www.youtube.com/watch?v=DMiAF4GjzA4" \
  --lang en \
  --out data/youtube

Output structure

data/youtube/
└── DMiAF4GjzA4/
    └── transcript.en.txt

Options
	•	--lang <code>: preferred transcript language (e.g. en, it)
	•	--translate-to <code>: translate transcript
	•	--fallback-any: use any available transcript if language missing
	•	--with-timestamps
	•	--clean
	•	--out <dir>: base output directory

⸻

2. Apply a prompt to a transcript

yt prompt <video_dir> <prompt.md>

Example

python -m yt_pipeline.cli.yt prompt \
  data/youtube/DMiAF4GjzA4 \
  prompts/summary.md

Output

data/youtube/DMiAF4GjzA4/
├── transcript.en.txt
├── prompt.summary.md
└── prompt.summary.meta.json

Options
	•	--transcript <file>: override transcript filename
	•	--force: overwrite existing output

⸻

3. Fetch new videos from a channel

yt channel fetch <channel>

Supported channel formats
	•	Channel ID: UCxxxx
	•	Channel URL: https://www.youtube.com/channel/UCxxxx
	•	Handle: @lexfridman, @openai

Example

python -m yt_pipeline.cli.yt channel fetch \
  @lexfridman \
  --lang en \
  --out data/youtube

Behavior
	•	Uses YouTube RSS feeds
	•	Downloads transcripts only for new videos
	•	Skips videos already present on disk
	•	Does NOT run prompts automatically

Output structure

data/youtube/
└── UCxxxx/
    ├── video_id_1/
    │   └── transcript.en.txt
    └── video_id_2/
        └── transcript.en.txt

Handle resolution cache

When using @handle, the mapping to channel_id is cached in:

data/youtube/.channels/

This avoids repeated network calls.

⸻

Typical workflows

Fetch → analyse

yt channel fetch @openai
yt prompt data/youtube/UCxxx/* prompts/summary.md

Manual analysis

yt transcript DMiAF4GjzA4
yt prompt data/youtube/DMiAF4GjzA4 prompts/entities.md


⸻

Philosophy
	•	Transcripts are immutable inputs
	•	Prompts are reusable analysis tools
	•	Filesystem is the source of truth
	•	No hidden state, no database required

