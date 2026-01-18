from pathlib import Path
import yaml

def load_prompt(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")

    if text.startswith("---"):
        _, fm, body = text.split("---", 2)
        meta = yaml.safe_load(fm) or {}
        template = body.strip()
    else:
        meta = {}
        template = text.strip()

    return {
        "meta": meta,
        "template": template,
    }