from pathlib import Path

from afip_padron_ms.arca import ArcaClient
from afip_padron_ms.config import Settings, get_settings

_client: ArcaClient | None = None


def create_afip_client(settings: Settings | None = None) -> ArcaClient:
    settings = settings or get_settings()

    cert_path = Path(settings.afip_cert_path)
    key_path = Path(settings.afip_key_path)

    if not cert_path.is_file():
        raise FileNotFoundError(f"No se encontro certificado en: {cert_path.resolve()}")
    if not key_path.is_file():
        raise FileNotFoundError(f"No se encontro clave privada en: {key_path.resolve()}")

    return ArcaClient(
        cuit=int(settings.afip_cuit),
        cert_path=cert_path,
        key_path=key_path,
        production=settings.afip_production,
        cache_dir=Path(settings.afip_ta_cache_dir),
        secrets_fernet_key=settings.secrets_fernet_key or None,
    )


def get_afip_client() -> ArcaClient:
    global _client

    if _client is None:
        _client = create_afip_client()

    return _client


def reset_afip_client() -> None:
    global _client
    _client = None
