"""Wrappers SOAP dedicados: turismo, carta de porte, remito carnico."""

from __future__ import annotations

from typing import Any

from zeep import Client

from afip_padron_ms.arca.serialize import to_plain_dict
from afip_padron_ms.arca.soap import make_soap_client
from afip_padron_ms.arca.urls import (
    WSID_WSCPE,
    WSID_WSCT,
    WSID_WSREMCARNE,
    get_endpoints,
)
from afip_padron_ms.arca.wsaa import WsaaClient


class WsctClient:
    """Comprobantes de turismo (wsct)."""

    def __init__(self, wsaa: WsaaClient, production: bool = False, timeout: int = 60) -> None:
        self.wsaa = wsaa
        self._endpoints = get_endpoints(production)
        self._timeout = timeout
        self._client: Client | None = None

    def _soap(self) -> Client:
        if self._client is None:
            self._client = make_soap_client(self._endpoints.wsct_wsdl, self._timeout)
        return self._client

    def _auth(self, cuit: int) -> dict[str, Any]:
        ticket = self.wsaa.get_ticket(WSID_WSCT)
        return {"token": ticket.token, "sign": ticket.sign, "cuitRepresentada": cuit}

    def autorizar(self, cuit: int, request_body: dict[str, Any]) -> dict[str, Any]:
        payload = {"authRequest": self._auth(cuit), **request_body}
        result = self._soap().service.autorizarComprobante(**payload)
        data = to_plain_dict(result)
        return data if isinstance(data, dict) else {"result": data}

    def consultar(
        self,
        cuit: int,
        tipo: int,
        pto_vta: int,
        nro: int,
    ) -> dict[str, Any]:
        result = self._soap().service.consultarComprobanteTipoPVentaNro(
            authRequest=self._auth(cuit),
            tipoComprobante=tipo,
            puntoVenta=pto_vta,
            numeroComprobante=nro,
        )
        data = to_plain_dict(result)
        return data if isinstance(data, dict) else {"result": data}

    def call(self, cuit: int, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        params = dict(params or {})
        params.setdefault("authRequest", self._auth(cuit))
        op = getattr(self._soap().service, method)
        data = to_plain_dict(op(**params))
        return data if isinstance(data, dict) else {"result": data}


class WscpeClient:
    """Carta de porte electronica (wscpe)."""

    def __init__(self, wsaa: WsaaClient, production: bool = False, timeout: int = 60) -> None:
        self.wsaa = wsaa
        self._endpoints = get_endpoints(production)
        self._timeout = timeout
        self._client: Client | None = None

    def _soap(self) -> Client:
        if self._client is None:
            self._client = make_soap_client(self._endpoints.wscpe_wsdl, self._timeout)
        return self._client

    def _auth(self, cuit: int) -> dict[str, Any]:
        ticket = self.wsaa.get_ticket(WSID_WSCPE)
        return {"token": ticket.token, "sign": ticket.sign, "cuit": cuit}

    def call(self, cuit: int, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        params = dict(params or {})
        # WSCPE suele usar auth / Auth segun operacion
        if "auth" not in params and "Auth" not in params:
            params["auth"] = self._auth(cuit)
        op = getattr(self._soap().service, method)
        data = to_plain_dict(op(**params))
        return data if isinstance(data, dict) else {"result": data}


class WsremcarneClient:
    """Remito electronico carnico."""

    def __init__(self, wsaa: WsaaClient, production: bool = False, timeout: int = 60) -> None:
        self.wsaa = wsaa
        self._endpoints = get_endpoints(production)
        self._timeout = timeout
        self._client: Client | None = None

    def _soap(self) -> Client:
        if self._client is None:
            self._client = make_soap_client(self._endpoints.wsremcarne_wsdl, self._timeout)
        return self._client

    def _auth(self, cuit: int) -> dict[str, Any]:
        ticket = self.wsaa.get_ticket(WSID_WSREMCARNE)
        return {"token": ticket.token, "sign": ticket.sign, "cuit": cuit}

    def call(self, cuit: int, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        params = dict(params or {})
        if "authRequest" not in params and "auth" not in params:
            params["authRequest"] = self._auth(cuit)
        op = getattr(self._soap().service, method)
        data = to_plain_dict(op(**params))
        return data if isinstance(data, dict) else {"result": data}
