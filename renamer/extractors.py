from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader

try:
    from pdf2image import convert_from_path
    from PIL import Image
    import pytesseract

    _OCR_AVAILABLE = True
except Exception:
    _OCR_AVAILABLE = False

try:
    from docx import Document

    _DOCX_AVAILABLE = True
except Exception:
    _DOCX_AVAILABLE = False


@dataclass(frozen=True)
class ExtractorConfig:
    max_pages: int
    max_chars: int
    ocr_enabled: bool
    ocr_lang: str
    force_text_fallback: bool


class ContentExtractor:
    def __init__(self, cfg: ExtractorConfig) -> None:
        self.cfg = cfg

    def extract(self, path: Path) -> str:
        suffix = path.suffix.lower()
        if suffix == ".pdf":
            return self._extract_pdf(path)
        if suffix == ".docx":
            return self._extract_docx(path)
        if suffix == ".txt":
            return self._extract_txt(path)
        if self.cfg.force_text_fallback:
            return self._extract_txt(path)
        raise ValueError(f"Unsupported file type: {path.suffix}")

    def _extract_pdf(self, path: Path) -> str:
        reader = PdfReader(str(path))
        pages = reader.pages[: self.cfg.max_pages]
        parts: list[str] = []
        total = 0
        for page in pages:
            try:
                text = page.extract_text() or ""
            except Exception:
                text = ""
            if text:
                parts.append(text)
                total += len(text)
            if total >= self.cfg.max_chars:
                break
        text = "\n".join(parts)
        if len(text) > self.cfg.max_chars:
            text = text[: self.cfg.max_chars]
        if self.cfg.ocr_enabled and len(text.strip()) < 30:
            ocr_text = self._ocr_pdf(path)
            if ocr_text:
                text = ocr_text
        return text

    def _ocr_pdf(self, path: Path) -> str:
        if not _OCR_AVAILABLE:
            raise RuntimeError("OCR dependencies are missing")
        images: list[Image.Image] = convert_from_path(
            str(path),
            first_page=1,
            last_page=self.cfg.max_pages,
            dpi=200,
        )
        parts: list[str] = []
        total = 0
        for img in images:
            text = pytesseract.image_to_string(img, lang=self.cfg.ocr_lang) or ""
            if text:
                parts.append(text)
                total += len(text)
            if total >= self.cfg.max_chars:
                break
        combined = "\n".join(parts)
        if len(combined) > self.cfg.max_chars:
            combined = combined[: self.cfg.max_chars]
        return combined

    def _extract_docx(self, path: Path) -> str:
        if not _DOCX_AVAILABLE:
            raise RuntimeError("DOCX dependencies are missing")
        doc = Document(str(path))
        parts: list[str] = []
        total = 0
        for para in doc.paragraphs:
            text = (para.text or "").strip()
            if text:
                parts.append(text)
                total += len(text)
            if total >= self.cfg.max_chars:
                break
        combined = "\n".join(parts)
        if len(combined) > self.cfg.max_chars:
            combined = combined[: self.cfg.max_chars]
        return combined

    def _extract_txt(self, path: Path) -> str:
        max_bytes = max(1, self.cfg.max_chars * 4)
        with path.open("rb") as f:
            data = f.read(max_bytes)
        text = data.decode("utf-8", errors="ignore")
        if len(text) > self.cfg.max_chars:
            text = text[: self.cfg.max_chars]
        return text


def iter_files(root: Path, recursive: bool, include_unsupported: bool) -> list[Path]:
    exts = {".pdf", ".docx", ".txt"}
    pattern = "**/*" if recursive else "*"
    files: list[Path] = []
    for path in root.glob(pattern):
        if not path.is_file():
            continue
        if include_unsupported or path.suffix.lower() in exts:
            files.append(path)
    return files


def iter_supported_files(root: Path, recursive: bool) -> list[Path]:
    return iter_files(root, recursive, include_unsupported=False)
