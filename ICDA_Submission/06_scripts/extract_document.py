"""Document extraction helper for the n8n pipeline.

Reads a single file (PDF, DOCX, or plain text) and emits one line of JSON to
stdout with the schema:

    {
      "filename": str,
      "file_type": "pdf" | "docx" | "txt" | "unknown",
      "extracted_text": str,
      "page_count": int,
      "image_count": int,
      "images_base64": [str, ...]   # only when --include-images is set
    }

This script is invoked from the n8n `Execute Command` node:

    python scripts/extract_document.py "<path>"

Optional flag `--include-images` extracts embedded PDF images as base64 PNG
strings, ready to be passed to Gemini Vision (bonus challenge).
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import sys
from pathlib import Path

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tif", ".tiff"}


def _emit_json(payload: dict) -> None:
    """Write one JSON line to stdout (UTF-8) for n8n Execute Command."""
    stdout = sys.stdout
    if isinstance(stdout, io.TextIOWrapper):
        stdout.reconfigure(encoding="utf-8")
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def _extract_pdf(path: Path, include_images: bool) -> dict:
    try:
        import fitz  # PyMuPDF
    except ImportError as exc:
        raise SystemExit(
            "PyMuPDF is required for PDF extraction. Install: pip install pymupdf"
        ) from exc

    doc = fitz.open(path)
    chunks: list[str] = []
    images_b64: list[str] = []
    image_count = 0

    for page in doc:
        chunks.append(str(page.get_text("text")))
        if include_images:
            for img in page.get_images(full=True):
                xref = img[0]
                pix = fitz.Pixmap(doc, xref)
                if pix.n - pix.alpha >= 4:  # CMYK → RGB
                    pix = fitz.Pixmap(fitz.csRGB, pix)
                images_b64.append(base64.b64encode(pix.tobytes("png")).decode("ascii"))
                image_count += 1
                pix = None
        else:
            image_count += len(page.get_images(full=True))

    return {
        "extracted_text": "\n".join(chunks).strip(),
        "page_count": doc.page_count,
        "image_count": image_count,
        "images_base64": images_b64,
    }


def _extract_docx(path: Path) -> dict:
    try:
        from docx import Document
    except ImportError as exc:
        raise SystemExit(
            "python-docx is required for DOCX extraction. Install: pip install python-docx"
        ) from exc

    doc = Document(str(path))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    return {
        "extracted_text": "\n".join(paragraphs).strip(),
        "page_count": 0,
        "image_count": 0,
        "images_base64": [],
    }


def _extract_txt(path: Path) -> dict:
    text = path.read_text(encoding="utf-8", errors="replace")
    return {
        "extracted_text": text.strip(),
        "page_count": 0,
        "image_count": 0,
        "images_base64": [],
    }


def extract(path: Path, include_images: bool = False) -> dict:
    ext = path.suffix.lower()
    if ext in IMAGE_EXTENSIONS:
        raise ValueError(
            f"Image file ({ext}) is not supported by text extraction. "
            "Use PDF/DOCX/TXT, or implement Gemini Vision (project bonus)."
        )
    if ext == ".pdf":
        file_type = "pdf"
        result = _extract_pdf(path, include_images)
    elif ext == ".docx":
        file_type = "docx"
        result = _extract_docx(path)
    elif ext in {".txt", ".md", ".log"}:
        file_type = "txt"
        result = _extract_txt(path)
    else:
        file_type = "unknown"
        result = _extract_txt(path)

    result.update(
        {
            "filename": path.name,
            "file_type": file_type,
            "size_bytes": path.stat().st_size,
        }
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract text from a document.")
    parser.add_argument("path", help="Absolute path to the document.")
    parser.add_argument(
        "--include-images",
        action="store_true",
        help="Also emit base64 PNGs of embedded PDF images for Gemini Vision.",
    )
    args = parser.parse_args()

    path = Path(args.path)
    if not path.exists():
        print(json.dumps({"error": f"file not found: {path}"}), file=sys.stderr)
        return 2

    try:
        result = extract(path, include_images=args.include_images)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"error": str(exc), "filename": path.name}), file=sys.stderr)
        return 1

    # n8n parses stdout as JSON. Use compact form on a single line (UTF-8).
    _emit_json(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
