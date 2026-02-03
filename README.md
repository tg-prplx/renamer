# LM Studio File Renamer

Rename PDF/DOCX/TXT files based on their content using the LM Studio OpenAI-compatible API.

## Features
- Extracts text from PDF/DOCX/TXT.
- OCR for image-only PDFs.
- Calls LM Studio to suggest a short, relevant filename.
- Sanitizes filenames and avoids collisions.
- Dry-run mode to preview changes.
- Live progress with per-file results.

## Requirements
- Python 3.10+
- LM Studio running locally with an OpenAI-compatible server
  - Default base URL: `http://localhost:1234/v1`
  - Model: `ibm/granite-4-h-tiny`

## Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

If editable install fails in an offline environment, you can run the local launcher instead:

```bash
/Users/prplx/Documents/renamer/pdf-renamer /path/to/files --dry-run
```

## Usage

```bash
pdf-renamer /path/to/pdfs --dry-run
```

Common options:
- `--recursive` - scan subfolders
- `--max-pages 3` - limit pages used for content
- `--max-chars 8000` - limit characters sent to the model
- `--ocr/--no-ocr` - enable OCR for image-only PDFs
- `--ocr-lang rus+eng` - tesseract language(s)
- `--model ibm/granite-4-h-tiny`
- `--base-url http://localhost:1234/v1`
- `--api-key` - optional, LM Studio usually ignores it
- `--workers 4` - parallel workers for faster processing

Example:

```bash
pdf-renamer ./invoices --recursive --max-pages 2 --max-chars 6000
```

## Notes
- Filenames are sanitized to be cross-platform safe.
- If a suggested name already exists, a numeric suffix is added.
- For safety, start with `--dry-run`.
- OCR requires Tesseract and Poppler installed on your system.
  - macOS: `brew install tesseract poppler`
  - Ubuntu: `sudo apt-get install tesseract-ocr poppler-utils`
