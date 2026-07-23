"""Cliente SOAP Padron A13 (ws_sr_padron_a13)."""

from __future__ import annotations

import logging
from typing import Any

from zeep import Client
from zeep.exceptions import Fault

from afip_padron_ms.arca.serialize import to_plain_dict
from afip_padron_ms.arca.soap import make_soap_client
from afip_padron_ms.arca.urls import WSID_PADRON_A13, get_endpoints
from afip_padron_ms.arca.wsaa import TicketAcceso, WsaaClient

logger = logging.getLogger(__name__)


class PadronA13Client:
    def __init__(
        self,
        wsaa: WsaaClient,
        cuit_representada: int,
        production: bool = False,
        transport_timeout: int = 60,
    ) -> None:
        self.wsaa = wsaa
        self.cuit_representada = cuit_representada
        self.production = production
        self._endpoints = get_endpoints(production)
        self._timeout = transport_timeout
        self._client: Client | None = None

    def _soap(self) -> Client:
        if self._client is None:
            self._client = make_soap_client(self._endpoints.padron_a13_wsdl, self._timeout)
        return self._client

    def _ticket(self) -> TicketAcceso:
        return self.wsaa.get_ticket(WSID_PADRON_A13)

    def get_persona(self, id_persona: int) -> dict[str, Any] | None:
        ticket = self._ticket()
        try:
            result = self._soap().service.getPersona(
                token=ticket.token,
                sign=ticket.sign,
                cuitRepresentada=self.cuit_representada,
                idPersona=id_persona,
            )
        except Fault as exc:
            message = str(exc).lower()
            if "no existe" in message or "no se encontro" in message or "not found" in message:
                logger.info("Padron A13: CUIT %s no encontrado (%s)", id_persona, exc)
                return None
            raise

        data = to_plain_dict(result)
        if not data:
            return None
        if isinstance(data, dict) and "personaReturn" in data:
            inner = data["personaReturn"]
            return inner if isinstance(inner, dict) else None
        return data
