from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, HTTPException, Query

from afip_padron_ms.acl import authorize_cuit, authorize_service
from afip_padron_ms.afip_client import get_afip_client
from afip_padron_ms.arca import ArcaClient
from afip_padron_ms.arca.urls import CBTE_TIPOS
from afip_padron_ms.audit import AuditStore
from afip_padron_ms.auth import require_api_key
from afip_padron_ms.config import Settings, get_settings
from afip_padron_ms.idempotency import IdempotencyStore, request_fingerprint
from afip_padron_ms.observability import get_correlation_id
from afip_padron_ms.principals import ApiPrincipal
from afip_padron_ms.schemas import (
    ComprobanteCreateRequest,
    ComprobanteResponse,
    ErrorResponse,
    PuntosVentaResponse,
    UltimoComprobanteResponse,
)
from afip_padron_ms.wsfe_payload import build_fecae_req
from afip_padron_ms.wsfe_result import extract_det_response, interpret_cae_response

router = APIRouter(
    prefix="/api",
    tags=["comprobantes"],
    dependencies=[Depends(require_api_key)],
)


def _idem_store(settings: Settings) -> IdempotencyStore:
    return IdempotencyStore(settings.idempotency_dir)


def _audit_store(settings: Settings) -> AuditStore:
    return AuditStore(settings.audit_dir)


def _extract_cae(data: dict[str, Any]) -> str | None:
    det = extract_det_response(data)
    if not det:
        return None
    cae = det.get("CAE")
    return str(cae) if cae else None


def _audit_emission(
    settings: Settings,
    *,
    principal: ApiPrincipal,
    body: ComprobanteCreateRequest,
    cuit_emisor: int,
    event: str,
    resultado: str | None = None,
    cae: str | None = None,
    observaciones: list[dict[str, Any]] | None = None,
    error_reason: str | None = None,
    status_code: int | None = None,
) -> None:
    try:
        _audit_store(settings).append(
            {
                "event": event,
                "principal": principal.name,
                "cuit_emisor": str(cuit_emisor),
                "cbte_tipo": body.cbte_tipo,
                "pto_vta": body.pto_vta,
                "cbte_desde": body.cbte_desde,
                "cbte_hasta": body.cbte_hasta,
                "resultado": resultado,
                "cae": cae,
                "observaciones": observaciones or [],
                "error_reason": error_reason,
                "status_code": status_code,
                "correlation_id": get_correlation_id(),
            }
        )
    except OSError:
        # No bloquear la emision si el volumen de auditoria falla.
        pass


def _wsfe_http_error(exc: Exception) -> HTTPException:
    return HTTPException(
        status_code=502,
        detail={
            "error": "Error WSFE",
            "message": "Fallo al comunicar con ARCA/WSFE",
            "details": {"reason": type(exc).__name__},
        },
    )


