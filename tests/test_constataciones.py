def test_constatar_comprobante(client, api_headers, mock_afip):
    payload = {
        "cuitEmisor": "30645160394",
        "ptoVta": 1,
        "cbteTipo": 11,
        "cbteNro": 100,
        "cbteFch": "20260701",
        "impTotal": 1210.0,
        "codAutorizacion": "12345678901234",
        "cbteModo": "CAE",
    }
    response = client.post("/api/constataciones", json=payload, headers=api_headers)

    assert response.status_code == 200
    assert response.json()["data"]["Resultado"] == "A"
    mock_afip.constatar_comprobante.assert_called_once()
    cuit_consulta, cmp_req = mock_afip.constatar_comprobante.call_args[0]
    assert cuit_consulta == 20111111112
    assert cmp_req["CuitEmisor"] == 30645160394


def test_constatar_requires_api_key(client):
    response = client.post(
        "/api/constataciones",
        json={
            "cuitEmisor": "30645160394",
            "ptoVta": 1,
            "cbteTipo": 11,
            "cbteNro": 1,
            "cbteFch": "20260701",
            "impTotal": 100.0,
            "codAutorizacion": "1",
        },
    )
    assert response.status_code == 401
