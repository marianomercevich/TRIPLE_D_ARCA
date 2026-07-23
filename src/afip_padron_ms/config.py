from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    api_key: str
    afip_cuit: str
    afip_cert_path: str = "./certs/cert.crt"
    afip_key_path: str = "./certs/key.key"
    afip_ta_cache_dir: str = "./.cache/ta"
    afip_production: bool = False
    port: int = 3000

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
