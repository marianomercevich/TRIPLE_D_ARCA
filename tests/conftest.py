from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from afip_padron_ms.afip_client import get_afip_client
from afip_padron_ms.main import app


@pytest.fixture
def mock_afip() -> MagicMock:
    client = MagicMock()
    client.RegisterScopeThirteen.getTaxpayerDetails.return_value = {
        "idPersona": 20111111112,
        "razonSocial": "EMPRESA TEST SA",
        "tipoPersona": "JURIDICA",
    }
    return client


@pytest.fixture
def client(mock_afip: MagicMock) -> TestClient:
    app.dependency_overrides[get_afip_client] = lambda: mock_afip
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
