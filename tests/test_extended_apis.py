def test_list_servicios(client, api_headers):
    response = client.get("/api/arca/servicios", headers=api_headers)
    assert response.status_code == 200
    keys = {s["key"] for s in response.json()["servicios"]}
    assert "wsfe" in keys
    assert "wsfex" in keys
    assert "wsct" in keys


def test_ejecutar_soap_ok(client, api_headers, mock_afip):
    mock_afip.ejecutar_soap.return_value = {"Resultado": "A"}
    response = client.post(
        "/api/arca/ejecutar",
        headers=api_headers,
        json={
            "service": "wsfe",
            "method": "FEDummy",
            "wsid": "wsfe",
            "cuit": "20111111112",
            "params": {},
            "auth_style": "wsfe",
        },
    )
    assert response.status_code == 200
    assert response.json()["data"]["Resultado"] == "A"
    mock_afip.ejecutar_soap.assert_called_once()


def test_generar_qr(client, api_headers):
    response = client.post(
        "/api/comprobantes/qr",
        headers=api_headers,
        json={
            "fecha": "2026-07-22",
            "cuit": "20286947930",
            "ptoVta": 10,
            "tipoCmp": 11,
            "nroCmp": 1,
            "importe": 100.0,
            "codAut": "12345678901234",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert "url" in body
    assert body["payload"]["ptoVta"] == 10


def test_vertical_turismo(client, api_headers, mock_afip):
    mock_afip.wsct.call.return_value = {"ok": True}
    response = client.post(
        "/api/turismo/ejecutar",
        headers=api_headers,
        json={"cuit": "20111111112", "method": "consultarTiposComprobantes", "params": {}},
    )
    assert response.status_code == 200
    assert response.json()["data"]["ok"] is True
