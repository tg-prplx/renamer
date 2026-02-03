from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn, TimeElapsedColumn

from .config import Config
from .extractors import iter_files, iter_supported_files
from .rename import Renamer

app = typer.Typer(add_completion=False, help="Rename PDF/DOCX/TXT files using LM Studio API.")
console = Console()


@app.command()
def main(
    input_dir: Path = typer.Argument(..., exists=True, file_okay=False, dir_okay=True),
    recursive: bool = typer.Option(False, "--recursive", help="Scan subfolders."),
    dry_run: bool = typer.Option(False, "--dry-run", help="Preview changes without renaming."),
    max_pages: int = typer.Option(3, "--max-pages", min=1, max=50),
    max_chars: int = typer.Option(8000, "--max-chars", min=500, max=50000),
    ocr_enabled: bool = typer.Option(True, "--ocr/--no-ocr", help="Enable OCR for image-only PDFs."),
    ocr_lang: str = typer.Option("rus+eng", "--ocr-lang", help="Tesseract language(s)."),
    force: bool = typer.Option(
        False,
        "--force",
        help="Process all files and skip unsupported ones instead of filtering them out.",
    ),
    model: str = typer.Option("ibm/granite-4-h-tiny", "--model"),
    base_url: str = typer.Option("http://localhost:1234/v1", "--base-url"),
    api_key: Optional[str] = typer.Option(None, "--api-key"),
    timeout_s: float = typer.Option(60.0, "--timeout"),
    temperature: float = typer.Option(0.2, "--temperature"),
    language: str = typer.Option("the same language as the content", "--language"),
    min_name_len: int = typer.Option(4, "--min-name-len"),
    max_name_len: int = typer.Option(80, "--max-name-len"),
    workers: int = typer.Option(4, "--workers", min=1, max=32),
) -> None:
    cfg = Config(
        input_dir=input_dir,
        recursive=recursive,
        dry_run=dry_run,
        max_pages=max_pages,
        max_chars=max_chars,
        ocr_enabled=ocr_enabled,
        ocr_lang=ocr_lang,
        force=force,
        model=model,
        base_url=base_url,
        api_key=api_key,
        timeout_s=timeout_s,
        temperature=temperature,
        language=language,
        min_name_len=min_name_len,
        max_name_len=max_name_len,
        workers=workers,
    )

    files = list(iter_files(cfg.input_dir, cfg.recursive, include_unsupported=cfg.force))
    if not files:
        console.print("No supported files found.")
        raise typer.Exit(code=1)

    renamer = Renamer(cfg)

    errors = 0

    def on_event(event) -> None:
        nonlocal errors
        if event.status == "error":
            errors += 1
            console.print(f"[red]ERROR[/red] {event.source} ({event.message})")
            return
        if event.status == "skipped":
            console.print(f"[yellow]SKIP[/yellow] {event.source} ({event.message})")
            return
        label = "PLAN" if event.status == "planned" else "RENAMED"
        console.print(f"[green]{label}[/green] {event.source} -> {event.target}")

    with Progress(
        SpinnerColumn(),
        TextColumn("{task.description}"),
        BarColumn(),
        TextColumn("{task.completed}/{task.total}"),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Processing files", total=len(files))

        def on_event_with_progress(event) -> None:
            on_event(event)
            progress.advance(task)

        result = renamer.run(files, dry_run=dry_run, on_event=on_event_with_progress)

    if not result.actions:
        console.print("No renames to apply.")
        raise typer.Exit(code=0)

    if dry_run:
        console.print(f"Planned {len(result.actions)} rename(s). Skipped {len(result.skipped)}.")
        if errors:
            console.print(f"Errors: {errors}.")
        console.print("Dry-run complete. Re-run without --dry-run to apply changes.")
    else:
        console.print(f"Renamed {len(result.actions)} file(s). Skipped {len(result.skipped)}.")
        if errors:
            console.print(f"Errors: {errors}.")


if __name__ == "__main__":
    app()
