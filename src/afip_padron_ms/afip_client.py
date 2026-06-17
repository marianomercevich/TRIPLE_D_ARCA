from pathlib import Path

from afip import Afip

from afip_padron_ms.config import Settings, get_settings

_client: Afip | None = None


def read_pem(file_path: Path, label: str) -> str:
    resolved = file_path.resolve()

    if not resolved.is_file():
        raise FileNotFoundError(f"No se encontro {label} en: {resolved}")

    return resolved.read_text(encoding="utf-8")


def create_afip_client(settings: Settings | None = None) -> Afip:
    settings = settings or get_settings()

    config: dict[str, object] = {
        "access_token": settings.afipsdk_access_token,
        "CUIT": int(settings.afip_cuit),
        "production": settings.afip_production,
    }

    cert_path = Path(settings.afip_cert_path)
    key_path = Path(settings.afip_key_path)

    if cert_path.is_file() and key_path.is_file():
        config["cert"] = read_pem(cert_path, "certificado")
        config["key"] = read_pem(key_path, "clave privada")

    return Afip(config)


def get_afip_client() -> Afip:
    global _client

    if _client is None:
        _client = create_afip_client()

    return _client


def reset_afip_client() -> None:
    global _client
    _client = None
