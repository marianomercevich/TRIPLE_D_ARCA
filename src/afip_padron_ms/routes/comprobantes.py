from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from afip_padron_ms.afip_client import get_afip_client
from afip_padron_ms.arca import ArcaClient
from afip_padron_ms.arca.urls import CBTE_TIPOS
from afip_padron_ms.auth import require_api_key
from afip_padron_ms.schemas import (
    ComprobanteCreateRequest,
    ComprobanteResponse,
    ErrorResponse,
    PuntosVentaResponse,
    UltimoComprobanteResponse,
)
from afip_padron_ms.utils import is_valid_cuit, normalize_cuit
from afip_padron_ms.wsfe_payload import build_fecae_req

router = APIRouter(
    prefix="/api",
    tags=["comprobantes"],
    dependencies=[Depends(require_api_key)],
)


def _parse_cuit(cuit: str, label: str = "CUIT") -> int:
    normalized = normalize_cuit(cuit)
    if not is_valid_cuit(normalized):
        raise HTTPException(
            status_code=400,
            detail={
                "error": "CUIT invalido",
                "message": f"El {label} debe tener 11 digitos numericos",
            },
        )
    return int(normalized)


@router.post(
    "/comprobantes",
    response_model=ComprobanteResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    summary="Solicitar CAE (Factura / NC / ND)",
    description=(
        "Emite o solicita CAE via WSFE para el cuit_emisor (cliente con web service "
        "delegado al certificado del MS). Soporta Facturas A/B/C y notas de credito/debito."
    ),
)
def crear_comprobante(
    body: ComprobanteCreateRequest,
    arca: Annotated[ArcaClient, Depends(get_afip_client)],
) -> ComprobanteResponse:
    cuit_emisor = _parse_cuit(body.cuit_emisor, "cuit_emisor")

    if body.cbte_tipo not in CBTE_TIPOS:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "Tipo invalido",
                "message": f"cbteTipo no soportado. Permitidos: {sorted(CBTE_TIPOS)}",
            },
        )

    # Completar numeracion si no viene
    if body.cbte_desde is None or body.cbte_hasta is None:
        try:
            ultimo = arca.ultimo_comprobante(cuit_emisor, body.cbte_tipo, body.pto_vta)
        except Exception as exc:
            raise HTTPException(
                status_code=500,
                detail={
                    "error": "Error WSFE",
                    "message": f"No se pudo obtener ultimo comprobante: {exc}",
                },
            ) from exc
        last_nro = int(ultimo.get("CbteNro") or 0)
        next_nro = last_nro + 1
        body = body.model_copy(update={"cbte_desde": next_nro, "cbte_hasta": next_nro})

    try:
        fe_req = build_fecae_req(body)
        data = arca.solicitar_cae(cuit_emisor, fe_req)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail={"error": "Error WSFE", "message": str(exc)},
        ) from exc

    return ComprobanteResponse(cuit_emisor=str(cuit_emisor), data=data)


@router.get(
    "/comprobantes/ultimo/{cbte_tipo}/{pto_vta}",
    response_model=UltimoComprobanteResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    summary="Ultimo comprobante autorizado",
)
def get_ultimo_comprobante(
    cbte_tipo: int,
    pto_vta: int,
    cuit_emisor: Annotated[str, Query()],
    arca: Annotated[ArcaClient, Depends(get_afip_client)],
) -> UltimoComprobanteResponse:
    cuit = _parse_cuit(cuit_emisor, "cuit_emisor")
    try:
        data = arca.ultimo_comprobante(cuit, cbte_tipo, pto_vta)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail={"error": "Error WSFE", "message": str(exc)},
        ) from exc

    return UltimoComprobanteResponse(
        cuit_emisor=str(cuit),
        cbte_tipo=cbte_tipo,
        pto_vta=pto_vta,
        data=data,
    )


@router.get(
    "/comprobantes/{cbte_tipo}/{pto_vta}/{cbte_nro}",
    response_model=ComprobanteResponse,
    responses={400: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Consultar comprobante emitido",
)
def get_comprobante(
    cbte_tipo: int,
    pto_vta: int,
    cbte_nro: int,
    cuit_emisor: Annotated[str, Query(description="CUIT emisor delegado")],
    arca: Annotated[ArcaClient, Depends(get_afip_client)],
) -> ComprobanteResponse:
    cuit = _parse_cuit(cuit_emisor, "cuit_emisor")
    try:
        data = arca.consultar_comprobante(cuit, cbte_tipo, pto_vta, cbte_nro)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail={"error": "Error WSFE", "message": str(exc)},
        ) from exc

    if not data:
        raise HTTPException(
            status_code=404,
            detail={
                "error": "No encontrado",
                "message": "Comprobante no encontrado en ARCA",
            },
        )

    return ComprobanteResponse(cuit_emisor=str(cuit), data=data)


@router.get(
    "/puntos-venta",
    response_model=PuntosVentaResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    summary="Listar puntos de venta del emisor",
)
def list_puntos_venta(
    cuit_emisor: Annotated[str, Query()],
    arca: Annotated[ArcaClient, Depends(get_afip_client)],
) -> PuntosVentaResponse:
    cuit = _parse_cuit(cuit_emisor, "cuit_emisor")
    try:
        ptos = arca.puntos_venta(cuit)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail={"error": "Error WSFE", "message": str(exc)},
        ) from exc

    return PuntosVentaResponse(cuit_emisor=str(cuit), puntos_venta=ptos)
