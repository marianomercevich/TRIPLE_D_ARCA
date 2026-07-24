"""Ejecutor SOAP generico (Otro web service)."""

from __future__ import annotations

from typing import Any

from afip_padron_ms.arca.serialize import to_plain_dict
from afip_padron_ms.arca.soap import make_soap_client
from afip_padron_ms.arca.urls import wsdl_for
from afip_padron_ms.arca.wsaa import WsaaClient


class GenericSoapClient:
    def __init__(self, wsaa: WsaaClient, production: bool = False, timeout: int = 90) -> None:
        self.wsaa = wsaa
        self.production = production
        self.timeout = timeout
        self._clients: dict[str, Any] = {}

    def _client(self, service_key: str):
        if service_key not in self._clients:
            wsdl = wsdl_for(service_key, self.production)
            self._clients[service_key] = make_soap_client(wsdl, self.timeout)
        return self._clients[service_key]

    def execute(
        self,
        *,
        service: str,
        method: str,
        wsid: str,
        cuit: int,
        params: dict[str, Any] | None = None,
        inject_auth: bool = True,
        auth_style: str = "wsfe",
    ) -> dict[str, Any]:
        """Invoca un metodo SOAP.

        auth_style:
          - wsfe: Auth={Token,Sign,Cuit}
          - token_sign: token=, sign=, cuitRepresentada= (padron-like)
          - none: no inyecta auth (params ya lo traen)
        """
        params = dict(params or {})
        ticket = self.wsaa.get_ticket(wsid)

        if inject_auth:
            if auth_style == "wsfe":
                params.setdefault(
                    "Auth",
                    {"Token": ticket.token, "Sign": ticket.sign, "Cuit": cuit},
                )
            elif auth_style == "token_sign":
                params.setdefault("token", ticket.token)
                params.setdefault("sign", ticket.sign)
                params.setdefault("cuitRepresentada", cuit)
            elif auth_style == "auth_request":
                params.setdefault(
                    "authRequest",
                    {"token": ticket.token, "sign": ticket.sign, "cuitRepresentada": cuit},
                )

        client = self._client(service)
        operation = getattr(client.service, method, None)
        if operation is None:
            raise AttributeError(f"Metodo SOAP '{method}' no existe en servicio '{service}'")

        result = operation(**params)
        data = to_plain_dict(result)
        if isinstance(data, dict):
            return data
        return {"result": data}
