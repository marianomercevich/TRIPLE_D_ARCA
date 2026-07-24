from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from afip_padron_ms.afip_client import get_afip_client
from afip_padron_ms.arca import ArcaClient
from afip_padron_ms.arca.urls import SERVICES
from afip_padron_ms.auth import require_api_key
from afip_padron_ms.schemas import ArcaEjecutarRequest, ArcaEjecutarResponse, ErrorResponse
from afip_padron_ms.utils import is_valid_cuit, normalize_cuit

router = APIRouter(
    prefix="/api/arca",
    tags=["arca-generic"],
    dependencies=[Depends(require_api_key)],
)


@router.get(
    "/servicios",
    summary="Listar servicios SOAP en allowlist",
)
def list_servicios() -> dict:
    return {
        "servicios": [
            {
                "key": s.key,
                "wsid": s.wsid,
                "description": s.description,
            }
            for s in SERVICES.values()
            if s.key != "wsaa"
        ]
    }


@router.post(
    "/ejecutar",
    response_model=ArcaEjecutarResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    summary="Gateway SOAP generico (Otro web service)",
)
def ejecutar_soap(
    body: ArcaEjecutarRequest,
    arca: Annotated[ArcaClient, Depends(get_afip_client)],
) -> ArcaEjecutarResponse:
    cuit = normalize_cuit(body.cuit)
    if not is_valid_cuit(cuit):
        raise HTTPException(
            status_code=400,
            detail={"error": "CUIT invalido", "message": "cuit debe tener 11 digitos"},
        )

    auth_style = body.auth_style
    inject = body.inject_auth
    if auth_style == "none":
        inject = False

    try:
        data = arca.ejecutar_soap(
            service=body.service,
            method=body.method,
            wsid=body.wsid,
            cuit=int(cuit),
            params=body.params,
            inject_auth=inject,
            auth_style=auth_style,
        )
    except KeyError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "Servicio invalido", "message": str(exc)},
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail={"error": "Error SOAP", "message": str(exc)},
        ) from exc

    return ArcaEjecutarResponse(service=body.service, method=body.method, data=data)
