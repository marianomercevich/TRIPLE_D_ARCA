"""WSAA nativo: TRA + firma CMS + loginCms + cache de TA."""

from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.serialization import pkcs7
from zeep import Client

from afip_padron_ms.arca.soap import make_transport
from afip_padron_ms.arca.urls import get_endpoints
from afip_padron_ms.file_lock import file_lock
from afip_padron_ms.secrets_crypto import build_fernet, decrypt_text, encrypt_text

logger = logging.getLogger(__name__)

# Argentina UTC-3 (sin DST desde 2009)
_AR_TZ = timezone(timedelta(hours=-3))

# Renovar el TA 1 hora antes del vencimiento
_TA_RENEW_MARGIN = timedelta(hours=1)


@dataclass(frozen=True)
class TicketAcceso:
    token: str
    sign: str
    expiration: datetime
    service: str

    @property
    def is_valid(self) -> bool:
        return datetime.now(_AR_TZ) < (self.expiration - _TA_RENEW_MARGIN)


def _format_afip_time(dt: datetime) -> str:
    return dt.astimezone(_AR_TZ).strftime("%Y-%m-%dT%H:%M:%S-03:00")


def build_tra(service: str, ttl_seconds: int = 36_000) -> str:
    """Arma el LoginTicketRequest (TRA) para el wsid indicado."""
    now = datetime.now(_AR_TZ)
    unique_id = int(now.timestamp()) % (2**31)
    generation = _format_afip_time(now - timedelta(minutes=5))
    expiration = _format_afip_time(now + timedelta(seconds=ttl_seconds))

    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<loginTicketRequest version="1.0">'
        "<header>"
        f"<uniqueId>{unique_id}</uniqueId>"
        f"<generationTime>{generation}</generationTime>"
        f"<expirationTime>{expiration}</expirationTime>"
        "</header>"
        f"<service>{service}</service>"
        "</loginTicketRequest>"
    )


def sign_tra_cms(tra_xml: str, cert_pem: bytes, key_pem: bytes) -> str:
    """Firma el TRA como CMS/PKCS#7 (contenido embebido) y devuelve Base64."""
    cert = x509.load_pem_x509_certificate(cert_pem)
    key = serialization.load_pem_private_key(key_pem, password=None)

    # AFIP espera CMS con el TRA embebido (no detached), tipicamente SHA1+RSA.
    # SHA256 tambien es aceptado por WSAA con certs actuales.
    signed_pem = (
        pkcs7.PKCS7SignatureBuilder()
        .set_data(tra_xml.encode("utf-8"))
        .add_signer(cert, key, hashes.SHA256())
        .sign(serialization.Encoding.PEM, [pkcs7.PKCS7Options.NoCapabilities])
    )

    text = signed_pem.decode("ascii")
    # Quitar headers PEM / CMS / PKCS7
    body = re.sub(r"-----(BEGIN|END)[^-]+-----", "", text)
    return "".join(body.split())


def _parse_login_ticket_response(xml_text: str, service: str) -> TicketAcceso:
    root = ET.fromstring(xml_text)

    def find_text(*names: str) -> str:
        for name in names:
            node = root.find(f".//{name}")
            if node is not None and node.text:
                return node.text.strip()
        raise ValueError(f"No se encontro elemento {names} en LoginTicketResponse")

    token = find_text("token")
    sign = find_text("sign")
    expiration_raw = find_text("expirationTime")

    # Formatos tipicos: 2026-07-22T18:00:00.000-03:00 o sin millis
    cleaned = expiration_raw.replace("Z", "+00:00")
    if re.search(r"\.\d+", cleaned):
        cleaned = re.sub(r"(\.\d{1,6})\d*", r"\1", cleaned)
    expiration = datetime.fromisoformat(cleaned)
    if expiration.tzinfo is None:
        expiration = expiration.replace(tzinfo=_AR_TZ)

    return TicketAcceso(token=token, sign=sign, expiration=expiration, service=service)


def _ta_cache_path(cache_dir: Path, service: str) -> Path:
    safe = service.replace("/", "_")
    return cache_dir / f"ta_{safe}.xml"


def _load_cached_ta(
    cache_dir: Path,
    service: str,
    fernet=None,
) -> TicketAcceso | None:
    path = _ta_cache_path(cache_dir, service)
    if not path.is_file():
        return None
    try:
        raw = path.read_text(encoding="utf-8")
        xml_text = decrypt_text(fernet, raw)
        ticket = _parse_login_ticket_response(xml_text, service)
        if ticket.is_valid:
            return ticket
        logger.info("TA cacheado expirado para %s", service)
    except Exception:
        logger.warning("No se pudo leer TA cacheado en %s", path, exc_info=True)
    return None


def _save_ta(cache_dir: Path, service: str, xml_text: str, fernet=None) -> None:
    cache_dir.mkdir(parents=True, exist_ok=True)
    payload = encrypt_text(fernet, xml_text)
    path = _ta_cache_path(cache_dir, service)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(payload, encoding="utf-8")
    tmp.replace(path)


def _ta_lock_path(cache_dir: Path, service: str) -> Path:
    safe = service.replace("/", "_")
    return cache_dir / f"ta_{safe}.lock"


class WsaaClient:
    def __init__(
        self,
        cert_path: Path,
        key_path: Path,
        production: bool = False,
        cache_dir: Path | None = None,
        transport_timeout: int = 60,
        secrets_fernet_key: str | None = None,
    ) -> None:
        self.cert_path = cert_path
        self.key_path = key_path
        self.production = production
        self.cache_dir = cache_dir or (cert_path.parent / "ta_cache")
        self._fernet = build_fernet(secrets_fernet_key)
        self._endpoints = get_endpoints(production)
        self._transport = make_transport(transport_timeout)
        self._client: Client | None = None
        self._memory: dict[str, TicketAcceso] = {}

    def _soap(self) -> Client:
        if self._client is None:
            self._client = Client(self._endpoints.wsaa_wsdl, transport=self._transport)
        return self._client

    def get_ticket(self, service: str, force: bool = False) -> TicketAcceso:
        if not force:
            cached = self._memory.get(service)
            if cached and cached.is_valid:
                return cached

        with file_lock(_ta_lock_path(self.cache_dir, service)):
            if not force:
                cached = self._memory.get(service)
                if cached and cached.is_valid:
                    return cached
                disk = _load_cached_ta(self.cache_dir, service, self._fernet)
                if disk:
                    self._memory[service] = disk
                    return disk

            cert_pem = self.cert_path.read_bytes()
            key_pem = self.key_path.read_bytes()
            tra = build_tra(service)
            cms = sign_tra_cms(tra, cert_pem, key_pem)

            logger.info(
                "Solicitando TA WSAA para service=%s production=%s",
                service,
                self.production,
            )
            started = time.monotonic()
            xml_response = self._soap().service.loginCms(cms)
            elapsed = time.monotonic() - started
            logger.info("WSAA loginCms OK en %.2fs para %s", elapsed, service)

            if not isinstance(xml_response, str):
                xml_response = str(xml_response)

            ticket = _parse_login_ticket_response(xml_response, service)
            self._memory[service] = ticket
            _save_ta(self.cache_dir, service, xml_response, self._fernet)
            return ticket
