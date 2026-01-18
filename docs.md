

yt — YouTube Transcript & Prompt CLI

yt is a command-line tool to:
	•	download YouTube video transcripts
	•	monitor YouTube channels for new videos
	•	apply prompt-based analysis to transcripts

It is designed to be:
	•	filesystem-first
	•	composable
	•	explicit about failures
	•	backend-agnostic for transcript ingestion

⸻

Installation

From the project root (inside a virtual environment):

pip install -e .

This installs the yt command.

Verify:

yt --help


⸻

Command overview

yt transcript <video>
yt prompt <video_dir> <prompt.md>
yt channel fetch <channel>
yt channel fetch-latest <channel>

Each command does one thing only and can be combined with the others.

⸻

1. Download a transcript

Command

yt transcript <video> [options]

Description

Downloads the transcript (captions) for a single YouTube video and stores it on disk.
	•	<video> can be:
	•	a YouTube URL
	•	a YouTube video ID (11 characters)

The transcript is stored under a directory named after the video ID.

⸻

Basic example

yt transcript dQw4w9WgXcQ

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

(translation support depends on the backend)

⸻

Formatting options

yt transcript dQw4w9WgXcQ \
  --with-timestamps \
  --timestamp-ms \
  --join newline \
  --clean

Options:

Option	Behavior
--with-timestamps	Prefix each line with [HH:MM:SS]
--timestamp-ms	Use millisecond precision
--join space	Join transcript lines with spaces
--join newline	One line per caption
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

Backends:

Backend	Description
yt-dlp (default)	Robust, browser-like extraction
api	Uses youtube-transcript-api


⸻

Failure modes

The command may fail with clear messages if:
	•	transcripts are disabled
	•	no transcript exists
	•	YouTube rate-limits your IP (HTTP 429)

Failures do not create partial files.

⸻

2. Apply a prompt to a transcript

Command

yt prompt <video_dir> <prompt.md> [options]

Description

Applies a Markdown prompt to an existing transcript.

This command does not download anything.
It only reads files from disk.

⸻

Example

yt prompt data/youtube/dQw4w9WgXcQ prompts/summary.md

Creates:

data/youtube/dQw4w9WgXcQ/
├── transcript.en.txt
└── prompt.summary.md


⸻

Transcript selection

By default, the command looks for:

transcript.en.txt

Override with:

yt prompt data/youtube/dQw4w9WgXcQ prompts/summary.md \
  --transcript transcript.it.txt


⸻

Overwrite existing output

yt prompt data/youtube/dQw4w9WgXcQ prompts/summary.md --force

Without --force, existing outputs are preserved.

⸻

3. Fetch transcripts from a channel

Command

yt channel fetch <channel> [options]

Description

Fetches transcripts for all new videos in a YouTube channel.
	•	Videos already present on disk are skipped
	•	Only new videos are processed

⸻

Channel formats supported

<channel> can be:
	•	Channel ID:

UCxxxxxxxxxxxxxxxxxxxxxx


	•	Channel URL
	•	Handle (e.g. @openai)

⸻

Example

yt channel fetch @openai --lang en

Creates:

data/youtube/
└── UCxxxx/
    ├── video_id_1/
    │   └── transcript.en.txt
    └── video_id_2/
        └── transcript.en.txt


⸻

Backend and formatting options

All options from yt transcript apply:

yt channel fetch @openai \
  --backend yt-dlp \
  --lang en \
  --clean \
  --with-timestamps


⸻

Behavior
	•	Uses YouTube RSS feeds
	•	Skips existing video directories
	•	Continues on errors (prints and skips)

At the end:

New videos processed: N


⸻

4. Fetch only the latest video from a channel

Command

yt channel fetch-latest <channel> [options]

Description

Fetches the transcript only for the most recent video in a channel.

If the video already exists on disk, nothing happens.

This command is ideal for:
	•	cron jobs
	•	periodic polling
	•	low-rate ingestion

⸻

Example

yt channel fetch-latest @openai --lang en

Behavior:
	•	If latest video is new → transcript downloaded
	•	If already processed → silent exit

⸻

Recommended workflows

One-off analysis

yt transcript VIDEO_ID
yt prompt data/youtube/VIDEO_ID prompts/summary.md


⸻

Channel monitoring (manual)

yt channel fetch-latest @openai


⸻

Channel monitoring (cron-style)

# every 30 minutes
yt channel fetch-latest @openai --backend yt-dlp


⸻

Design philosophy
	•	Filesystem is the source of truth
	•	Transcript ingestion is best-effort
	•	Prompt execution is deterministic
	•	Backends are explicit, not hidden
	•	Errors fail fast and visibly

⸻

Notes on rate limiting

YouTube may rate-limit or block IPs for transcript requests.

This is an external constraint.
The CLI will surface these errors clearly and will not retry aggressively.

