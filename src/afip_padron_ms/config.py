from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    api_key: str
    afip_cuit: str
    app_environment: str = "development"
    afip_cert_path: str = "./certs/cert.crt"
    afip_key_path: str = "./certs/key.key"
    afip_ta_cache_dir: str = "./.cache/ta"
    afip_production: bool = False
    port: int = 3000
    # ACL: vacio = todos. CSV de CUITs / servicios para la API_KEY admin.
    allowed_cuits: str = ""
    allowed_services: str = "*"
    # Clientes adicionales: JSON array [{name, api_key, cuits, services}]
    api_clients_json: str = ""
    idempotency_dir: str = "./.cache/idempotency"
    audit_dir: str = "./.cache/audit"
    # Fernet key (url-safe base64) o secreto arbitrario para derivar clave.
    # Vacio = TA en disco sin cifrar (solo homologacion / local).
    secrets_fernet_key: str = ""
    log_level: str = "INFO"
    log_json: bool = False

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def is_production(self) -> bool:
        return self.app_environment.strip().lower() == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
