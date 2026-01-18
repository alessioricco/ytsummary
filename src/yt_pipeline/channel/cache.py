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