from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from afip_padron_ms.acl import authorize_cuit, authorize_service
from afip_padron_ms.afip_client import get_afip_client
from afip_padron_ms.arca import ArcaClient
from afip_padron_ms.auth import require_api_key
from afip_padron_ms.principals import ApiPrincipal
from afip_padron_ms.schemas import ComprobanteResponse, ErrorResponse, ExportacionRequest

router = APIRouter(
    prefix="/api/comprobantes/exportacion",
    tags=["exportacion"],
    dependencies=[Depends(require_api_key)],
)


def _authorized_cuit(principal: ApiPrincipal, raw: str) -> int:
    authorize_service(principal, "wsfex")
    return int(authorize_cuit(principal, raw, "cuit_emisor"))


@router.post(
    "",
    response_model=ComprobanteResponse,
    responses={
        400: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
    },
    summary="Autorizar factura de exportacion (WSFEX)",
)
def autorizar_exportacion(
    body: ExportacionRequest,
    principal: Annotated[ApiPrincipal, Depends(require_api_key)],
    arca: Annotated[ArcaClient, Depends(get_afip_client)],
) -> ComprobanteResponse:
    cuit = _authorized_cuit(principal, body.cuit_emisor)
    try:
        data = arca.wsfex.autorizar(cuit, body.cmp)
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail={
                "error": "Error WSFEX",
                "message": "Fallo al comunicar con ARCA/WSFEX",
                "details": {"reason": type(exc).__name__},
            },
        ) from exc
    return ComprobanteResponse(cuit_emisor=str(cuit), data=data)


@router.get(
    "/ultimo/{cbte_tipo}/{pto_vta}",
    response_model=ComprobanteResponse,
    summary="Ultimo comprobante exportacion",
)
def ultimo_exportacion(
    cbte_tipo: int,
    pto_vta: int,
    cuit_emisor: Annotated[str, Query()],
    principal: Annotated[ApiPrincipal, Depends(require_api_key)],
    arca: Annotated[ArcaClient, Depends(get_afip_client)],
) -> ComprobanteResponse:
    cuit = _authorized_cuit(principal, cuit_emisor)
    try:
        data = arca.wsfex.ultimo(cuit, cbte_tipo, pto_vta)
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail={
                "error": "Error WSFEX",
                "message": "Fallo al comunicar con ARCA/WSFEX",
                "details": {"reason": type(exc).__name__},
            },
        ) from exc
    return ComprobanteResponse(cuit_emisor=str(cuit), data=data)


@router.get(
    "/{cbte_tipo}/{pto_vta}/{cbte_nro}",
    response_model=ComprobanteResponse,
    summary="Consultar comprobante de exportacion",
)
def get_exportacion(
    cbte_tipo: int,
    pto_vta: int,
    cbte_nro: int,
    cuit_emisor: Annotated[str, Query()],
    principal: Annotated[ApiPrincipal, Depends(require_api_key)],
    arca: Annotated[ArcaClient, Depends(get_afip_client)],
) -> ComprobanteResponse:
    cuit = _authorized_cuit(principal, cuit_emisor)
    try:
        data = arca.wsfex.consultar(cuit, cbte_tipo, pto_vta, cbte_nro)
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail={
                "error": "Error WSFEX",
                "message": "Fallo al comunicar con ARCA/WSFEX",
                "details": {"reason": type(exc).__name__},
            },
        ) from exc
    return ComprobanteResponse(cuit_emisor=str(cuit), data=data)
