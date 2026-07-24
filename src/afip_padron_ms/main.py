import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from afip_padron_ms import __version__
from afip_padron_ms.routes import (
    arca_generic_router,
    comprobantes_router,
    constataciones_router,
    contribuyente_router,
    exportacion_router,
    qr_router,
    verticales_router,
)
from afip_padron_ms.schemas import ErrorResponse, HealthResponse

logger = logging.getLogger(__name__)

app = FastAPI(
    title="afip-padron-ms",
    description=(
        "Gateway ARCA consumible (WSAA + SOAP) para Triple D. "
        "Padron, WSFE (A/B/C/NC/ND/MiPyME), WSFEX, WSCDC, turismo, carta de porte, "
        "remito carnico, gateway generico y helper QR. Auth: X-API-Key o Bearer."
    ),
    version=__version__,
)

app.include_router(contribuyente_router)
app.include_router(exportacion_router)
app.include_router(qr_router)
app.include_router(comprobantes_router)
app.include_router(constataciones_router)
app.include_router(arca_generic_router)
app.include_router(verticales_router)


@app.get("/health", response_model=HealthResponse, tags=["health"])
def health() -> HealthResponse:
    return HealthResponse()


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    if isinstance(exc.detail, dict):
        payload = exc.detail
    else:
        payload = {
            "error": "Error en la consulta",
            "message": str(exc.detail),
        }

    return JSONResponse(status_code=exc.status_code, content=payload)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content=ErrorResponse(
            error="Solicitud invalida",
            message="Los parametros de la solicitud no son validos",
            details={"errors": exc.errors()},
        ).model_dump(),
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Error interno: %s", exc)

    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error="Error interno",
            message=str(exc),
        ).model_dump(),
    )


def run() -> None:
    import uvicorn

    from afip_padron_ms.config import get_settings

    settings = get_settings()
    uvicorn.run(
        "afip_padron_ms.main:app",
        host="0.0.0.0",
        port=settings.port,
        reload=True,
    )


if __name__ == "__main__":
    run()
