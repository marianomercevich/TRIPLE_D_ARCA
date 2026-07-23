def test_crear_comprobante_factura_c(client, api_headers, mock_afip):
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
    response = client.post("/api/comprobantes", json=payload, headers=api_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["cuit_emisor"] == "20111111112"
    assert body["data"]["FeCabResp"]["Resultado"] == "A"
    mock_afip.solicitar_cae.assert_called_once()
    mock_afip.ultimo_comprobante.assert_called_once()


def test_crear_nota_credito_con_asociado(client, api_headers, mock_afip):
    payload = {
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
        "cbtesAsoc": [{"tipo": 11, "ptoVta": 1, "nro": 3}],
    }
    response = client.post("/api/comprobantes", json=payload, headers=api_headers)

    assert response.status_code == 200
    mock_afip.ultimo_comprobante.assert_not_called()
    args = mock_afip.solicitar_cae.call_args[0]
    fe_req = args[1]
    det = fe_req["FeDetReq"]["FECAEDetRequest"][0]
    assert det["CbtesAsoc"]["CbteAsoc"][0]["Tipo"] == 11


def test_list_puntos_venta(client, api_headers):
    response = client.get(
        "/api/puntos-venta",
        params={"cuit_emisor": "20111111112"},
        headers=api_headers,
    )

    assert response.status_code == 200
    assert response.json()["puntos_venta"][0]["Nro"] == 1


def test_get_comprobante(client, api_headers):
    response = client.get(
        "/api/comprobantes/11/1/11",
        params={"cuit_emisor": "20111111112"},
        headers=api_headers,
    )

    assert response.status_code == 200
    assert response.json()["data"]["CAE"] == "12345678901234"


def test_get_ultimo(client, api_headers):
    response = client.get(
        "/api/comprobantes/ultimo/11/1",
        params={"cuit_emisor": "20111111112"},
        headers=api_headers,
    )

    assert response.status_code == 200
    assert response.json()["data"]["CbteNro"] == 10


def test_comprobantes_require_api_key(client):
    response = client.get("/api/puntos-venta", params={"cuit_emisor": "20111111112"})
    assert response.status_code == 401
