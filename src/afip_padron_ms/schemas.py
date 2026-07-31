from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from afip_padron_ms.wsfe_result import is_nc_nd

_DATE_AAAAMMDD = re.compile(r"^\d{8}$")
_MONEY_QUANT = Decimal("0.01")


def _as_decimal(value: float | int | str | Decimal) -> Decimal:
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Importe invalido: {value}") from exc


def _money(value: float | int | str | Decimal) -> Decimal:
    return _as_decimal(value).quantize(_MONEY_QUANT, rounding=ROUND_HALF_UP)


class HealthResponse(BaseModel):
    status: str = "ok"


class ReadinessResponse(BaseModel):
    status: str
    environment: str
    checks: dict[str, bool]


class ErrorResponse(BaseModel):
    error: str
    message: str
    details: dict[str, Any] | None = None


class FiscalResponse(BaseModel):
    condicion_iva: str = Field(description="Condicion frente al IVA inferida desde la constancia")
    impuestos: list[dict[str, Any]] = Field(description="Impuestos registrados en ARCA")
    categoria_monotributo: dict[str, Any] | None = Field(
        default=None, description="Categoria de monotributo si aplica"
    )
    data: dict[str, Any] = Field(description="Respuesta completa de constancia de inscripcion")


class ContribuyenteResponse(BaseModel):
    cuit: str = Field(description="CUIT consultado (11 digitos)")
    data: dict[str, Any] = Field(description="Datos del padron ARCA (alcance 13)")
    fiscal: FiscalResponse = Field(description="Datos fiscales de constancia de inscripcion")


class AlicuotaIva(BaseModel):
    id: int = Field(description="Id alicuota IVA ARCA (ej 5=21%)")
    base_imp: float = Field(alias="baseImp")
    importe: float

    model_config = {"populate_by_name": True}


class Tributo(BaseModel):
    id: int
    desc: str | None = None
    base_imp: float = Field(alias="baseImp")
    alic: float = 0
    importe: float

    model_config = {"populate_by_name": True}


class ComprobanteAsociado(BaseModel):
    tipo: int
    pto_vta: int = Field(alias="ptoVta")
    nro: int
    cuit: str | None = None
    cbte_fch: str | None = Field(default=None, alias="cbteFch")

    model_config = {"populate_by_name": True}


