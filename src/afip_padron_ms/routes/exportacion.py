from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from afip_padron_ms.afip_client import get_afip_client
from afip_padron_ms.arca import ArcaClient
from afip_padron_ms.auth import require_api_key
from afip_padron_ms.schemas import ComprobanteResponse, ErrorResponse, ExportacionRequest
from afip_padron_ms.utils import is_valid_cuit, normalize_cuit

router = APIRouter(
    prefix="/api/comprobantes/exportacion",
    tags=["exportacion"],
    dependencies=[Depends(require_api_key)],
)


def _cuit(raw: str) -> int:
    n = normalize_cuit(raw)
    if not is_valid_cuit(n):
        raise HTTPException(
            status_code=400,
            detail={"error": "CUIT invalido", "message": "cuit_emisor invalido"},
        )
    return int(n)


@router.post(
    "",
    response_model=ComprobanteResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    summary="Autorizar factura de exportacion (WSFEX)",
)
def autorizar_exportacion(
    body: ExportacionRequest,
    arca: Annotated[ArcaClient, Depends(get_afip_client)],
) -> ComprobanteResponse:
    cuit = _cuit(body.cuit_emisor)
    try:
        data = arca.wsfex.autorizar(cuit, body.cmp)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail={"error": "Error WSFEX", "message": str(exc)},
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
    arca: Annotated[ArcaClient, Depends(get_afip_client)],
) -> ComprobanteResponse:
    cuit = _cuit(cuit_emisor)
    try:
        data = arca.wsfex.ultimo(cuit, cbte_tipo, pto_vta)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail={"error": "Error WSFEX", "message": str(exc)},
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
    arca: Annotated[ArcaClient, Depends(get_afip_client)],
) -> ComprobanteResponse:
    cuit = _cuit(cuit_emisor)
    try:
        data = arca.wsfex.consultar(cuit, cbte_tipo, pto_vta, cbte_nro)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail={"error": "Error WSFEX", "message": str(exc)},
        ) from exc
    return ComprobanteResponse(cuit_emisor=str(cuit), data=data)
