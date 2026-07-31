from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from afip_padron_ms.acl import authorize_service
from afip_padron_ms.afip_client import get_afip_client
from afip_padron_ms.arca import ArcaClient
from afip_padron_ms.auth import require_api_key
from afip_padron_ms.fiscal import build_fiscal_summary
from afip_padron_ms.principals import ApiPrincipal
from afip_padron_ms.schemas import ContribuyenteResponse, ErrorResponse, FiscalResponse
from afip_padron_ms.utils import is_valid_cuit, normalize_cuit

router = APIRouter(
    prefix="/api/contribuyente",
    tags=["contribuyente"],
    dependencies=[Depends(require_api_key)],
)


@router.get(
    "/{cuit}",
    response_model=ContribuyenteResponse,
    responses={
        400: {"model": ErrorResponse},
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
    },
    summary="Consultar contribuyente por CUIT",
    description=(
        "Obtiene datos del padron ARCA (alcance 13) y la constancia de inscripcion "
        "con condicion frente al IVA para el CUIT indicado."
    ),
)
def get_contribuyente(
    cuit: str,
    principal: Annotated[ApiPrincipal, Depends(require_api_key)],
    arca: Annotated[ArcaClient, Depends(get_afip_client)],
) -> ContribuyenteResponse:
    authorize_service(principal, "padron_a13")
    authorize_service(principal, "constancia")

    normalized = normalize_cuit(cuit)
    if not is_valid_cuit(normalized):
        raise HTTPException(
            status_code=400,
            detail={
                "error": "CUIT invalido",
                "message": "El CUIT debe ser un CUIT valido de 11 digitos",
            },
        )

    cuit_int = int(normalized)

    try:
        padron = arca.get_padron(cuit_int)
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail={
                "error": "Error en la consulta",
                "message": "Fallo al consultar padron ARCA",
                "details": {"reason": type(exc).__name__},
            },
        ) from exc

    if not padron:
        raise HTTPException(
            status_code=404,
            detail={
                "error": "No encontrado",
                "message": f"No existe contribuyente con CUIT {normalized}",
            },
        )

    try:
        constancia = arca.get_constancia(cuit_int)
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail={
                "error": "Error en la consulta fiscal",
                "message": "Fallo al consultar constancia ARCA",
                "details": {"reason": type(exc).__name__},
            },
        ) from exc

    if not constancia:
        raise HTTPException(
            status_code=404,
            detail={
                "error": "No encontrado",
                "message": f"No existe constancia de inscripcion para CUIT {normalized}",
            },
        )

    fiscal = build_fiscal_summary(constancia)

    return ContribuyenteResponse(
        cuit=normalized,
        data=padron,
        fiscal=FiscalResponse(**fiscal),
    )