class ComprobanteCreateRequest(BaseModel):
    """Solicitud de CAE via WSFE (Factura / NC / ND A-B-C)."""

    cuit_emisor: str = Field(description="CUIT del emisor (cliente con WS delegado)")
    cbte_tipo: int = Field(
        alias="cbteTipo",
        description="Tipo: 1/6/11 factura; 2/3/7/8/12/13 NC-ND; 201-213 FCE MiPyME",
    )
    pto_vta: int = Field(alias="ptoVta", gt=0)
    concepto: int = Field(
        description="1=Productos, 2=Servicios, 3=Productos y Servicios",
        ge=1,
        le=3,
    )
    doc_tipo: int = Field(alias="docTipo", description="80=CUIT, 96=DNI, 99=Consumidor Final")
    doc_nro: int = Field(alias="docNro", ge=0)
    cbte_desde: int | None = Field(default=None, alias="cbteDesde", gt=0)
    cbte_hasta: int | None = Field(default=None, alias="cbteHasta", gt=0)
    cbte_fch: str = Field(alias="cbteFch", description="Fecha AAAAMMDD")
    imp_total: float = Field(alias="impTotal")
    imp_tot_conc: float = Field(default=0, alias="impTotConc")
    imp_neto: float = Field(alias="impNeto")
    imp_op_ex: float = Field(default=0, alias="impOpEx")
    imp_iva: float = Field(default=0, alias="impIVA")
    imp_trib: float = Field(default=0, alias="impTrib")
    mon_id: str = Field(default="PES", alias="monId")
    mon_cotiz: float = Field(default=1, alias="monCotiz", gt=0)
    condicion_iva_receptor_id: int | None = Field(
        default=None,
        alias="condicionIVAReceptorId",
        description="Condicion IVA del receptor (RG 5616). Ej: 5=Consumidor Final, 1=RI",
    )
    fch_serv_desde: str | None = Field(default=None, alias="fchServDesde")
    fch_serv_hasta: str | None = Field(default=None, alias="fchServHasta")
    fch_vto_pago: str | None = Field(default=None, alias="fchVtoPago")
    iva: list[AlicuotaIva] | None = None
    tributos: list[Tributo] | None = None
    cbtes_asoc: list[ComprobanteAsociado] | None = Field(
        default=None,
        alias="cbtesAsoc",
        description="Comprobantes asociados (obligatorio en NC/ND)",
    )
    # Campos opcionales FCE MiPyME
    opcionales: list[dict[str, Any]] | None = Field(
        default=None,
        description="Opcionales WSFE (ej. CBU, referencia FCE)",
    )

    model_config = {"populate_by_name": True}

    @field_validator("cbte_fch", "fch_serv_desde", "fch_serv_hasta", "fch_vto_pago")
    @classmethod
    def validate_dates(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if not _DATE_AAAAMMDD.fullmatch(value):
            raise ValueError("La fecha debe tener formato AAAAMMDD")
        return value

    @model_validator(mode="after")
    def validate_fiscal_rules(self) -> ComprobanteCreateRequest:
        if self.cbte_desde is not None and self.cbte_hasta is not None:
            if self.cbte_desde != self.cbte_hasta:
                raise ValueError("cbteDesde y cbteHasta deben ser iguales (un comprobante)")

        if is_nc_nd(self.cbte_tipo) and not self.cbtes_asoc:
            raise ValueError("cbtesAsoc es obligatorio para notas de credito/debito")

        if self.concepto in (2, 3):
            if not self.fch_serv_desde or not self.fch_serv_hasta or not self.fch_vto_pago:
                raise ValueError(
                    "Para concepto servicios se requieren fchServDesde, fchServHasta y fchVtoPago"
                )

        amounts = [
            self.imp_total,
            self.imp_tot_conc,
            self.imp_neto,
            self.imp_op_ex,
            self.imp_iva,
            self.imp_trib,
        ]
        if any(_money(v) < 0 for v in amounts):
            raise ValueError("Los importes no pueden ser negativos")

        expected = _money(
            _money(self.imp_neto)
            + _money(self.imp_tot_conc)
            + _money(self.imp_op_ex)
            + _money(self.imp_iva)
            + _money(self.imp_trib)
        )
        if expected != _money(self.imp_total):
            raise ValueError(
                "impTotal debe ser igual a impNeto + impTotConc + impOpEx + impIVA + impTrib "
                f"(esperado {expected})"
            )

        if self.iva:
            iva_sum = sum((_money(a.importe) for a in self.iva), Decimal("0.00"))
            if iva_sum != _money(self.imp_iva):
                raise ValueError("La suma de IVA.importe debe coincidir con impIVA")

        if self.tributos:
            trib_sum = sum((_money(t.importe) for t in self.tributos), Decimal("0.00"))
            if trib_sum != _money(self.imp_trib):
                raise ValueError("La suma de tributos.importe debe coincidir con impTrib")

        return self


class ComprobanteResponse(BaseModel):
    cuit_emisor: str
    resultado: str | None = Field(default=None, description="Resultado WSFE normalizado: A/R/P")
    observaciones: list[dict[str, Any]] = Field(default_factory=list)
    data: dict[str, Any] = Field(description="Respuesta cruda WSFE")


class PuntosVentaResponse(BaseModel):
    cuit_emisor: str
    puntos_venta: list[dict[str, Any]]


class UltimoComprobanteResponse(BaseModel):
    cuit_emisor: str
    cbte_tipo: int
    pto_vta: int
    data: dict[str, Any]


class ConstatacionRequest(BaseModel):
    cuit_consulta: str | None = Field(
        default=None,
        description="CUIT autenticado en WSCDC (default: CUIT del certificado del MS)",
    )
    cbte_modo: str = Field(default="CAE", alias="cbteModo", description="CAE o CAEA")
    cuit_emisor: str = Field(alias="cuitEmisor")
    pto_vta: int = Field(alias="ptoVta")
    cbte_tipo: int = Field(alias="cbteTipo")
    cbte_nro: int = Field(alias="cbteNro")
    cbte_fch: str = Field(alias="cbteFch", description="Fecha AAAAMMDD")
    imp_total: float = Field(alias="impTotal")
    cod_autorizacion: str = Field(alias="codAutorizacion")
    doc_tipo_receptor: str | None = Field(default=None, alias="docTipoReceptor")
    doc_nro_receptor: str | None = Field(default=None, alias="docNroReceptor")

    model_config = {"populate_by_name": True}


class ConstatacionResponse(BaseModel):
    data: dict[str, Any]


class ArcaEjecutarRequest(BaseModel):
    service: str = Field(description="Clave allowlist: wsfe, wsfex, wsct, wscpe, ...")
    method: str = Field(description="Nombre del metodo SOAP")
    wsid: str | None = Field(
        default=None,
        description="Opcional: se deriva del servicio allowlist si se omite",
    )
    cuit: str = Field(description="CUIT Auth / representado")
    params: dict[str, Any] = Field(default_factory=dict)
    inject_auth: bool = True
    auth_style: Literal["wsfe", "token_sign", "auth_request", "none"] | None = Field(
        default=None,
        description="Opcional: wsfe | token_sign | auth_request | none (default segun servicio)",
    )


class ArcaEjecutarResponse(BaseModel):
    service: str
    method: str
    data: dict[str, Any]


class QrRequest(BaseModel):
    fecha: str = Field(description="YYYY-MM-DD")
    cuit: str
    pto_vta: int = Field(alias="ptoVta")
    tipo_cmp: int = Field(alias="tipoCmp")
    nro_cmp: int = Field(alias="nroCmp")
    importe: float
    moneda: str = "PES"
    ctz: float = 1
    tipo_doc_rec: int | None = Field(default=None, alias="tipoDocRec")
    nro_doc_rec: int | None = Field(default=None, alias="nroDocRec")
    tipo_cod_aut: str = Field(default="E", alias="tipoCodAut")
    cod_aut: str = Field(alias="codAut")

    model_config = {"populate_by_name": True}


class QrResponse(BaseModel):
    payload: dict[str, Any]
    url: str


class ExportacionRequest(BaseModel):
    cuit_emisor: str
    cmp: dict[str, Any] = Field(description="Estructura Cmp de WSFEX FEXAuthorize")


class VerticalCallRequest(BaseModel):
    cuit: str
    method: str
    params: dict[str, Any] = Field(default_factory=dict)
