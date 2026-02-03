from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RenameSuggestion:
    source: Path
    suggested_name: str
    reason: str | None


@dataclass(frozen=True)
class RenameAction:
    source: Path
    target: Path


@dataclass(frozen=True)
class RenameEvent:
    status: str  # planned | renamed | skipped | error
    source: Path
    target: Path | None
    message: str | None
