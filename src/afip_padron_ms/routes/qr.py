from typing import Annotated

from fastapi import APIRouter, Depends

from afip_padron_ms.acl import authorize_cuit, authorize_service
from afip_padron_ms.auth import require_api_key
from afip_padron_ms.principals import ApiPrincipal
from afip_padron_ms.qr import build_afip_qr_payload, build_afip_qr_url
from afip_padron_ms.schemas import ErrorResponse, QrRequest, QrResponse

router = APIRouter(
    prefix="/api/comprobantes",
    tags=["qr"],
    dependencies=[Depends(require_api_key)],
)


@router.post(
    "/qr",
    response_model=QrResponse,
    responses={400: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
    summary="Generar payload y URL QR AFIP",
)
def generar_qr(
    body: QrRequest,
    principal: Annotated[ApiPrincipal, Depends(require_api_key)],
) -> QrResponse:
    authorize_service(principal, "qr")
    cuit = authorize_cuit(principal, body.cuit, "cuit")

    payload = build_afip_qr_payload(
        fecha=body.fecha,
        cuit=int(cuit),
        pto_vta=body.pto_vta,
        tipo_cmp=body.tipo_cmp,
        nro_cmp=body.nro_cmp,
        importe=body.importe,
        moneda=body.moneda,
        ctz=body.ctz,
        tipo_doc_rec=body.tipo_doc_rec,
        nro_doc_rec=body.nro_doc_rec,
        tipo_cod_aut=body.tipo_cod_aut,
        cod_aut=body.cod_aut,
    )
    return QrResponse(payload=payload, url=build_afip_qr_url(payload))
