from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx


@dataclass(frozen=True)
class LLMConfig:
    base_url: str
    api_key: str | None
    model: str
    timeout_s: float
    temperature: float
    language: str
    min_name_len: int
    max_name_len: int


class LMStudioClient:
    def __init__(self, cfg: LLMConfig) -> None:
        self.cfg = cfg
        self._headers = {}
        if cfg.api_key:
            self._headers["Authorization"] = f"Bearer {cfg.api_key}"

    def suggest_filename(self, content: str, original_name: str) -> str:
        system_prompt = (
            "You rename PDF files based on their content. "
            "Return ONLY a short filename without extension. "
            "Use the specified language. "
            "Avoid any of these characters: \\ / : * ? \" < > |. "
            "No quotes. No extra punctuation. No trailing spaces or dots. "
            "Keep it concise and descriptive."
        )
        user_prompt = (
            f"Language: {self.cfg.language}.\n"
            f"Original filename: {original_name}\n"
            f"Content:\n{content}\n\n"
            f"Return a filename between {self.cfg.min_name_len} and {self.cfg.max_name_len} characters."
        )
        payload = {
            "model": self.cfg.model,
            "temperature": self.cfg.temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        url = self.cfg.base_url.rstrip("/") + "/chat/completions"
        with httpx.Client(timeout=self.cfg.timeout_s) as client:
            response = client.post(url, json=payload, headers=self._headers)
            response.raise_for_status()
            data: dict[str, Any] = response.json()
        try:
            return data["choices"][0]["message"]["content"].strip()
        except Exception as exc:
            raise RuntimeError("Unexpected response format from LM Studio") from exc
