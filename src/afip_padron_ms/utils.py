import re

_CUIT_PATTERN = re.compile(r"^\d{11}$")


def normalize_cuit(value: str) -> str:
    return re.sub(r"\D", "", value)


def is_valid_cuit(cuit: str) -> bool:
    return bool(_CUIT_PATTERN.fullmatch(cuit))
