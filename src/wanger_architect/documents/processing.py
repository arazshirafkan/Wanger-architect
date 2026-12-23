from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

MAX_PDF_PAGES = 200
MAX_OCR_PAGES = 20
MAX_TEXT_CHARS = 200_000
MAX_IMAGE_PIXELS = 40_000_000


class ProcessingUnavailable(RuntimeError):
    """A local document processing executable is not installed."""


class ProcessingFailed(RuntimeError):
    """A document could not be processed safely."""


@dataclass(frozen=True)
class ProcessingResult:
    status: str
    text: str
    page_count: int | None
    metadata: dict[str, object]


def _command(name: str, args: list[str], *, data: bytes | None = None, timeout: int = 45) -> bytes:
    executable = shutil.which(name)
    if executable is None:
        raise ProcessingUnavailable(f"{name}_unavailable")
    try:
        result = subprocess.run(
            [executable, *args],
            input=data,
            capture_output=True,
            check=False,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise ProcessingFailed("processing_timeout") from exc
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", errors="replace")[:200]
        raise ProcessingFailed("document_processing_failed:" + detail)
    return result.stdout


def _pdf_metadata(data: bytes) -> tuple[int | None, str]:
    with tempfile.TemporaryDirectory(prefix="wanger-doc-") as directory:
        path = Path(directory) / "document.pdf"
        path.write_bytes(data)
        try:
            raw = _command("pdfinfo", [str(path)], timeout=15).decode("utf-8", errors="replace")
            match = re.search(r"^Pages:\s+(\d+)$", raw, re.MULTILINE)
            pages = int(match.group(1)) if match else None
            if pages is not None and pages > MAX_PDF_PAGES:
                raise ProcessingFailed("pdf_page_limit_exceeded")
            page_size = re.search(r"^Page size:\s+(.+)$", raw, re.MULTILINE)
            return pages, page_size.group(1).strip() if page_size else ""
        except ProcessingUnavailable:
            return None, ""


def _ocr_pdf(data: bytes, pages: int | None) -> str:
    with tempfile.TemporaryDirectory(prefix="wanger-ocr-") as directory:
        source = Path(directory) / "source.pdf"
        prefix = Path(directory) / "page"
        source.write_bytes(data)
        limit = min(pages or MAX_OCR_PAGES, MAX_OCR_PAGES)
        _command(
            "pdftoppm",
            ["-f", "1", "-l", str(limit), "-r", "120", "-png", str(source), str(prefix)],
            timeout=60,
        )
        output: list[str] = []
        for image_path in sorted(Path(directory).glob("page-*.png"))[:MAX_OCR_PAGES]:
            output.append(_command(
                "tesseract", [str(image_path), "stdout", "-l", "eng+fas", "--psm", "3"],
                timeout=30,
            ).decode("utf-8", errors="replace"))
        return "\n".join(output)[:MAX_TEXT_CHARS]


def _ocr_image(data: bytes) -> tuple[str, dict[str, object]]:
    try:
        from io import BytesIO

        from PIL import Image

        with Image.open(BytesIO(data)) as image:
            width, height = image.size
            if width * height > MAX_IMAGE_PIXELS:
                raise ProcessingFailed("image_pixel_limit_exceeded")
            image.verify()
    except ProcessingFailed:
        raise
    except Exception as exc:
        raise ProcessingFailed("invalid_image") from exc
    text = _command("tesseract", ["stdin", "stdout", "-l", "eng+fas", "--psm", "3"], data=data)
    return text.decode("utf-8", errors="replace")[:MAX_TEXT_CHARS], {
        "width": width, "height": height, "ocr_engine": "tesseract"
    }


def extract_document(data: bytes, content_type: str, *, run_ocr: bool = True) -> ProcessingResult:
    if content_type == "application/pdf":
        pages, page_size = _pdf_metadata(data)
        try:
            text = _command(
                "pdftotext", ["-layout", "-enc", "UTF-8", "-", "-"],
                data=data, timeout=30,
            ).decode("utf-8", errors="replace")
        except ProcessingUnavailable:
            text = ""
        text = text.replace("\x00", "").strip()[:MAX_TEXT_CHARS]
        ocr_used = False
        if run_ocr and not text:
            try:
                text = _ocr_pdf(data, pages)
                ocr_used = True
            except ProcessingUnavailable:
                return ProcessingResult(
                    "ocr_unavailable", "", pages,
                    {"page_size": page_size, "ocr_engine": "unavailable"},
                )
        status = "extracted" if text else "pending"
        return ProcessingResult(
            status, text, pages,
            {
                "page_size": page_size,
                "ocr_used": ocr_used,
                "ocr_page_limit": MAX_OCR_PAGES if ocr_used else None,
                "ocr_may_be_partial": bool(
                    ocr_used and (pages is None or pages > MAX_OCR_PAGES)
                ),
                "text_truncated": len(text) >= MAX_TEXT_CHARS,
            },
        )
    if content_type.startswith("image/"):
        if not run_ocr:
            return ProcessingResult("pending", "", None, {})
        try:
            text, metadata = _ocr_image(data)
        except ProcessingUnavailable:
            return ProcessingResult("ocr_unavailable", "", None, {"ocr_engine": "unavailable"})
        return ProcessingResult(
            "extracted" if text.strip() else "pending", text.strip(), None, metadata
        )
    raise ProcessingFailed("unsupported_document_type")


def analyze_drawing_text(text: str, page_count: int | None = None) -> dict[str, Any]:
    normalized = text[:MAX_TEXT_CHARS]
    scale = re.search(
        r"(?:scale|sc\.?|مقیاس)\s*[:=]?\s*(1\s*[:/]\s*\d+)",
        normalized, re.IGNORECASE,
    )
    dimensions = re.findall(
        r"(?<!\d)(\d+(?:[.,]\d+)?)\s*(mm|cm|m)\s*[x×]\s*(\d+(?:[.,]\d+)?)\s*(mm|cm|m)",
        normalized, re.IGNORECASE,
    )
    labels = {
        "floor_plan": ("floor plan", " پلان", "پلان"),
        "section": ("section", "مقطع"),
        "elevation": ("elevation", "نما"),
        "detail": ("detail", "جزئیات"),
    }
    lowered = normalized.lower()
    detected = [kind for kind, terms in labels.items() if any(term in lowered for term in terms)]
    room_terms = (
        "living", "bedroom", "kitchen", "bathroom", "living room",
        "اتاق", "آشپزخانه", "سرویس",
    )
    rooms = [term for term in room_terms if term in lowered]
    return {
        "drawing_types": detected,
        "scale": scale.group(1).replace(" ", "") if scale else None,
        "dimension_candidates": [
            {"first": a.replace(",", "."), "first_unit": u1.lower(),
             "second": b.replace(",", "."), "second_unit": u2.lower()}
            for a, u1, b, u2 in dimensions[:30]
        ],
        "room_labels": rooms,
        "page_count": page_count,
        "text_characters": len(normalized),
        "limitations": [
            "Heuristic text/OCR inspection only; no CAD geometry, vector measurement, "
            "layer parsing or scale calibration.",
            "Verify every extracted dimension and label against the original drawing "
            "before design or construction use.",
        ],
    }
