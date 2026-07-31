from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException

from afip_padron_ms.acl import authorize_cuit, authorize_service
from afip_padron_ms.afip_client import get_afip_client
from afip_padron_ms.arca import ArcaClient
from afip_padron_ms.auth import require_api_key
from afip_padron_ms.principals import ApiPrincipal
from afip_padron_ms.schemas import ErrorResponse, VerticalCallRequest

router = APIRouter(
    prefix="/api",
    tags=["verticales"],
    dependencies=[Depends(require_api_key)],
)

_SERVICE_BY_KIND = {
    "turismo": "wsct",
    "carta-porte": "wscpe",
    "remitos-carnicos": "wsremcarne",
}


def _call_vertical(
    principal: ApiPrincipal,
    arca: ArcaClient,
    kind: Literal["turismo", "carta-porte", "remitos-carnicos"],
    body: VerticalCallRequest,
) -> dict:
    service = _SERVICE_BY_KIND[kind]
    authorize_service(principal, service)
    cuit = int(authorize_cuit(principal, body.cuit, "cuit"))
    try:
        if kind == "turismo":
            data = arca.wsct.call(cuit, body.method, body.params)
        elif kind == "carta-porte":
            data = arca.wscpe.call(cuit, body.method, body.params)
        else:
            data = arca.wsremcarne.call(cuit, body.method, body.params)
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail={
                "error": f"Error {kind}",
                "message": "Fallo al comunicar con ARCA",
                "details": {"reason": type(exc).__name__},
            },
        ) from exc
    return {"cuit": str(cuit), "method": body.method, "data": data}


@router.post(
    "/turismo/ejecutar",
    responses={
        400: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
    },
    summary="Ejecutar metodo WSCT (turismo)",
)
def turismo_ejecutar(
    body: VerticalCallRequest,
    principal: Annotated[ApiPrincipal, Depends(require_api_key)],
    arca: Annotated[ArcaClient, Depends(get_afip_client)],
) -> dict:
    return _call_vertical(principal, arca, "turismo", body)


@router.post(
    "/carta-porte/ejecutar",
    responses={
        400: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
    },
    summary="Ejecutar metodo WSCPE (carta de porte)",
)
def carta_porte_ejecutar(
    body: VerticalCallRequest,
    principal: Annotated[ApiPrincipal, Depends(require_api_key)],
    arca: Annotated[ArcaClient, Depends(get_afip_client)],
) -> dict:
    return _call_vertical(principal, arca, "carta-porte", body)


@router.post(
    "/remitos-carnicos/ejecutar",
    responses={
        400: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
    },
    summary="Ejecutar metodo remito electronico carnico",
)
def remito_ejecutar(
    body: VerticalCallRequest,
    principal: Annotated[ApiPrincipal, Depends(require_api_key)],
    arca: Annotated[ArcaClient, Depends(get_afip_client)],
) -> dict:
    return _call_vertical(principal, arca, "remitos-carnicos", body)
