"""Catalogo de WSDL conocidos (homo / prod) y wsids."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ServiceDef:
    key: str
    wsid: str
    wsdl_homo: str
    wsdl_prod: str
    description: str


SERVICES: dict[str, ServiceDef] = {
    "wsaa": ServiceDef(
        key="wsaa",
        wsid="wsaa",
        wsdl_homo="https://wsaahomo.afip.gov.ar/ws/services/LoginCms?WSDL",
        wsdl_prod="https://wsaa.afip.gov.ar/ws/services/LoginCms?WSDL",
        description="Autenticacion WSAA",
    ),
    "padron_a13": ServiceDef(
        key="padron_a13",
        wsid="ws_sr_padron_a13",
        wsdl_homo=(
            "https://awshomo.afip.gov.ar/sr-padron/webservices/personaServiceA13?WSDL"
        ),
        wsdl_prod="https://aws.afip.gov.ar/sr-padron/webservices/personaServiceA13?WSDL",
        description="Padron A13",
    ),
    "constancia": ServiceDef(
        key="constancia",
        wsid="ws_sr_constancia_inscripcion",
        wsdl_homo=(
            "https://awshomo.afip.gov.ar/sr-padron/webservices/personaServiceA5?WSDL"
        ),
        wsdl_prod="https://aws.afip.gov.ar/sr-padron/webservices/personaServiceA5?WSDL",
        description="Constancia de inscripcion",
    ),
    "wsfe": ServiceDef(
        key="wsfe",
        wsid="wsfe",
        wsdl_homo="https://wswhomo.afip.gov.ar/wsfev1/service.asmx?WSDL",
        wsdl_prod="https://servicios1.afip.gov.ar/wsfev1/service.asmx?WSDL",
        description="Facturacion electronica",
    ),
    "wscdc": ServiceDef(
        key="wscdc",
        wsid="wscdc",
        wsdl_homo="https://wswhomo.afip.gov.ar/WSCDC/service.asmx?WSDL",
        wsdl_prod="https://servicios1.afip.gov.ar/WSCDC/service.asmx?WSDL",
        description="Constatacion de comprobantes",
    ),
    "wsfex": ServiceDef(
        key="wsfex",
        wsid="wsfex",
        wsdl_homo="https://wswhomo.afip.gov.ar/wsfexv1/service.asmx?WSDL",
        wsdl_prod="https://servicios1.afip.gov.ar/wsfexv1/service.asmx?WSDL",
        description="Factura de exportacion",
    ),
    "wsct": ServiceDef(
        key="wsct",
        wsid="wsct",
        wsdl_homo="https://fwshomo.afip.gov.ar/wsct/CTService?wsdl",
        wsdl_prod="https://serviciosjava.afip.gob.ar/wsct/CTService?wsdl",
        description="Comprobantes de turismo",
    ),
    "wscpe": ServiceDef(
        key="wscpe",
        wsid="wscpe",
        wsdl_homo="https://cpea-ws-qaext.afip.gob.ar/wscpe/services/soap?wsdl",
        wsdl_prod="https://cpea-ws.afip.gob.ar/wscpe/services/soap?wsdl",
        description="Carta de porte electronica",
    ),
    "wsremcarne": ServiceDef(
        key="wsremcarne",
        wsid="wsremcarne",
        wsdl_homo="https://fwshomo.afip.gov.ar/wsremcarne/RemCarneService?wsdl",
        wsdl_prod="https://serviciosjava.afip.gob.ar/wsremcarne/RemCarneService?wsdl",
        description="Remito electronico carnico",
    ),
}


@dataclass(frozen=True)
class ArcaEndpoints:
    wsaa_wsdl: str
    padron_a13_wsdl: str
    constancia_wsdl: str
    wsfe_wsdl: str
    wscdc_wsdl: str
    wsfex_wsdl: str
    wsct_wsdl: str
    wscpe_wsdl: str
    wsremcarne_wsdl: str


def get_endpoints(production: bool) -> ArcaEndpoints:
    def pick(key: str) -> str:
        svc = SERVICES[key]
        return svc.wsdl_prod if production else svc.wsdl_homo

    return ArcaEndpoints(
        wsaa_wsdl=pick("wsaa"),
        padron_a13_wsdl=pick("padron_a13"),
        constancia_wsdl=pick("constancia"),
        wsfe_wsdl=pick("wsfe"),
        wscdc_wsdl=pick("wscdc"),
        wsfex_wsdl=pick("wsfex"),
        wsct_wsdl=pick("wsct"),
        wscpe_wsdl=pick("wscpe"),
        wsremcarne_wsdl=pick("wsremcarne"),
    )


WSID_PADRON_A13 = SERVICES["padron_a13"].wsid
WSID_CONSTANCIA = SERVICES["constancia"].wsid
WSID_WSFE = SERVICES["wsfe"].wsid
WSID_WSCDC = SERVICES["wscdc"].wsid
WSID_WSFEX = SERVICES["wsfex"].wsid
WSID_WSCT = SERVICES["wsct"].wsid
WSID_WSCPE = SERVICES["wscpe"].wsid
WSID_WSREMCARNE = SERVICES["wsremcarne"].wsid

# Facturas + NC/ND + FCE MiPyME (codigos WSFE tipicos)
CBTE_TIPOS: dict[int, str] = {
    1: "Factura A",
    2: "Nota de Debito A",
    3: "Nota de Credito A",
    6: "Factura B",
    7: "Nota de Debito B",
    8: "Nota de Credito B",
    11: "Factura C",
    12: "Nota de Debito C",
    13: "Nota de Credito C",
    201: "Factura de Credito Electronica MiPyME A",
    202: "Nota de Debito Electronica MiPyME A",
    203: "Nota de Credito Electronica MiPyME A",
    206: "Factura de Credito Electronica MiPyME B",
    207: "Nota de Debito Electronica MiPyME B",
    208: "Nota de Credito Electronica MiPyME B",
    211: "Factura de Credito Electronica MiPyME C",
    212: "Nota de Debito Electronica MiPyME C",
    213: "Nota de Credito Electronica MiPyME C",
}


def resolve_wsdl(service_key: str, production: bool) -> ServiceDef:
    key = service_key.strip().lower()
    if key not in SERVICES:
        known = ", ".join(sorted(SERVICES))
        raise KeyError(f"Servicio desconocido '{service_key}'. Permitidos: {known}")
    return SERVICES[key]


def wsdl_for(service_key: str, production: bool) -> str:
    svc = resolve_wsdl(service_key, production)
    return svc.wsdl_prod if production else svc.wsdl_homo
