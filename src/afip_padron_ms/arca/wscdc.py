"""Cliente SOAP WSCDC (constatacion de comprobantes)."""

from __future__ import annotations

from typing import Any

from zeep import Client

from afip_padron_ms.arca.serialize import to_plain_dict
from afip_padron_ms.arca.soap import make_soap_client
from afip_padron_ms.arca.urls import WSID_WSCDC, get_endpoints
from afip_padron_ms.arca.wsaa import WsaaClient


class WscdcClient:
    def __init__(
        self,
        wsaa: WsaaClient,
        production: bool = False,
        transport_timeout: int = 60,
    ) -> None:
        self.wsaa = wsaa
        self.production = production
        self._endpoints = get_endpoints(production)
        self._timeout = transport_timeout
        self._client: Client | None = None

    def _soap(self) -> Client:
        if self._client is None:
            self._client = make_soap_client(self._endpoints.wscdc_wsdl, self._timeout)
        return self._client

    def _auth(self, cuit: int) -> dict[str, Any]:
        ticket = self.wsaa.get_ticket(WSID_WSCDC)
        return {
            "Token": ticket.token,
            "Sign": ticket.sign,
            "Cuit": cuit,
        }

    def constatar(
        self,
        cuit_consulta: int,
        cmp_req: dict[str, Any],
    ) -> dict[str, Any]:
        """Constata un comprobante. cuit_consulta = CUIT del certificado/delegado."""
        result = self._soap().service.ComprobanteConstatar(
            Auth=self._auth(cuit_consulta),
            CmpReq=cmp_req,
        )
        data = to_plain_dict(result)
        if not isinstance(data, dict):
            raise RuntimeError("Respuesta WSCDC ComprobanteConstatar invalida")
        return data
