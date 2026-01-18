from enum import Enum

class TranscriptBackend(str, Enum):
    YT_DLP = "yt-dlp"
    API = "api"  # youtube-transcript-api