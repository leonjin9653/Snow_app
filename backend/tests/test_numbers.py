import pytest

from collectors.numbers import first_amount


@pytest.mark.parametrize("text, expected", [
    ("45cm", 45),
    ("45 cm", 45),
    ("Base Depth: 0", 0),
    ("2.5cm", 3),
    ("0.4 cm", 0),
    ("0.5 cm", 1),
    ("10-15cm", 10),
    ("10 – 15 cm", 10),
    ("10 to 15 cm", 10),
    ("1,200cm", None),
    ("2,5 cm", None),
    ("Base: 45cm, 12 runs", 45),
    ("N/A", None),
    ("", None),
    (None, None),
])
def test_first_amount(text, expected):
    assert first_amount(text) == expected


def test_unit_must_follow_the_number():
    assert first_amount("Report 2026: 12cm", unit="cm") == 12
    assert first_amount("12 inches", unit="cm") is None
    assert first_amount("12 cms", unit="cm") is None
    assert first_amount("12CM", unit="cm") == 12
