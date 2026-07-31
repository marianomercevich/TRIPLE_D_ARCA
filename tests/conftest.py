from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from afip_padron_ms.afip_client import get_afip_client
from afip_padron_ms.config import get_settings
from afip_padron_ms.main import app

API_KEY = "test-api-key"


@pytest.fixture(autouse=True)
def _settings_env(monkeypatch: pytest.MonkeyPatch, tmp_path):
    monkeypatch.setenv("API_KEY", API_KEY)
    monkeypatch.setenv("AFIP_CUIT", "20111111112")
    monkeypatch.setenv("AFIP_CERT_PATH", "./certs/cert.crt")
    monkeypatch.setenv("AFIP_KEY_PATH", "./certs/key.key")
    monkeypatch.setenv("AFIP_PRODUCTION", "false")
    monkeypatch.setenv("ALLOWED_CUITS", "")
    monkeypatch.setenv("ALLOWED_SERVICES", "*")
    monkeypatch.setenv("API_CLIENTS_JSON", "")
    monkeypatch.setenv("IDEMPOTENCY_DIR", str(tmp_path / "idempotency"))
    monkeypatch.setenv("AUDIT_DIR", str(tmp_path / "audit"))
    monkeypatch.setenv("APP_ENVIRONMENT", "test")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def api_headers() -> dict[str, str]:
    return {"X-API-Key": API_KEY}


@pytest.fixture
def mock_afip() -> MagicMock:
    client = MagicMock()
    client.get_padron.return_value = {
        "metadata": {"fechaHora": "2026-01-01T00:00:00.000Z"},
        "persona": {
            "idPersona": 20111111112,
            "razonSocial": "EMPRESA TEST SA",
            "tipoPersona": "JURIDICA",
        },
    }
    client.get_constancia.return_value = {
        "datosGenerales": {
            "idPersona": 20111111112,
            "razonSocial": "EMPRESA TEST SA",
            "tipoPersona": "JURIDICA",
            "estadoClave": "ACTIVO",
        },
        "datosRegimenGeneral": {
            "impuesto": [
                {
                    "idImpuesto": 30,
                    "descripcionImpuesto": "IVA",
                    "estadoImpuesto": "AC",
                }
            ]
        },
    }
    client.ultimo_comprobante.return_value = {"CbteNro": 10}
    client.solicitar_cae.return_value = {
        "FeCabResp": {"Resultado": "A"},
        "FeDetResp": {
            "FECAEDetResponse": [
                {"CAE": "12345678901234", "CAEFchVto": "20260730", "Resultado": "A"}
            ]
        },
    }
    client.consultar_comprobante.return_value = {"CbteDesde": 11, "CAE": "12345678901234"}
    client.puntos_venta.return_value = [{"Nro": 1, "EmisionTipo": "CAE", "Bloqueado": "N"}]
    client.constatar_comprobante.return_value = {"Resultado": "A", "FchProceso": "20260722"}
    client.ejecutar_soap.return_value = {"Resultado": "A"}
    client.wsct = MagicMock()
    client.wsct.call.return_value = {"ok": True}
    client.wscpe = MagicMock()
    client.wscpe.call.return_value = {"ok": True}
    client.wsremcarne = MagicMock()
    client.wsremcarne.call.return_value = {"ok": True}
    client.wsfex = MagicMock()
    client.wsfex.autorizar.return_value = {"FEXResultAuth": {"Resultado": "A"}}
    return client


@pytest.fixture
def client(mock_afip: MagicMock) -> TestClient:
    app.dependency_overrides[get_afip_client] = lambda: mock_afip
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
