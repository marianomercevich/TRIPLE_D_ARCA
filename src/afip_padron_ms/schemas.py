from typing import Any

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = "ok"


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
    pto_vta: int = Field(alias="ptoVta")
    concepto: int = Field(description="1=Productos, 2=Servicios, 3=Productos y Servicios")
    doc_tipo: int = Field(alias="docTipo", description="80=CUIT, 96=DNI, 99=Consumidor Final")
    doc_nro: int = Field(alias="docNro")
    cbte_desde: int | None = Field(default=None, alias="cbteDesde")
    cbte_hasta: int | None = Field(default=None, alias="cbteHasta")
    cbte_fch: str = Field(alias="cbteFch", description="Fecha AAAAMMDD")
    imp_total: float = Field(alias="impTotal")
    imp_tot_conc: float = Field(default=0, alias="impTotConc")
    imp_neto: float = Field(alias="impNeto")
    imp_op_ex: float = Field(default=0, alias="impOpEx")
    imp_iva: float = Field(default=0, alias="impIVA")
    imp_trib: float = Field(default=0, alias="impTrib")
    mon_id: str = Field(default="PES", alias="monId")
    mon_cotiz: float = Field(default=1, alias="monCotiz")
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


class ComprobanteResponse(BaseModel):
    cuit_emisor: str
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
    wsid: str = Field(description="Service id WSAA (ej. wsfe, wsfex)")
    cuit: str = Field(description="CUIT Auth / representado")
    params: dict[str, Any] = Field(default_factory=dict)
    inject_auth: bool = True
    auth_style: str = Field(
        default="wsfe",
        description="wsfe | token_sign | auth_request | none",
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
