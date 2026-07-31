import json

from afip_padron_ms.config import get_settings
from afip_padron_ms.utils import is_valid_cuit


def test_is_valid_cuit_check_digit():
    assert is_valid_cuit("20111111112") is True
    assert is_valid_cuit("20111111113") is False
    assert is_valid_cuit("123") is False


def test_forbidden_cuit_for_restricted_client(client, monkeypatch, tmp_path):
    clients = [
        {
            "name": "erp-a",
            "api_key": "client-a-key",
            "cuits": ["20111111112"],
            "services": ["wsfe"],
        }
    ]
    monkeypatch.setenv("API_CLIENTS_JSON", json.dumps(clients))
    get_settings.cache_clear()

    response = client.post(
        "/api/comprobantes",
        headers={"X-API-Key": "client-a-key"},
        json={
            "cuit_emisor": "20286947930",
            "cbteTipo": 11,
            "ptoVta": 1,
            "concepto": 1,
            "docTipo": 99,
            "docNro": 0,
            "cbteFch": "20260722",
            "impTotal": 1210.0,
            "impNeto": 1000.0,
            "impIVA": 210.0,
            "iva": [{"id": 5, "baseImp": 1000.0, "importe": 210.0}],
        },
    )
    assert response.status_code == 403
    assert response.json()["error"] == "CUIT no autorizado"


def test_forbidden_service_for_restricted_client(client, monkeypatch):
    clients = [
        {
            "name": "erp-a",
            "api_key": "client-a-key",
            "cuits": ["20111111112"],
            "services": ["wsfe"],
        }
    ]
    monkeypatch.setenv("API_CLIENTS_JSON", json.dumps(clients))
    get_settings.cache_clear()

    response = client.get(
        "/api/contribuyente/20111111112",
        headers={"X-API-Key": "client-a-key"},
    )
    assert response.status_code == 403
    assert response.json()["error"] == "Servicio no autorizado"


def test_bearer_auth_works(client):
    response = client.get(
        "/api/puntos-venta",
        params={"cuit_emisor": "20111111112"},
        headers={"Authorization": "Bearer test-api-key"},
    )
    assert response.status_code == 200


def test_idempotency_replay(client, api_headers, mock_afip):
    payload = {
        "cuit_emisor": "20111111112",
        "cbteTipo": 11,
        "ptoVta": 1,
        "concepto": 1,
        "docTipo": 99,
        "docNro": 0,
        "cbteFch": "20260722",
        "impTotal": 1210.0,
        "impNeto": 1000.0,
        "impIVA": 210.0,
        "iva": [{"id": 5, "baseImp": 1000.0, "importe": 210.0}],
    }
    headers = {**api_headers, "Idempotency-Key": "invoice-001"}

    first = client.post("/api/comprobantes", json=payload, headers=headers)
    second = client.post("/api/comprobantes", json=payload, headers=headers)

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json() == second.json()
    assert mock_afip.solicitar_cae.call_count == 1


def test_idempotency_conflict_different_payload(client, api_headers, mock_afip):
    headers = {**api_headers, "Idempotency-Key": "invoice-002"}
    base = {
        "cuit_emisor": "20111111112",
        "cbteTipo": 11,
        "ptoVta": 1,
        "concepto": 1,
        "docTipo": 99,
        "docNro": 0,
        "cbteFch": "20260722",
        "impTotal": 1210.0,
        "impNeto": 1000.0,
        "impIVA": 210.0,
        "iva": [{"id": 5, "baseImp": 1000.0, "importe": 210.0}],
    }
    assert client.post("/api/comprobantes", json=base, headers=headers).status_code == 200

    other = {**base, "impTotal": 2420.0, "impNeto": 2000.0, "impIVA": 420.0}
    other["iva"] = [{"id": 5, "baseImp": 2000.0, "importe": 420.0}]
    conflict = client.post("/api/comprobantes", json=other, headers=headers)
    assert conflict.status_code == 409
    assert conflict.json()["error"] == "Conflicto de idempotencia"


def test_nc_requires_asociado(client, api_headers):
    response = client.post(
        "/api/comprobantes",
        headers=api_headers,
        json={
            "cuit_emisor": "20111111112",
            "cbteTipo": 13,
            "ptoVta": 1,
            "concepto": 1,
            "docTipo": 99,
            "docNro": 0,
            "cbteDesde": 5,
            "cbteHasta": 5,
            "cbteFch": "20260722",
            "impTotal": 121.0,
            "impNeto": 100.0,
            "impIVA": 21.0,
            "iva": [{"id": 5, "baseImp": 100.0, "importe": 21.0}],
        },
    )
    assert response.status_code == 422


def test_rejected_cae_returns_422(client, api_headers, mock_afip):
    mock_afip.solicitar_cae.return_value = {
        "FeCabResp": {"Resultado": "R"},
        "FeDetResp": {
            "FECAEDetResponse": [
                {
                    "Resultado": "R",
                    "Observaciones": {"Obs": [{"Code": 10015, "Msg": "Error de prueba"}]},
                }
            ]
        },
    }
    response = client.post(
        "/api/comprobantes",
        headers=api_headers,
        json={
            "cuit_emisor": "20111111112",
            "cbteTipo": 11,
            "ptoVta": 1,
            "concepto": 1,
            "docTipo": 99,
            "docNro": 0,
            "cbteDesde": 1,
            "cbteHasta": 1,
            "cbteFch": "20260722",
            "impTotal": 1210.0,
            "impNeto": 1000.0,
            "impIVA": 210.0,
            "iva": [{"id": 5, "baseImp": 1000.0, "importe": 210.0}],
        },
    )
    assert response.status_code == 422
    assert response.json()["error"] == "Comprobante rechazado"


def test_arca_generic_derives_wsid(client, api_headers, mock_afip):
    response = client.post(
        "/api/arca/ejecutar",
        headers=api_headers,
        json={
            "service": "wsfe",
            "method": "FEDummy",
            "cuit": "20111111112",
            "params": {},
        },
    )
    assert response.status_code == 200
    kwargs = mock_afip.ejecutar_soap.call_args.kwargs
    assert kwargs["wsid"] == "wsfe"
    assert kwargs["auth_style"] == "wsfe"


def test_arca_generic_rejects_mismatched_wsid(client, api_headers):
    response = client.post(
        "/api/arca/ejecutar",
        headers=api_headers,
        json={
            "service": "wsfe",
            "method": "FEDummy",
            "wsid": "wsfex",
            "cuit": "20111111112",
            "params": {},
        },
    )
    assert response.status_code == 400
    assert response.json()["error"] == "wsid invalido"
