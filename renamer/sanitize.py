from __future__ import annotations

import re

_ILLEGAL = re.compile(r"[\\/:*?\"<>|]")
_WHITESPACE = re.compile(r"\s+")


def sanitize_filename(name: str, max_len: int) -> str:
    if not name:
        return ""
    cleaned = _ILLEGAL.sub(" ", name)
    cleaned = cleaned.replace("\n", " ").replace("\r", " ").replace("\t", " ")
    cleaned = _WHITESPACE.sub(" ", cleaned).strip(" .")
    if len(cleaned) > max_len:
        cleaned = cleaned[:max_len].rstrip(" .")
    return cleaned


def ensure_min_length(name: str, min_len: int) -> str:
    if len(name) >= min_len:
        return name
    return ""
