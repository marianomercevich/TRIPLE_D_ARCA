from afip_padron_ms.qr import build_afip_qr_payload, build_afip_qr_url


def test_build_qr_url_contains_base64():
    payload = build_afip_qr_payload(
        fecha="2026-07-22",
        cuit=20286947930,
        pto_vta=10,
        tipo_cmp=11,
        nro_cmp=1,
        importe=1210.0,
        cod_aut="12345678901234",
    )
    url = build_afip_qr_url(payload)
    assert url.startswith("https://www.afip.gob.ar/fe/qr/?p=")
    assert "ver" in payload
    assert payload["cuit"] == 20286947930
