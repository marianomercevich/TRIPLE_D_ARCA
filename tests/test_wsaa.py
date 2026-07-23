from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

from afip_padron_ms.arca.wsaa import TicketAcceso, build_tra, sign_tra_cms


def _make_self_signed_pem() -> tuple[bytes, bytes]:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = issuer = x509.Name(
        [
            x509.NameAttribute(NameOID.COUNTRY_NAME, "AR"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "CUIT 20111111112"),
            x509.NameAttribute(NameOID.COMMON_NAME, "test-padron"),
        ]
    )
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.now(UTC) - timedelta(days=1))
        .not_valid_after(datetime.now(UTC) + timedelta(days=30))
        .sign(key, hashes.SHA256())
    )
    cert_pem = cert.public_bytes(serialization.Encoding.PEM)
    key_pem = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.TraditionalOpenSSL,
        encryption_algorithm=serialization.NoEncryption(),
    )
    return cert_pem, key_pem


def test_build_tra_contains_service():
    tra = build_tra("ws_sr_padron_a13")
    assert "ws_sr_padron_a13" in tra
    assert "<uniqueId>" in tra
    assert "loginTicketRequest" in tra


def test_sign_tra_cms_returns_base64_payload():
    cert_pem, key_pem = _make_self_signed_pem()
    cms = sign_tra_cms(build_tra("ws_sr_padron_a13"), cert_pem, key_pem)
    assert len(cms) > 100
    assert "BEGIN" not in cms
    assert "\n" not in cms


def test_ticket_acceso_is_valid_respects_margin():
    now = datetime.now(timezone(timedelta(hours=-3)))
    valid = TicketAcceso(
        token="t",
        sign="s",
        expiration=now + timedelta(hours=10),
        service="ws_sr_padron_a13",
    )
    expired = TicketAcceso(
        token="t",
        sign="s",
        expiration=now + timedelta(minutes=30),
        service="ws_sr_padron_a13",
    )
    assert valid.is_valid is True
    assert expired.is_valid is False


def test_create_afip_client_requires_cert(tmp_path: Path, monkeypatch):
    from afip_padron_ms import afip_client
    from afip_padron_ms.config import Settings

    afip_client.reset_afip_client()
    settings = Settings(
        api_key="test",
        afip_cuit="20111111112",
        afip_cert_path=str(tmp_path / "missing.crt"),
        afip_key_path=str(tmp_path / "missing.key"),
        afip_production=False,
    )
    try:
        afip_client.create_afip_client(settings)
        raised = False
    except FileNotFoundError:
        raised = True
    assert raised is True
