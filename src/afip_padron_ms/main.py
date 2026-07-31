import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from afip_padron_ms import __version__
from afip_padron_ms.config import get_settings
from afip_padron_ms.observability import (
    CorrelationIdMiddleware,
    configure_logging,
    get_correlation_id,
)
from afip_padron_ms.routes import (
    arca_generic_router,
    comprobantes_router,
    constataciones_router,
    contribuyente_router,
    exportacion_router,
    qr_router,
    verticales_router,
)
from afip_padron_ms.schemas import ErrorResponse, HealthResponse, ReadinessResponse
from afip_padron_ms.utils import is_valid_cuit, normalize_cuit

logger = logging.getLogger(__name__)


def _validate_production_settings() -> None:
    settings = get_settings()
    if not settings.is_production:
        return
    weak = {"", "change-me", "replace-with-a-long-random-secret", "test-api-key"}
    if settings.api_key.strip() in weak or len(settings.api_key.strip()) < 24:
        raise RuntimeError(
            "API_KEY insegura para produccion (minimo 24 chars, no usar placeholders)"
        )
    if not settings.afip_production:
        raise RuntimeError("AFIP_PRODUCTION debe ser true en APP_ENVIRONMENT=production")
    if not (settings.secrets_fernet_key or "").strip():
        raise RuntimeError("SECRETS_FERNET_KEY es obligatorio en produccion")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    configure_logging(level=settings.log_level, json_logs=settings.log_json)
    _validate_production_settings()
    Path(settings.audit_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.idempotency_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.afip_ta_cache_dir).mkdir(parents=True, exist_ok=True)
    logger.info(
        "SET API gateway listo env=%s production_arca=%s",
        settings.app_environment,
        settings.afip_production,
    )
    yield


app = FastAPI(
    title="afip-padron-ms",
    description=(
        "Gateway ARCA consumible (WSAA + SOAP) para SET API. "
        "Padron, WSFE (A/B/C/NC/ND/MiPyME), WSFEX, WSCDC, turismo, carta de porte, "
        "remito carnico, gateway generico y helper QR. Auth: X-API-Key o Bearer."
    ),
    version=__version__,
    lifespan=lifespan,
)

app.add_middleware(CorrelationIdMiddleware)

app.include_router(contribuyente_router)
app.include_router(exportacion_router)
app.include_router(qr_router)
app.include_router(comprobantes_router)
app.include_router(constataciones_router)
app.include_router(arca_generic_router)
app.include_router(verticales_router)


def _with_correlation(payload: dict) -> dict:
    return {**payload, "correlation_id": get_correlation_id()}


@app.get("/health", response_model=HealthResponse, tags=["health"])
def health() -> HealthResponse:
    return HealthResponse()


@app.get(
    "/ready",
    response_model=ReadinessResponse,
    responses={503: {"model": ReadinessResponse}},
    tags=["health"],
)
def readiness() -> ReadinessResponse:
    """Valida configuracion y archivos necesarios sin contactar ARCA."""
    settings = get_settings()
    checks = {
        "api_key": bool(settings.api_key and settings.api_key != "change-me"),
        "afip_cuit": is_valid_cuit(normalize_cuit(settings.afip_cuit)),
        "certificate": _is_readable_file(settings.afip_cert_path),
        "private_key": _is_readable_file(settings.afip_key_path),
    }
    response = ReadinessResponse(
        status="ready" if all(checks.values()) else "not_ready",
        environment=settings.app_environment,
        checks=checks,
    )
    if response.status != "ready":
        raise HTTPException(status_code=503, detail=response.model_dump())
    return response


def _is_readable_file(path: str) -> bool:
    candidate = Path(path)
    return candidate.is_file() and os.access(candidate, os.R_OK)


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    if isinstance(exc.detail, dict):
        payload = _with_correlation(exc.detail)
    else:
        payload = _with_correlation(
            {
                "error": "Error en la consulta",
                "message": str(exc.detail),
            }
        )

    return JSONResponse(
        status_code=exc.status_code,
        content=payload,
        headers={"X-Correlation-ID": get_correlation_id()},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content=_with_correlation(
            ErrorResponse(
                error="Solicitud invalida",
                message="Los parametros de la solicitud no son validos",
                details={"errors": jsonable_encoder(exc.errors())},
            ).model_dump()
        ),
        headers={"X-Correlation-ID": get_correlation_id()},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Error interno: %s", exc)

    return JSONResponse(
        status_code=500,
        content=_with_correlation(
            ErrorResponse(
                error="Error interno",
                message="Ocurrio un error inesperado",
                details={"reason": type(exc).__name__},
            ).model_dump()
        ),
        headers={"X-Correlation-ID": get_correlation_id()},
    )


def run() -> None:
    import uvicorn

    from afip_padron_ms.config import get_settings

    settings = get_settings()
    reload = os.getenv("UVICORN_RELOAD", "false").lower() in {"1", "true", "yes"}
    uvicorn.run(
        "afip_padron_ms.main:app",
        host="0.0.0.0",
        port=settings.port,
        reload=reload,
    )


if __name__ == "__main__":
    run()
