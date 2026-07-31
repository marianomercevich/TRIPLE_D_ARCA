import pytest

from afip_padron_ms.utils import is_valid_cuit, normalize_cuit


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("20111111112", "20111111112"),
        ("20-11111111-2", "20111111112"),
        ("20 11111111 2", "20111111112"),
    ],
)
def test_normalize_cuit(raw: str, expected: str):
    assert normalize_cuit(raw) == expected


@pytest.mark.parametrize(
    ("cuit", "valid"),
    [
        ("20111111112", True),
        ("20111111113", False),
        ("123", False),
        ("2011111111a", False),
    ],
)
def test_is_valid_cuit(cuit: str, valid: bool):
    assert is_valid_cuit(cuit) is valid
