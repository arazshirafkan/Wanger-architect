from io import BytesIO

from PIL import Image, UnidentifiedImageError

from wanger_architect.core.errors import ApplicationError


def sanitize_architectural_image(raw: bytes) -> bytes:
    if not raw:
        raise ApplicationError("ai_image_invalid", "The uploaded image is empty.", 422)
    try:
        with Image.open(BytesIO(raw)) as source:
            unsupported_format = source.format not in {"JPEG", "PNG", "WEBP"}
            if unsupported_format or getattr(source, "is_animated", False):
                raise ApplicationError(
                    "ai_image_format_unsupported",
                    "Only static JPEG, PNG, and WebP images are supported.",
                    415,
                )
            if source.width <= 0 or source.height <= 0 or source.width * source.height > 25_000_000:
                raise ApplicationError(
                    "ai_image_dimensions_too_large",
                    "Image dimensions exceed the safety limit.",
                    413,
                )
            source.load()
            cleaned = source.convert("RGB")
            cleaned.thumbnail((2048, 2048))
            buffer = BytesIO()
            # Re-encoding removes EXIF, GPS, comments, and other source metadata.
            cleaned.save(buffer, format="JPEG", quality=85, optimize=True)
            return buffer.getvalue()
    except ApplicationError:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ApplicationError(
            "ai_image_invalid", "The uploaded file is not a valid supported image.", 422
        ) from exc
