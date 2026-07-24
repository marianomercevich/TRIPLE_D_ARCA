"""Cliente WSFEX (factura de exportacion)."""

from __future__ import annotations

from typing import Any

from zeep import Client

from afip_padron_ms.arca.serialize import to_plain_dict
from afip_padron_ms.arca.soap import make_soap_client
from afip_padron_ms.arca.urls import WSID_WSFEX, get_endpoints
from afip_padron_ms.arca.wsaa import WsaaClient


class WsfexClient:
    def __init__(self, wsaa: WsaaClient, production: bool = False, timeout: int = 60) -> None:
        self.wsaa = wsaa
        self.production = production
        self._endpoints = get_endpoints(production)
        self._timeout = timeout
        self._client: Client | None = None

    def _soap(self) -> Client:
        if self._client is None:
            self._client = make_soap_client(self._endpoints.wsfex_wsdl, self._timeout)
        return self._client

    def _auth(self, cuit: int) -> dict[str, Any]:
        ticket = self.wsaa.get_ticket(WSID_WSFEX)
        return {"Token": ticket.token, "Sign": ticket.sign, "Cuit": cuit}

    def autorizar(self, cuit: int, cmp: dict[str, Any]) -> dict[str, Any]:
        result = self._soap().service.FEXAuthorize(Auth=self._auth(cuit), Cmp=cmp)
        data = to_plain_dict(result)
        if not isinstance(data, dict):
            raise RuntimeError("Respuesta WSFEX FEXAuthorize invalida")
        return data

    def consultar(
        self,
        cuit: int,
        cbte_tipo: int,
        pto_vta: int,
        cbte_nro: int,
    ) -> dict[str, Any]:
        result = self._soap().service.FEXGetCMP(
            Auth=self._auth(cuit),
            Cmp={"Cbte_tipo": cbte_tipo, "Punto_vta": pto_vta, "Cbte_nro": cbte_nro},
        )
        data = to_plain_dict(result)
        if not isinstance(data, dict):
            raise RuntimeError("Respuesta WSFEX FEXGetCMP invalida")
        return data

    def ultimo(
        self,
        cuit: int,
        cbte_tipo: int,
        pto_vta: int,
    ) -> dict[str, Any]:
        result = self._soap().service.FEXGetLast_CMP(
            Auth=self._auth(cuit),
            Cbte_Tipo=cbte_tipo,
            Pto_venta=pto_vta,
        )
        data = to_plain_dict(result)
        if not isinstance(data, dict):
            raise RuntimeError("Respuesta WSFEX FEXGetLast_CMP invalida")
        return data
