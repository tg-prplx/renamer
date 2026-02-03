from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

from .config import Config
from .llm import LLMConfig, LMStudioClient
from .models import RenameAction, RenameEvent
from .extractors import ContentExtractor, ExtractorConfig
from .sanitize import ensure_min_length, sanitize_filename


@dataclass(frozen=True)
class RenameResult:
    actions: list[RenameAction]
    skipped: list[Path]


class Renamer:
    def __init__(self, cfg: Config) -> None:
        self.cfg = cfg
        self.extractor = ContentExtractor(
            ExtractorConfig(
                max_pages=cfg.max_pages,
                max_chars=cfg.max_chars,
                ocr_enabled=cfg.ocr_enabled,
                ocr_lang=cfg.ocr_lang,
                force_text_fallback=cfg.force,
            )
        )
        self.llm = LMStudioClient(
            LLMConfig(
                base_url=cfg.base_url,
                api_key=cfg.api_key,
                model=cfg.model,
                timeout_s=cfg.timeout_s,
                temperature=cfg.temperature,
                language=cfg.language,
                min_name_len=cfg.min_name_len,
                max_name_len=cfg.max_name_len,
            )
        )

    def build_actions(
        self, files: Iterable[Path], on_event: Optional[Callable[[RenameEvent], None]] = None
    ) -> RenameResult:
        actions: list[RenameAction] = []
        skipped: list[Path] = []
        used_names_by_folder: dict[Path, set[str]] = {}
        for path in files:
            status, name_or_msg = self._analyze_file(path)
            if status == "error":
                skipped.append(path)
                self._emit(on_event, RenameEvent("error", path, None, name_or_msg))
                continue
            if status == "skipped":
                skipped.append(path)
                self._emit(on_event, RenameEvent("skipped", path, None, name_or_msg))
                continue
            folder_used = used_names_by_folder.setdefault(path.parent, set())
            final_name = self._unique_name(name_or_msg, folder_used, path.parent, path.suffix)
            folder_used.add(final_name)
            target = path.with_name(final_name + path.suffix)
            if target == path:
                skipped.append(path)
                self._emit(on_event, RenameEvent("skipped", path, None, "unchanged"))
                continue
            actions.append(RenameAction(source=path, target=target))
            self._emit(on_event, RenameEvent("planned", path, target, None))
        return RenameResult(actions=actions, skipped=skipped)

    def apply(self, actions: Iterable[RenameAction], dry_run: bool) -> None:
        for action in actions:
            if dry_run:
                continue
            action.source.rename(action.target)

    def run(
        self, files: Iterable[Path], dry_run: bool, on_event: Optional[Callable[[RenameEvent], None]] = None
    ) -> RenameResult:
        actions: list[RenameAction] = []
        skipped: list[Path] = []
        used_names_by_folder: dict[Path, set[str]] = {}
        files_list = list(files)
        max_workers = max(1, self.cfg.workers)
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_path = {executor.submit(self._analyze_file, path): path for path in files_list}
            for future in as_completed(future_to_path):
                path = future_to_path[future]
                try:
                    status, name_or_msg = future.result()
                except Exception:
                    skipped.append(path)
                    self._emit(on_event, RenameEvent("error", path, None, "analyze-failed"))
                    continue
                if status == "error":
                    skipped.append(path)
                    self._emit(on_event, RenameEvent("error", path, None, name_or_msg))
                    continue
                if status == "skipped":
                    skipped.append(path)
                    self._emit(on_event, RenameEvent("skipped", path, None, name_or_msg))
                    continue
                folder_used = used_names_by_folder.setdefault(path.parent, set())
                final_name = self._unique_name(name_or_msg, folder_used, path.parent, path.suffix)
                folder_used.add(final_name)
                target = path.with_name(final_name + path.suffix)
                if target == path:
                    skipped.append(path)
                    self._emit(on_event, RenameEvent("skipped", path, None, "unchanged"))
                    continue
                action = RenameAction(source=path, target=target)
                try:
                    if not dry_run:
                        action.source.rename(action.target)
                    actions.append(action)
                    status_label = "planned" if dry_run else "renamed"
                    self._emit(on_event, RenameEvent(status_label, path, target, None))
                except Exception:
                    skipped.append(path)
                    self._emit(on_event, RenameEvent("error", path, None, "rename-failed"))
        return RenameResult(actions=actions, skipped=skipped)

    def _unique_name(self, base: str, used_names: set[str], folder: Path, suffix: str) -> str:
        if base not in used_names and not (folder / f"{base}{suffix}").exists():
            return base
        i = 1
        while True:
            candidate = f"{base} {i:02d}"
            if candidate not in used_names and not (folder / f"{candidate}{suffix}").exists():
                return candidate
            i += 1

    @staticmethod
    def _emit(on_event: Optional[Callable[[RenameEvent], None]], event: RenameEvent) -> None:
        if on_event is not None:
            on_event(event)

    def _analyze_file(self, path: Path) -> tuple[str, str]:
        try:
            content = self.extractor.extract(path)
        except ValueError:
            if self.cfg.force:
                return ("skipped", "unsupported")
            return ("error", "unsupported")
        except Exception as exc:
            msg = "extract-failed"
            if "OCR dependencies" in str(exc):
                msg = "ocr-deps-missing"
            if "DOCX dependencies" in str(exc):
                msg = "docx-deps-missing"
            return ("error", msg)
        if not content.strip():
            return ("skipped", "no-text")
        try:
            suggestion = self.llm.suggest_filename(content, path.stem)
        except Exception:
            return ("error", "llm-failed")
        cleaned = sanitize_filename(suggestion, self.cfg.max_name_len)
        cleaned = ensure_min_length(cleaned, self.cfg.min_name_len)
        if not cleaned:
            return ("skipped", "invalid-name")
        return ("ok", cleaned)
