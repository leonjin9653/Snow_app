"""Read amounts like '12cm', '2.5 cm' or '10-15cm' out of scraped text."""

import re
from decimal import ROUND_HALF_UP, Decimal

_NUMBER = r"\d+(?:[.,]\d+)?"
_RANGE_TAIL = rf"(?:\s*(?:-|–|to)\s*{_NUMBER})?"


def first_amount(text: str | None, unit: str | None = None) -> int | None:
    """The first number in `text` as a whole number, or None if there isn't a clear one.

    - '2.5 cm' -> 3 (rounded half up; the schema stores whole cm)
    - '10-15cm' -> 10 (a range gives its lower end, the conservative reading)
    - '1,200' or '2,5' -> None (a thousands separator or a decimal comma: ambiguous)
    - With `unit`, only a number followed by that unit counts, e.g. unit="cm".
    """
    if not text:
        return None
    pattern = rf"({_NUMBER}){_RANGE_TAIL}"
    if unit:
        pattern += rf"\s*{re.escape(unit)}\b"
    match = re.search(pattern, text, re.IGNORECASE)
    if match is None:
        return None
    value = match.group(1)
    if "," in value:
        return None
    return int(Decimal(value).quantize(Decimal(1), rounding=ROUND_HALF_UP))
