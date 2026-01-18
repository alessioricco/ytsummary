from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json

from yt_pipeline.utils.prompt_loader import load_prompt
from yt_pipeline.utils.template import render

# placeholder for now – swap later
def call_llm(prompt: str, meta: dict) -> str:
    """
    Replace this with OpenAI / local LLM / whatever.
    """
    return "MOCK OUTPUT\n\n" + prompt[:500]


class PromptRunner:
    def run(
        self,
        transcript_path: Path,
        prompt_path: Path,
        out_path: Path,
        extra_context: dict | None = None,
        force: bool = False,
    ) -> None:

        if out_path.exists() and not force:
            print(f"Skipping (exists): {out_path}")
            return

        transcript = transcript_path.read_text(encoding="utf-8")

        prompt_def = load_prompt(prompt_path)
        meta = prompt_def["meta"]
        template = prompt_def["template"]

        context = {
            "transcript": transcript,
            **(extra_context or {}),
        }

        rendered_prompt = render(template, context)

        result = call_llm(rendered_prompt, meta)

        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(result, encoding="utf-8")

        meta_path = out_path.with_suffix(".meta.json")
        meta_path.write_text(
            json.dumps(
                {
                    "prompt": prompt_path.name,
                    "model": meta.get("model"),
                    "executed_at": datetime.now(timezone.utc).isoformat(),
                    "input_hash": self._hash(transcript),
                },
                indent=2,
            ),
            encoding="utf-8",
        )

    @staticmethod
    def _hash(text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()