# LM Studio File Renamer

Инструмент для переименования файлов по содержанию с помощью LM Studio (OpenAI‑совместимый API).
Поддерживает `PDF`, `DOCX`, `TXT`, а для сканов PDF — OCR.

## Возможности
- Извлечение текста из `PDF/DOCX/TXT`.
- OCR для image‑PDF.
- Генерация короткого релевантного имени файла через LM Studio.
- Безопасная нормализация имени + защита от коллизий.
- `--dry-run` для предпросмотра.
- Живой прогресс по каждому файлу.
- Параллельная обработка.

## Требования
- Python 3.10+
- LM Studio с OpenAI‑совместимым сервером
  - Base URL по умолчанию: `http://localhost:1234/v1`
  - Модель по умолчанию: `ibm/granite-4-h-tiny`

### OCR (опционально)
Нужно установить Tesseract и Poppler:
- macOS: `brew install tesseract poppler`
- Ubuntu: `sudo apt-get install tesseract-ocr poppler-utils`

## Установка

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

Если `pip install -e .` не работает в офлайн‑среде, используйте локальный лаунчер:

```bash
/Users/prplx/Documents/renamer/pdf-renamer /path/to/files --dry-run
```

## Быстрый старт

```bash
pdf-renamer /path/to/files --dry-run
```

## Параметры
- `--recursive` — обход подкаталогов
- `--max-pages 3` — максимум страниц для анализа (PDF)
- `--max-chars 8000` — максимум символов на файл
- `--ocr/--no-ocr` — включить/отключить OCR
- `--ocr-lang rus+eng` — языки Tesseract
- `--model ibm/granite-4-h-tiny`
- `--base-url http://localhost:1234/v1`
- `--api-key` — опционально, LM Studio обычно игнорирует
- `--workers 4` — количество потоков
- `--force` — проходить по всем файлам и пытаться извлечь текст (best‑effort)

## Пример

```bash
pdf-renamer ./invoices --recursive --max-pages 2 --max-chars 6000 --workers 6
```

## Заметки
- Имя файла нормализуется для совместимости между ОС.
- При совпадении имени добавляется суффикс.
- Для безопасности используйте `--dry-run` перед реальным применением.
