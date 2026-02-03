from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Config:
    input_dir: Path
    recursive: bool
    dry_run: bool
    max_pages: int
    max_chars: int
    ocr_enabled: bool
    ocr_lang: str
    force: bool
    model: str
    base_url: str
    api_key: str | None
    timeout_s: float
    temperature: float
    language: str
    min_name_len: int
    max_name_len: int
    workers: int
