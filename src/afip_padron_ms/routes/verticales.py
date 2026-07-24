from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException

from afip_padron_ms.afip_client import get_afip_client
from afip_padron_ms.arca import ArcaClient
from afip_padron_ms.auth import require_api_key
from afip_padron_ms.schemas import ErrorResponse, VerticalCallRequest
from afip_padron_ms.utils import is_valid_cuit, normalize_cuit

router = APIRouter(
    prefix="/api",
    tags=["verticales"],
    dependencies=[Depends(require_api_key)],
)


def _cuit(raw: str) -> int:
    n = normalize_cuit(raw)
    if not is_valid_cuit(n):
        raise HTTPException(
            status_code=400,
            detail={"error": "CUIT invalido", "message": "cuit invalido"},
        )
    return int(n)


def _call_vertical(
    arca: ArcaClient,
    kind: Literal["turismo", "carta-porte", "remitos-carnicos"],
    body: VerticalCallRequest,
) -> dict:
    cuit = _cuit(body.cuit)
    try:
        if kind == "turismo":
            data = arca.wsct.call(cuit, body.method, body.params)
        elif kind == "carta-porte":
            data = arca.wscpe.call(cuit, body.method, body.params)
        else:
            data = arca.wsremcarne.call(cuit, body.method, body.params)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail={"error": f"Error {kind}", "message": str(exc)},
        ) from exc
    return {"cuit": str(cuit), "method": body.method, "data": data}


@router.post(
    "/turismo/ejecutar",
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    summary="Ejecutar metodo WSCT (turismo)",
)
def turismo_ejecutar(
    body: VerticalCallRequest,
    arca: Annotated[ArcaClient, Depends(get_afip_client)],
) -> dict:
    return _call_vertical(arca, "turismo", body)


@router.post(
    "/carta-porte/ejecutar",
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    summary="Ejecutar metodo WSCPE (carta de porte)",
)
def carta_porte_ejecutar(
    body: VerticalCallRequest,
    arca: Annotated[ArcaClient, Depends(get_afip_client)],
) -> dict:
    return _call_vertical(arca, "carta-porte", body)


@router.post(
    "/remitos-carnicos/ejecutar",
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    summary="Ejecutar metodo remito electronico carnico",
)
def remito_ejecutar(
    body: VerticalCallRequest,
    arca: Annotated[ArcaClient, Depends(get_afip_client)],
) -> dict:
    return _call_vertical(arca, "remitos-carnicos", body)
