"""Tests de capa ARCA: WSFEX, verticales, SOAP errors, auditoria, WSAA."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

from cryptography.fernet import Fernet

from afip_padron_ms.arca.verticales import WscpeClient, WsctClient, WsremcarneClient
from afip_padron_ms.arca.wsaa import WsaaClient, _parse_login_ticket_response
from afip_padron_ms.arca.wsfex import WsfexClient
from afip_padron_ms.audit import AuditStore
from afip_padron_ms.secrets_crypto import build_fernet, decrypt_text, encrypt_text

_AR = timezone(timedelta(hours=-3))


def _ta_xml(service: str = "wsfe") -> str:
    exp = (datetime.now(_AR) + timedelta(hours=12)).strftime("%Y-%m-%dT%H:%M:%S-03:00")
    return (
        '<?xml version="1.0"?>'
        "<loginTicketResponse>"
        "<header>"
        f"<expirationTime>{exp}</expirationTime>"
        "</header>"
        f"<credentials><token>tok-{service}</token><sign>sig-{service}</sign></credentials>"
        "</loginTicketResponse>"
    )


def test_correlation_id_header(client):
    response = client.get("/health", headers={"X-Correlation-ID": "cid-test-1"})
    assert response.status_code == 200
    assert response.headers.get("X-Correlation-ID") == "cid-test-1"


def test_correlation_id_generated(client):
    response = client.get("/health")
    assert response.headers.get("X-Correlation-ID")


def test_audit_emision_ok(client, api_headers, tmp_path, monkeypatch):
    from afip_padron_ms.config import get_settings

    audit_dir = tmp_path / "audit-ok"
    monkeypatch.setenv("AUDIT_DIR", str(audit_dir))
    get_settings.cache_clear()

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
    response = client.post(
        "/api/comprobantes",
        json=payload,
        headers={**api_headers, "X-Correlation-ID": "audit-cid"},
    )
    assert response.status_code == 200

    lines = (audit_dir / "emisiones.jsonl").read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    event = json.loads(lines[0])
    assert event["event"] == "emision_ok"
    assert event["principal"] == "admin"
    assert event["cae"] == "12345678901234"
    assert event["correlation_id"] == "audit-cid"
    get_settings.cache_clear()


def test_audit_emision_rechazada(client, api_headers, mock_afip, tmp_path, monkeypatch):
    from afip_padron_ms.config import get_settings

    audit_dir = tmp_path / "audit-r"
    monkeypatch.setenv("AUDIT_DIR", str(audit_dir))
    get_settings.cache_clear()

    mock_afip.solicitar_cae.return_value = {
        "FeCabResp": {"Resultado": "R"},
        "FeDetResp": {"FECAEDetResponse": [{"Resultado": "R"}]},
        "Errors": {"Err": [{"Code": 10001, "Msg": "rechazo"}]},
    }
    payload = {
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
    }
    response = client.post("/api/comprobantes", json=payload, headers=api_headers)
    assert response.status_code == 422
    assert "correlation_id" in response.json()

    event = json.loads((audit_dir / "emisiones.jsonl").read_text(encoding="utf-8").strip())
    assert event["event"] == "emision_rechazada"
    assert event["resultado"] == "R"
    get_settings.cache_clear()


def test_wsfe_soap_error_502(client, api_headers, mock_afip):
    mock_afip.solicitar_cae.side_effect = RuntimeError("SOAP fault")
    payload = {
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
    }
    response = client.post("/api/comprobantes", json=payload, headers=api_headers)
    assert response.status_code == 502
    body = response.json()
    assert body["details"]["reason"] == "RuntimeError"
    assert "SOAP" not in body.get("message", "")
    assert "correlation_id" in body


def test_exportacion_autorizar(client, api_headers, mock_afip):
    response = client.post(
        "/api/comprobantes/exportacion",
        headers=api_headers,
        json={"cuit_emisor": "20111111112", "cmp": {"Id": 1}},
    )
    assert response.status_code == 200
    assert response.json()["data"]["FEXResultAuth"]["Resultado"] == "A"
    mock_afip.wsfex.autorizar.assert_called_once()


def test_exportacion_soap_error(client, api_headers, mock_afip):
    mock_afip.wsfex.autorizar.side_effect = ConnectionError("down")
    response = client.post(
        "/api/comprobantes/exportacion",
        headers=api_headers,
        json={"cuit_emisor": "20111111112", "cmp": {"Id": 1}},
    )
    assert response.status_code == 502
    assert response.json()["details"]["reason"] == "ConnectionError"


def test_exportacion_ultimo_y_consulta(client, api_headers, mock_afip):
    mock_afip.wsfex.ultimo.return_value = {"Cbte_nro": 9}
    mock_afip.wsfex.consultar.return_value = {"CAE": "999"}
    r1 = client.get(
        "/api/comprobantes/exportacion/ultimo/19/1",
        params={"cuit_emisor": "20111111112"},
        headers=api_headers,
    )
    r2 = client.get(
        "/api/comprobantes/exportacion/19/1/9",
        params={"cuit_emisor": "20111111112"},
        headers=api_headers,
    )
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r2.json()["data"]["CAE"] == "999"


def test_carta_porte_y_remito(client, api_headers, mock_afip):
    r1 = client.post(
        "/api/carta-porte/ejecutar",
        headers=api_headers,
        json={"cuit": "20111111112", "method": "dummy", "params": {}},
    )
    r2 = client.post(
        "/api/remitos-carnicos/ejecutar",
        headers=api_headers,
        json={"cuit": "20111111112", "method": "dummy", "params": {}},
    )
    assert r1.status_code == 200
    assert r2.status_code == 200
    mock_afip.wscpe.call.assert_called_once()
    mock_afip.wsremcarne.call.assert_called_once()


def test_vertical_soap_error(client, api_headers, mock_afip):
    mock_afip.wscpe.call.side_effect = TimeoutError("timeout")
    response = client.post(
        "/api/carta-porte/ejecutar",
        headers=api_headers,
        json={"cuit": "20111111112", "method": "dummy", "params": {}},
    )
    assert response.status_code == 502
    assert response.json()["details"]["reason"] == "TimeoutError"


def test_wsfex_client_autorizar_auth():
    wsaa = MagicMock()
    ticket = MagicMock(token="t", sign="s")
    wsaa.get_ticket.return_value = ticket
    client = WsfexClient(wsaa=wsaa, production=False)
    soap = MagicMock()
    soap.service.FEXAuthorize.return_value = {"FEXResultAuth": {"Resultado": "A"}}
    with patch.object(client, "_soap", return_value=soap):
        data = client.autorizar(20111111112, {"Id": 1})
    assert data["FEXResultAuth"]["Resultado"] == "A"
    auth = soap.service.FEXAuthorize.call_args.kwargs["Auth"]
    assert auth == {"Token": "t", "Sign": "s", "Cuit": 20111111112}


def test_vertical_clients_inject_auth():
    wsaa = MagicMock()
    wsaa.get_ticket.return_value = MagicMock(token="t", sign="s")

    for cls, method_name, auth_key in (
        (WsctClient, "consultarTiposComprobantes", "authRequest"),
        (WscpeClient, "consultarCPEAutomotorPorNroOrden", "auth"),
        (WsremcarneClient, "dummy", "authRequest"),
    ):
        client = cls(wsaa=wsaa, production=False)
        soap = MagicMock()
        op = MagicMock(return_value={"ok": True})
        setattr(soap.service, method_name, op)
        with patch.object(client, "_soap", return_value=soap):
            data = client.call(20111111112, method_name, {})
        assert data["ok"] is True
        assert auth_key in op.call_args.kwargs


def test_secrets_fernet_roundtrip():
    key = Fernet.generate_key().decode()
    fernet = build_fernet(key)
    assert fernet is not None
    cipher = encrypt_text(fernet, "<xml>ok</xml>")
    assert cipher != "<xml>ok</xml>"
    assert decrypt_text(fernet, cipher) == "<xml>ok</xml>"
    assert decrypt_text(fernet, "<xml>plain</xml>") == "<xml>plain</xml>"


def test_wsaa_cache_encrypted_and_locked(tmp_path: Path):
    cert = tmp_path / "c.crt"
    key = tmp_path / "k.key"
    cert.write_text("x")
    key.write_text("y")
    cache = tmp_path / "ta"
    fernet_key = Fernet.generate_key().decode()
    xml = _ta_xml("wsfe")

    client = WsaaClient(
        cert_path=cert,
        key_path=key,
        production=False,
        cache_dir=cache,
        secrets_fernet_key=fernet_key,
    )
    soap = MagicMock()
    soap.service.loginCms.return_value = xml
    with (
        patch.object(client, "_soap", return_value=soap),
        patch("afip_padron_ms.arca.wsaa.sign_tra_cms", return_value="cms"),
        patch.object(Path, "read_bytes", return_value=b"pem"),
    ):
        ticket = client.get_ticket("wsfe", force=True)

    assert ticket.token == "tok-wsfe"
    raw = (cache / "ta_wsfe.xml").read_text(encoding="utf-8")
    assert "<token>" not in raw
    assert decrypt_text(build_fernet(fernet_key), raw).startswith("<?xml")

    # Segundo get usa cache en disco (sin nuevo loginCms)
    soap.service.loginCms.reset_mock()
    client2 = WsaaClient(
        cert_path=cert,
        key_path=key,
        production=False,
        cache_dir=cache,
        secrets_fernet_key=fernet_key,
    )
    with patch.object(client2, "_soap", return_value=soap):
        ticket2 = client2.get_ticket("wsfe")
    assert ticket2.token == "tok-wsfe"
    soap.service.loginCms.assert_not_called()


def test_parse_login_ticket_response():
    ticket = _parse_login_ticket_response(_ta_xml("wsfe"), "wsfe")
    assert ticket.token.startswith("tok-")
    assert ticket.is_valid is True


def test_audit_store_append(tmp_path: Path):
    store = AuditStore(str(tmp_path / "a"))
    store.append({"event": "x", "principal": "admin"})
    store.append({"event": "y", "principal": "erp"})
    lines = (tmp_path / "a" / "emisiones.jsonl").read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2
