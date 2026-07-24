from fastapi import APIRouter, Depends, HTTPException

from afip_padron_ms.auth import require_api_key
from afip_padron_ms.qr import build_afip_qr_payload, build_afip_qr_url
from afip_padron_ms.schemas import ErrorResponse, QrRequest, QrResponse
from afip_padron_ms.utils import is_valid_cuit, normalize_cuit

router = APIRouter(
    prefix="/api/comprobantes",
    tags=["qr"],
    dependencies=[Depends(require_api_key)],
)


@router.post(
    "/qr",
    response_model=QrResponse,
    responses={400: {"model": ErrorResponse}},
    summary="Generar payload y URL QR AFIP",
)
def generar_qr(body: QrRequest) -> QrResponse:
    cuit = normalize_cuit(body.cuit)
    if not is_valid_cuit(cuit):
        raise HTTPException(
            status_code=400,
            detail={"error": "CUIT invalido", "message": "cuit debe tener 11 digitos"},
        )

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
