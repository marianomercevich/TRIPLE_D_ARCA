"""Fachada ARCA ampliada."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from afip_padron_ms.arca.constancia import ConstanciaClient
from afip_padron_ms.arca.generic import GenericSoapClient
from afip_padron_ms.arca.padron_a13 import PadronA13Client
from afip_padron_ms.arca.verticales import WscpeClient, WsctClient, WsremcarneClient
from afip_padron_ms.arca.wsaa import WsaaClient
from afip_padron_ms.arca.wscdc import WscdcClient
from afip_padron_ms.arca.wsfe import WsfeClient
from afip_padron_ms.arca.wsfex import WsfexClient


class ArcaClient:
    def __init__(
        self,
        cuit: int,
        cert_path: Path,
        key_path: Path,
        production: bool = False,
        cache_dir: Path | None = None,
        secrets_fernet_key: str | None = None,
    ) -> None:
        self.cuit = cuit
        self.production = production
        self.wsaa = WsaaClient(
            cert_path=cert_path,
            key_path=key_path,
            production=production,
            cache_dir=cache_dir,
            secrets_fernet_key=secrets_fernet_key,
        )
        self.padron = PadronA13Client(wsaa=self.wsaa, cuit_representada=cuit, production=production)
        self.constancia = ConstanciaClient(
            wsaa=self.wsaa, cuit_representada=cuit, production=production
        )
        self.wsfe = WsfeClient(wsaa=self.wsaa, production=production)
        self.wscdc = WscdcClient(wsaa=self.wsaa, production=production)
        self.wsfex = WsfexClient(wsaa=self.wsaa, production=production)
        self.wsct = WsctClient(wsaa=self.wsaa, production=production)
        self.wscpe = WscpeClient(wsaa=self.wsaa, production=production)
        self.wsremcarne = WsremcarneClient(wsaa=self.wsaa, production=production)
        self.generic = GenericSoapClient(wsaa=self.wsaa, production=production)

    def get_padron(self, cuit: int) -> dict[str, Any] | None:
        return self.padron.get_persona(cuit)

    def get_constancia(self, cuit: int) -> dict[str, Any] | None:
        return self.constancia.get_persona_v2(cuit)

    def solicitar_cae(self, cuit_emisor: int, fe_cae_req: dict[str, Any]) -> dict[str, Any]:
        return self.wsfe.solicitar_cae(cuit_emisor, fe_cae_req)

    def consultar_comprobante(
        self, cuit_emisor: int, cbte_tipo: int, pto_vta: int, cbte_nro: int
    ) -> dict[str, Any] | None:
        return self.wsfe.consultar_comprobante(cuit_emisor, cbte_tipo, pto_vta, cbte_nro)

    def ultimo_comprobante(self, cuit_emisor: int, cbte_tipo: int, pto_vta: int) -> dict[str, Any]:
        return self.wsfe.ultimo_autorizado(cuit_emisor, cbte_tipo, pto_vta)

    def puntos_venta(self, cuit_emisor: int) -> list[dict[str, Any]]:
        return self.wsfe.puntos_venta(cuit_emisor)

    def constatar_comprobante(self, cuit_consulta: int, cmp_req: dict[str, Any]) -> dict[str, Any]:
        return self.wscdc.constatar(cuit_consulta, cmp_req)

    def ejecutar_soap(self, **kwargs: Any) -> dict[str, Any]:
        return self.generic.execute(**kwargs)
