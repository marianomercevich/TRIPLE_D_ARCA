from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from afip_padron_ms.acl import authorize_cuit, authorize_service
from afip_padron_ms.afip_client import get_afip_client
from afip_padron_ms.arca import ArcaClient
from afip_padron_ms.arca.urls import SERVICES, resolve_wsdl
from afip_padron_ms.auth import require_api_key
from afip_padron_ms.principals import ApiPrincipal
from afip_padron_ms.schemas import ArcaEjecutarRequest, ArcaEjecutarResponse, ErrorResponse

router = APIRouter(
    prefix="/api/arca",
    tags=["arca-generic"],
    dependencies=[Depends(require_api_key)],
)

_DEFAULT_AUTH_STYLE: dict[str, str] = {
    "wsfe": "wsfe",
    "wscdc": "wsfe",
    "wsfex": "wsfe",
    "padron_a13": "token_sign",
    "constancia": "token_sign",
    "wsct": "auth_request",
    "wscpe": "auth_request",
    "wsremcarne": "auth_request",
}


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
                "default_auth_style": _DEFAULT_AUTH_STYLE.get(s.key, "wsfe"),
            }
            for s in SERVICES.values()
            if s.key != "wsaa"
        ]
    }


@router.post(
    "/ejecutar",
    response_model=ArcaEjecutarResponse,
    responses={
        400: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
    },
    summary="Gateway SOAP generico (Otro web service)",
)
def ejecutar_soap(
    body: ArcaEjecutarRequest,
    principal: Annotated[ApiPrincipal, Depends(require_api_key)],
    arca: Annotated[ArcaClient, Depends(get_afip_client)],
) -> ArcaEjecutarResponse:
    try:
        service_def = resolve_wsdl(body.service, production=False)
    except KeyError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "Servicio invalido", "message": str(exc)},
        ) from exc

    authorize_service(principal, service_def.key)
    cuit = authorize_cuit(principal, body.cuit, "cuit")

    wsid = (body.wsid or service_def.wsid).strip()
    if wsid != service_def.wsid:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "wsid invalido",
                "message": (
                    f"Para el servicio '{service_def.key}' el wsid debe ser "
                    f"'{service_def.wsid}' (recibido '{wsid}')"
                ),
            },
        )

    auth_style = body.auth_style or _DEFAULT_AUTH_STYLE.get(service_def.key, "wsfe")
    inject = body.inject_auth
    if auth_style == "none":
        inject = False

    try:
        data = arca.ejecutar_soap(
            service=service_def.key,
            method=body.method,
            wsid=wsid,
            cuit=int(cuit),
            params=body.params,
            inject_auth=inject,
            auth_style=auth_style,
        )
    except AttributeError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "Metodo invalido", "message": str(exc)},
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail={
                "error": "Error SOAP",
                "message": "Fallo al comunicar con ARCA",
                "details": {"reason": type(exc).__name__},
            },
        ) from exc

    return ArcaEjecutarResponse(service=service_def.key, method=body.method, data=data)
