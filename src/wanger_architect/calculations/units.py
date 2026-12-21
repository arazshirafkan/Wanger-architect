"""Explicit unit conversion and locale-neutral numeric input parsing."""

from __future__ import annotations

import math
import re
from typing import Final

LENGTH_TO_METRES: Final = {
    "m": 1.0,
    "cm": 0.01,
    "mm": 0.001,
    "ft": 0.3048,
    "in": 0.0254,
}
AREA_TO_M2: Final = {
    "m2": 1.0,
    "cm2": 0.0001,
    "mm2": 0.000001,
    "ft2": 0.09290304,
}
VOLUME_TO_M3: Final = {
    "m3": 1.0,
    "l": 0.001,
    "ft3": 0.028316846592,
}
_DIGITS = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
    "01234567890123456789",
)


def parse_number(value: float | int | str, *, field: str = "value") -> float:
    if isinstance(value, bool):
        raise ValueError(f"{field} must be a number")
    if isinstance(value, str):
        value = value.translate(_DIGITS).strip()
        # Accept properly grouped Persian thousands separators, but never
        # silently turn malformed input such as "1٬2" into the number 12.
        if "٫" in value and "." in value:
            raise ValueError(f"{field} is ambiguous or invalid")
        pattern = (
            r"[+-]?(?:(?:\d{1,3}(?:٬\d{3})+|\d+)(?:[٫.]\d*)?|[٫.]\d+)"
            r"(?:[eE][+-]?\d+)?"
        )
        if not value or "/" in value or not re.fullmatch(pattern, value):
            raise ValueError(f"{field} is ambiguous or invalid")
        value = value.replace("٬", "").replace("٫", ".")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} is not a valid number") from exc
    if not math.isfinite(number):
        raise ValueError(f"{field} must be finite")
    return number


def positive(value: float | int | str, *, field: str = "value") -> float:
    number = parse_number(value, field=field)
    if number <= 0:
        raise ValueError(f"{field} must be greater than zero")
    return number


def non_negative(value: float | int | str, *, field: str = "value") -> float:
    number = parse_number(value, field=field)
    if number < 0:
        raise ValueError(f"{field} must not be negative")
    return number


def convert_length(value: float, source: str, target: str) -> float:
    if source not in LENGTH_TO_METRES or target not in LENGTH_TO_METRES:
        raise ValueError("Unsupported length unit")
    return value * LENGTH_TO_METRES[source] / LENGTH_TO_METRES[target]


def convert_area(value: float, source: str, target: str) -> float:
    if source not in AREA_TO_M2 or target not in AREA_TO_M2:
        raise ValueError("Unsupported area unit")
    return value * AREA_TO_M2[source] / AREA_TO_M2[target]


def convert_volume(value: float, source: str, target: str) -> float:
    if source not in VOLUME_TO_M3 or target not in VOLUME_TO_M3:
        raise ValueError("Unsupported volume unit")
    return value * VOLUME_TO_M3[source] / VOLUME_TO_M3[target]


def to_metres(value: float | int | str, unit: str, *, field: str) -> float:
    if unit not in LENGTH_TO_METRES:
        raise ValueError(f"Unsupported length unit: {unit}")
    return positive(value, field=field) * LENGTH_TO_METRES[unit]
