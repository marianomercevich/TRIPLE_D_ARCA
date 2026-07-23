"""Endpoints ARCA (homologacion / produccion)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ArcaEndpoints:
    wsaa_wsdl: str
    padron_a13_wsdl: str
    constancia_wsdl: str
    wsfe_wsdl: str
    wscdc_wsdl: str


HOMOLOGATION = ArcaEndpoints(
    wsaa_wsdl="https://wsaahomo.afip.gov.ar/ws/services/LoginCms?WSDL",
    padron_a13_wsdl=(
        "https://awshomo.afip.gov.ar/sr-padron/webservices/personaServiceA13?WSDL"
    ),
    constancia_wsdl=(
        "https://awshomo.afip.gov.ar/sr-padron/webservices/personaServiceA5?WSDL"
    ),
    wsfe_wsdl="https://wswhomo.afip.gov.ar/wsfev1/service.asmx?WSDL",
    wscdc_wsdl="https://wswhomo.afip.gov.ar/WSCDC/service.asmx?WSDL",
)

PRODUCTION = ArcaEndpoints(
    wsaa_wsdl="https://wsaa.afip.gov.ar/ws/services/LoginCms?WSDL",
    padron_a13_wsdl="https://aws.afip.gov.ar/sr-padron/webservices/personaServiceA13?WSDL",
    constancia_wsdl="https://aws.afip.gov.ar/sr-padron/webservices/personaServiceA5?WSDL",
    wsfe_wsdl="https://servicios1.afip.gov.ar/wsfev1/service.asmx?WSDL",
    wscdc_wsdl="https://servicios1.afip.gov.ar/WSCDC/service.asmx?WSDL",
)

WSID_PADRON_A13 = "ws_sr_padron_a13"
WSID_CONSTANCIA = "ws_sr_constancia_inscripcion"
WSID_WSFE = "wsfe"
WSID_WSCDC = "wscdc"

# Tipos de comprobante WSFE mas usados (facturas + NC/ND)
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
}


def get_endpoints(production: bool) -> ArcaEndpoints:
    return PRODUCTION if production else HOMOLOGATION
