from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException

from afip_padron_ms.afip_client import get_afip_client
from afip_padron_ms.schemas import ContribuyenteResponse, ErrorResponse
from afip_padron_ms.utils import is_valid_cuit, normalize_cuit

router = APIRouter(prefix="/api/contribuyente", tags=["contribuyente"])


@router.get(
    "/{cuit}",
    response_model=ContribuyenteResponse,
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
    summary="Consultar contribuyente por CUIT",
    description="Obtiene los datos del padron ARCA (alcance 13) para el CUIT indicado.",
)
def get_contribuyente(
    cuit: str,
    afip: Annotated[Any, Depends(get_afip_client)],
) -> ContribuyenteResponse:
    normalized = normalize_cuit(cuit)

    if not is_valid_cuit(normalized):
        raise HTTPException(
            status_code=400,
            detail={
                "error": "CUIT invalido",
                "message": "El CUIT debe tener 11 digitos numericos",
            },
        )

    try:
        persona = afip.RegisterScopeThirteen.getTaxpayerDetails(int(normalized))
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail={
                "error": "Error en la consulta",
                "message": str(exc),
            },
        ) from exc

    if not persona:
        raise HTTPException(
            status_code=404,
            detail={
                "error": "No encontrado",
                "message": f"No existe contribuyente con CUIT {normalized}",
            },
        )

    return ContribuyenteResponse(cuit=normalized, data=persona)
