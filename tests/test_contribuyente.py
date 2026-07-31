from unittest.mock import MagicMock

from fastapi.testclient import TestClient


def test_get_contribuyente_success(client, api_headers):
    response = client.get("/api/contribuyente/20111111112", headers=api_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["cuit"] == "20111111112"
    assert body["data"]["persona"]["razonSocial"] == "EMPRESA TEST SA"
    assert body["fiscal"]["condicion_iva"] == "IVA Responsable Inscripto"
    assert body["fiscal"]["impuestos"][0]["idImpuesto"] == 30


def test_get_contribuyente_normalizes_cuit(client, api_headers):
    response = client.get("/api/contribuyente/20-11111111-2", headers=api_headers)

    assert response.status_code == 200
    assert response.json()["cuit"] == "20111111112"


def test_get_contribuyente_invalid_cuit(client, api_headers):
    response = client.get("/api/contribuyente/123", headers=api_headers)

    assert response.status_code == 400
    assert response.json()["error"] == "CUIT invalido"


def test_get_contribuyente_not_found(mock_afip: MagicMock, client: TestClient, api_headers):
    mock_afip.get_padron.return_value = None

    response = client.get("/api/contribuyente/20111111112", headers=api_headers)

    assert response.status_code == 404
    assert response.json()["error"] == "No encontrado"


def test_get_contribuyente_afip_error(mock_afip: MagicMock, client: TestClient, api_headers):
    mock_afip.get_padron.side_effect = RuntimeError("ARCA no disponible")

    response = client.get("/api/contribuyente/20111111112", headers=api_headers)

    assert response.status_code == 502
    assert response.json()["error"] == "Error en la consulta"
    assert "ARCA" in response.json()["message"]


def test_get_contribuyente_fiscal_error(mock_afip: MagicMock, client: TestClient, api_headers):
    mock_afip.get_constancia.side_effect = RuntimeError("Constancia no disponible")

    response = client.get("/api/contribuyente/20111111112", headers=api_headers)

    assert response.status_code == 502
    assert response.json()["error"] == "Error en la consulta fiscal"


def test_get_contribuyente_requires_api_key(client):
    response = client.get("/api/contribuyente/20111111112")

    assert response.status_code == 401


def test_openapi_docs_available(client):
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert response.json()["info"]["title"] == "afip-padron-ms"
    paths = response.json()["paths"]
    assert "/api/comprobantes" in paths
    assert "/api/constataciones" in paths
    assert "/api/puntos-venta" in paths
    assert "/api/arca/ejecutar" in paths
    assert "/api/comprobantes/qr" in paths
    assert "/api/turismo/ejecutar" in paths