@router.post(
    "/comprobantes",
    response_model=ComprobanteResponse,
    responses={
        400: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
    },
    summary="Solicitar CAE (Factura / NC / ND)",
    description=(
        "Emite o solicita CAE via WSFE para el cuit_emisor (cliente con web service "
        "delegado al certificado del MS). Soporta Facturas A/B/C y notas de credito/debito. "
        "Header opcional Idempotency-Key para reintentos seguros."
    ),
)
def crear_comprobante(
    body: ComprobanteCreateRequest,
    principal: Annotated[ApiPrincipal, Depends(require_api_key)],
    arca: Annotated[ArcaClient, Depends(get_afip_client)],
    settings: Annotated[Settings, Depends(get_settings)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> ComprobanteResponse:
    authorize_service(principal, "wsfe")
    cuit_emisor = int(authorize_cuit(principal, body.cuit_emisor, "cuit_emisor"))

    if body.cbte_tipo not in CBTE_TIPOS:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "Tipo invalido",
                "message": f"cbteTipo no soportado. Permitidos: {sorted(CBTE_TIPOS)}",
            },
        )

    store = _idem_store(settings)
    fingerprint = request_fingerprint(body.model_dump(by_alias=True, mode="json"))

    if idempotency_key:
        cached = store.get(principal.name, idempotency_key)
        if cached:
            if cached.get("request_hash") != fingerprint:
                raise HTTPException(
                    status_code=409,
                    detail={
                        "error": "Conflicto de idempotencia",
                        "message": (
                            "Idempotency-Key ya usada con un payload distinto. "
                            "Usa otra clave o reenvia el mismo body."
                        ),
                    },
                )
            return ComprobanteResponse(**cached["body"])

    with store.numbering_lock(str(cuit_emisor), body.cbte_tipo, body.pto_vta):
        if body.cbte_desde is None or body.cbte_hasta is None:
            try:
                ultimo = arca.ultimo_comprobante(cuit_emisor, body.cbte_tipo, body.pto_vta)
            except Exception as exc:
                _audit_emission(
                    settings,
                    principal=principal,
                    body=body,
                    cuit_emisor=cuit_emisor,
                    event="emision_error",
                    error_reason=type(exc).__name__,
                    status_code=502,
                )
                raise _wsfe_http_error(exc) from exc
            last_nro = int(ultimo.get("CbteNro") or 0)
            next_nro = last_nro + 1
            body = body.model_copy(update={"cbte_desde": next_nro, "cbte_hasta": next_nro})

        try:
            fe_req = build_fecae_req(body)
            data = arca.solicitar_cae(cuit_emisor, fe_req)
        except Exception as exc:
            _audit_emission(
                settings,
                principal=principal,
                body=body,
                cuit_emisor=cuit_emisor,
                event="emision_error",
                error_reason=type(exc).__name__,
                status_code=502,
            )
            raise _wsfe_http_error(exc) from exc

    resultado, observaciones = interpret_cae_response(data if isinstance(data, dict) else {})
    response = ComprobanteResponse(
        cuit_emisor=str(cuit_emisor),
        resultado=resultado,
        observaciones=observaciones,
        data=data if isinstance(data, dict) else {"raw": data},
    )
    cae = _extract_cae(data if isinstance(data, dict) else {})

    if resultado == "R":
        _audit_emission(
            settings,
            principal=principal,
            body=body,
            cuit_emisor=cuit_emisor,
            event="emision_rechazada",
            resultado=resultado,
            observaciones=observaciones,
            status_code=422,
        )
        raise HTTPException(
            status_code=422,
            detail={
                "error": "Comprobante rechazado",
                "message": "ARCA rechazo la solicitud de CAE",
                "details": {
                    "resultado": resultado,
                    "observaciones": observaciones,
                    "data": response.data,
                },
            },
        )

    _audit_emission(
        settings,
        principal=principal,
        body=body,
        cuit_emisor=cuit_emisor,
        event="emision_ok",
        resultado=resultado,
        cae=cae,
        observaciones=observaciones,
        status_code=200,
    )

    if idempotency_key:
        store.put(
            principal.name,
            idempotency_key,
            request_hash=fingerprint,
            status_code=200,
            body=response.model_dump(mode="json"),
        )

    return response


@router.get(
    "/comprobantes/ultimo/{cbte_tipo}/{pto_vta}",
    response_model=UltimoComprobanteResponse,
    responses={400: {"model": ErrorResponse}, 502: {"model": ErrorResponse}},
    summary="Ultimo comprobante autorizado",
)
def get_ultimo_comprobante(
    cbte_tipo: int,
    pto_vta: int,
    cuit_emisor: Annotated[str, Query()],
    principal: Annotated[ApiPrincipal, Depends(require_api_key)],
    arca: Annotated[ArcaClient, Depends(get_afip_client)],
) -> UltimoComprobanteResponse:
    authorize_service(principal, "wsfe")
    cuit = int(authorize_cuit(principal, cuit_emisor, "cuit_emisor"))
    try:
        data = arca.ultimo_comprobante(cuit, cbte_tipo, pto_vta)
    except Exception as exc:
        raise _wsfe_http_error(exc) from exc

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
    principal: Annotated[ApiPrincipal, Depends(require_api_key)],
    arca: Annotated[ArcaClient, Depends(get_afip_client)],
) -> ComprobanteResponse:
    authorize_service(principal, "wsfe")
    cuit = int(authorize_cuit(principal, cuit_emisor, "cuit_emisor"))
    try:
        data = arca.consultar_comprobante(cuit, cbte_tipo, pto_vta, cbte_nro)
    except Exception as exc:
        raise _wsfe_http_error(exc) from exc

    if not data:
        raise HTTPException(
            status_code=404,
            detail={
                "error": "No encontrado",
                "message": "Comprobante no encontrado en ARCA",
            },
        )

    resultado, observaciones = interpret_cae_response(data if isinstance(data, dict) else {})
    return ComprobanteResponse(
        cuit_emisor=str(cuit),
        resultado=resultado if resultado != "U" else None,
        observaciones=observaciones,
        data=data,
    )


@router.get(
    "/puntos-venta",
    response_model=PuntosVentaResponse,
    responses={400: {"model": ErrorResponse}, 502: {"model": ErrorResponse}},
    summary="Listar puntos de venta del emisor",
)
def list_puntos_venta(
    cuit_emisor: Annotated[str, Query()],
    principal: Annotated[ApiPrincipal, Depends(require_api_key)],
    arca: Annotated[ArcaClient, Depends(get_afip_client)],
) -> PuntosVentaResponse:
    authorize_service(principal, "wsfe")
    cuit = int(authorize_cuit(principal, cuit_emisor, "cuit_emisor"))
    try:
        ptos = arca.puntos_venta(cuit)
    except Exception as exc:
        raise _wsfe_http_error(exc) from exc

    return PuntosVentaResponse(cuit_emisor=str(cuit), puntos_venta=ptos)
