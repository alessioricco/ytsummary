# `yt` — YouTube Transcript & Prompt CLI

`yt` is a minimal, composable command-line tool for:

- downloading YouTube video transcripts
- monitoring YouTube channels for new videos
- applying prompt-based analysis to transcripts

It is designed to be **filesystem-first**, **backend-agnostic**, and **explicit about failures**.

This tool does **not** try to hide YouTube’s limitations. Instead, it provides clean, reliable primitives that you can combine into robust workflows.

---

## Features

- 📄 Download transcripts for individual videos
- 📺 Monitor YouTube channels and fetch only new content
- 🧠 Apply reusable Markdown prompts to transcripts
- 🔌 Pluggable transcript backends (`yt-dlp`, API)
- 💾 Deterministic, transparent filesystem layout
- 🧩 Designed to integrate cleanly with LLM pipelines

---

## Installation

Clone the repository and install in editable mode:

```bash
git clone https://github.com/your-org/ytsummary.git
cd ytsummary
python -m venv .venv
source .venv/bin/activate
pip install -e .

Verify installation:

yt --help


⸻

CLI Overview

yt transcript <video>
yt prompt <video_dir> <prompt.md>
yt channel fetch <channel>
yt channel fetch-latest <channel>

Each command does one thing only and can be safely composed with the others.

⸻

1. Download a transcript

Basic usage

yt transcript dQw4w9WgXcQ

Where <video> can be:
	•	a YouTube URL
	•	a YouTube video ID (11 characters)

Creates:

data/youtube/
└── dQw4w9WgXcQ/
    └── transcript.en.txt


⸻

Language selection

yt transcript dQw4w9WgXcQ --lang it

If the requested language is not available:
	•	by default, the tool falls back to any available transcript
	•	use --strict-lang to fail instead

yt transcript dQw4w9WgXcQ --lang it --strict-lang


⸻

Translation

yt transcript dQw4w9WgXcQ --lang en --translate-to fr

Creates:

transcript.fr.txt

(Translation support depends on the backend.)

⸻

Formatting options

yt transcript dQw4w9WgXcQ \
  --with-timestamps \
  --timestamp-ms \
  --join newline \
  --clean

Option	Description
--with-timestamps	Prefix lines with [HH:MM:SS]
--timestamp-ms	Use millisecond precision
--join space	Join transcript into a single paragraph
--join newline	One caption per line
--clean	Remove [Music], [Applause], etc.


⸻

Output directory

yt transcript dQw4w9WgXcQ --out ./my_data

Creates:

my_data/
└── dQw4w9WgXcQ/
    └── transcript.en.txt


⸻

Backend selection

yt transcript dQw4w9WgXcQ --backend yt-dlp
yt transcript dQw4w9WgXcQ --backend api

Backend	Description
yt-dlp (default)	Browser-like extraction, more resilient
api	Uses youtube-transcript-api


⸻

2. Apply a prompt to a transcript

Purpose

This command applies a Markdown prompt to an existing transcript.

It does not download anything.

⸻

Usage

yt prompt <video_dir> <prompt.md>

Example:

yt prompt data/youtube/dQw4w9WgXcQ prompts/summary.md

Creates:

data/youtube/dQw4w9WgXcQ/
├── transcript.en.txt
└── prompt.summary.md


⸻

Transcript selection

By default, the tool looks for:

transcript.en.txt

Override with:

yt prompt data/youtube/dQw4w9WgXcQ prompts/summary.md \
  --transcript transcript.it.txt


⸻

Overwriting outputs

yt prompt data/youtube/dQw4w9WgXcQ prompts/summary.md --force

Without --force, existing outputs are preserved.

⸻

3. Fetch transcripts from a channel

Purpose

Fetch transcripts for all new videos in a YouTube channel.

Already processed videos are skipped automatically.

⸻

Usage

yt channel fetch <channel>

<channel> can be:
	•	a channel ID
	•	a channel URL
	•	a handle (e.g. @openai)

Example:

yt channel fetch @openai --lang en

Creates:

data/youtube/
└── UCxxxx/
    ├── video_id_1/
    │   └── transcript.en.txt
    └── video_id_2/
        └── transcript.en.txt


⸻

Options

All transcript options apply:

yt channel fetch @openai \
  --backend yt-dlp \
  --lang en \
  --clean \
  --with-timestamps

Behavior:
	•	uses YouTube RSS feeds
	•	skips existing video directories
	•	continues on individual failures

⸻

4. Fetch only the latest video

Purpose

Fetch the transcript for only the most recent video in a channel.

If it was already downloaded, nothing happens.

Ideal for cron jobs and low-frequency polling.

⸻

Usage

yt channel fetch-latest <channel>

Example:

yt channel fetch-latest @openai --lang en


⸻

Recommended workflows

One-off analysis

yt transcript VIDEO_ID
yt prompt data/youtube/VIDEO_ID prompts/summary.md


⸻

Channel monitoring (manual)

yt channel fetch-latest @openai


⸻

Channel monitoring (cron)

# every 30 minutes
yt channel fetch-latest @openai --backend yt-dlp


⸻

Filesystem contract

The filesystem is the source of truth.

data/youtube/
└── <channel_id>/
    └── <video_id>/
        ├── transcript.en.txt
        ├── transcript.it.txt
        └── prompt.<name>.md

This makes the tool easy to integrate with:
	•	LLM pipelines
	•	notebooks
	•	batch processing
	•	version control

⸻

Polite usage note (important)

YouTube actively rate-limits transcript and subtitle endpoints.

To avoid unnecessary IP bans or throttling:
	•	avoid running commands in tight loops
	•	do not parallelize transcript downloads
	•	prefer channel fetch-latest over full channel fetches
	•	space requests by minutes, not seconds
	•	avoid aggressive retries

This tool intentionally does not retry aggressively.
If YouTube returns HTTP 429 (Too Many Requests), you should wait before retrying or switch to another network environment.

Responsible usage keeps the tool usable for longer periods.

⸻

Rate limiting & limitations

YouTube may rate-limit or temporarily/permanently block IPs (HTTP 429), especially for subtitles.

This is an external constraint.

If ingestion fails, you can still:
	•	apply prompts to existing transcripts
	•	ingest transcripts from other environments
	•	add ASR (e.g. Whisper) as a future fallback

⸻

Design philosophy
	•	One command = one responsibility
	•	Explicit over clever
	•	Files over databases
	•	Backends are swappable
	•	Failures are visible

⸻

Status
	•	Transcript ingestion: best-effort
	•	Prompt execution: deterministic
	•	LLM integration: intentionally decoupled

⸻

License

MIT 

⸻

This project interacts with YouTube endpoints.
Users are responsible for complying with YouTube’s Terms of Service.
