import re

_CUIT_PATTERN = re.compile(r"^\d{11}$")
_CUIT_WEIGHTS = (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)


def normalize_cuit(value: str) -> str:
    return re.sub(r"\D", "", value)


def is_valid_cuit(cuit: str) -> bool:
    if not _CUIT_PATTERN.fullmatch(cuit):
        return False
    digits = [int(ch) for ch in cuit]
    checksum = sum(w * d for w, d in zip(_CUIT_WEIGHTS, digits[:10], strict=True)) % 11
    expected = 11 - checksum
    if expected == 11:
        expected = 0
    elif expected == 10:
        expected = 9
    return digits[10] == expected
