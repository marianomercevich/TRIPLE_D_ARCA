from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from afip_padron_ms.afip_client import get_afip_client
from afip_padron_ms.arca import ArcaClient
from afip_padron_ms.auth import require_api_key
from afip_padron_ms.config import get_settings
from afip_padron_ms.schemas import ConstatacionRequest, ConstatacionResponse, ErrorResponse
from afip_padron_ms.utils import is_valid_cuit, normalize_cuit

router = APIRouter(
    prefix="/api/constataciones",
    tags=["constataciones"],
    dependencies=[Depends(require_api_key)],
)


@router.post(
    "",
    response_model=ConstatacionResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    summary="Constatar comprobante (WSCDC)",
    description=(
        "Valida un comprobante electronico emitido (CAE/CAEA) via WSCDC. "
        "Requiere que wscdc este autorizado en el certificado del MS."
    ),
)
def constatar_comprobante(
    body: ConstatacionRequest,
    arca: Annotated[ArcaClient, Depends(get_afip_client)],
) -> ConstatacionResponse:
    cuit_consulta_raw = body.cuit_consulta or get_settings().afip_cuit
    cuit_consulta = normalize_cuit(cuit_consulta_raw)
    cuit_emisor = normalize_cuit(body.cuit_emisor)

    if not is_valid_cuit(cuit_consulta) or not is_valid_cuit(cuit_emisor):
        raise HTTPException(
            status_code=400,
            detail={
                "error": "CUIT invalido",
                "message": "cuit_consulta y cuitEmisor deben tener 11 digitos",
            },
        )

    cmp_req: dict = {
        "CbteModo": body.cbte_modo,
        "CuitEmisor": int(cuit_emisor),
        "PtoVta": body.pto_vta,
        "CbteTipo": body.cbte_tipo,
        "CbteNro": body.cbte_nro,
        "CbteFch": body.cbte_fch,
        "ImpTotal": body.imp_total,
        "CodAutorizacion": body.cod_autorizacion,
    }
    if body.doc_tipo_receptor:
        cmp_req["DocTipoReceptor"] = body.doc_tipo_receptor
    if body.doc_nro_receptor:
        cmp_req["DocNroReceptor"] = body.doc_nro_receptor

    try:
        data = arca.constatar_comprobante(int(cuit_consulta), cmp_req)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail={"error": "Error WSCDC", "message": str(exc)},
        ) from exc

    return ConstatacionResponse(data=data)
