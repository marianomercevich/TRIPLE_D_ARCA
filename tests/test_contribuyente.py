from unittest.mock import MagicMock

from fastapi.testclient import TestClient


def test_get_contribuyente_success(client):
    response = client.get("/api/contribuyente/20111111112")

    assert response.status_code == 200
    body = response.json()
    assert body["cuit"] == "20111111112"
    assert body["data"]["persona"]["razonSocial"] == "EMPRESA TEST SA"
    assert body["fiscal"]["condicion_iva"] == "IVA Responsable Inscripto"
    assert body["fiscal"]["impuestos"][0]["idImpuesto"] == 30


def test_get_contribuyente_normalizes_cuit(client):
    response = client.get("/api/contribuyente/20-11111111-2")

    assert response.status_code == 200
    assert response.json()["cuit"] == "20111111112"


def test_get_contribuyente_invalid_cuit(client):
    response = client.get("/api/contribuyente/123")

    assert response.status_code == 400
    assert response.json()["error"] == "CUIT invalido"


def test_get_contribuyente_not_found(mock_afip: MagicMock, client: TestClient):
    mock_afip.RegisterScopeThirteen.getTaxpayerDetails.return_value = None

    response = client.get("/api/contribuyente/20999999994")

    assert response.status_code == 404
    assert response.json()["error"] == "No encontrado"


def test_get_contribuyente_afip_error(mock_afip: MagicMock, client: TestClient):
    mock_afip.RegisterScopeThirteen.getTaxpayerDetails.side_effect = RuntimeError(
        "AFIP no disponible"
    )

    response = client.get("/api/contribuyente/20111111112")

    assert response.status_code == 500
    assert "AFIP no disponible" in response.json()["message"]


def test_get_contribuyente_fiscal_error(mock_afip: MagicMock, client: TestClient):
    mock_afip.RegisterInscriptionProof.getTaxpayerDetails.side_effect = RuntimeError(
        "Constancia no disponible"
    )

    response = client.get("/api/contribuyente/20111111112")

    assert response.status_code == 500
    assert response.json()["error"] == "Error en la consulta fiscal"


def test_openapi_docs_available(client):
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert response.json()["info"]["title"] == "afip-padron-ms"
