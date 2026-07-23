"""Cliente SOAP WSFE (facturacion electronica + NC/ND)."""

from __future__ import annotations

import logging
from typing import Any

from zeep import Client

from afip_padron_ms.arca.serialize import to_plain_dict
from afip_padron_ms.arca.soap import make_soap_client
from afip_padron_ms.arca.urls import WSID_WSFE, get_endpoints
from afip_padron_ms.arca.wsaa import WsaaClient

logger = logging.getLogger(__name__)


class WsfeClient:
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
            self._client = make_soap_client(self._endpoints.wsfe_wsdl, self._timeout)
        return self._client

    def _auth(self, cuit_emisor: int) -> dict[str, Any]:
        ticket = self.wsaa.get_ticket(WSID_WSFE)
        return {
            "Token": ticket.token,
            "Sign": ticket.sign,
            "Cuit": cuit_emisor,
        }

    def solicitar_cae(self, cuit_emisor: int, fe_cae_req: dict[str, Any]) -> dict[str, Any]:
        result = self._soap().service.FECAESolicitar(
            Auth=self._auth(cuit_emisor),
            FeCAEReq=fe_cae_req,
        )
        data = to_plain_dict(result)
        if not isinstance(data, dict):
            raise RuntimeError("Respuesta WSFE FECAESolicitar invalida")
        return data

    def consultar_comprobante(
        self,
        cuit_emisor: int,
        cbte_tipo: int,
        pto_vta: int,
        cbte_nro: int,
    ) -> dict[str, Any] | None:
        result = self._soap().service.FECompConsultar(
            Auth=self._auth(cuit_emisor),
            FeCompConsReq={
                "CbteTipo": cbte_tipo,
                "CbteNro": cbte_nro,
                "PtoVta": pto_vta,
            },
        )
        data = to_plain_dict(result)
        if not isinstance(data, dict):
            return None
        return data.get("ResultGet") or data

    def ultimo_autorizado(
        self,
        cuit_emisor: int,
        cbte_tipo: int,
        pto_vta: int,
    ) -> dict[str, Any]:
        result = self._soap().service.FECompUltimoAutorizado(
            Auth=self._auth(cuit_emisor),
            PtoVta=pto_vta,
            CbteTipo=cbte_tipo,
        )
        data = to_plain_dict(result)
        if not isinstance(data, dict):
            raise RuntimeError("Respuesta WSFE FECompUltimoAutorizado invalida")
        return data

    def puntos_venta(self, cuit_emisor: int) -> list[dict[str, Any]]:
        result = self._soap().service.FEParamGetPtosVenta(Auth=self._auth(cuit_emisor))
        data = to_plain_dict(result)
        if not isinstance(data, dict):
            return []
        result_get = data.get("ResultGet") or {}
        ptos = result_get.get("PtoVenta") or []
        if isinstance(ptos, dict):
            return [ptos]
        if isinstance(ptos, list):
            return [p for p in ptos if isinstance(p, dict)]
        return []
