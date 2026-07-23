"""Transporte zeep compatible con servidores ARCA (OpenSSL SECLEVEL)."""

from __future__ import annotations

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.ssl_ import create_urllib3_context
from zeep import Client
from zeep.transports import Transport


class _AfipSSLAdapter(HTTPAdapter):
    """Algunos hosts AFIP/ARCA usan DH debil; OpenSSL 3 lo rechaza por default."""

    def init_poolmanager(self, *args, **kwargs):  # noqa: ANN002, ANN003
        ctx = create_urllib3_context()
        ctx.set_ciphers("DEFAULT:@SECLEVEL=1")
        kwargs["ssl_context"] = ctx
        return super().init_poolmanager(*args, **kwargs)


def make_transport(timeout: int = 60) -> Transport:
    session = requests.Session()
    adapter = _AfipSSLAdapter()
    session.mount("https://", adapter)
    session.mount("http://", HTTPAdapter())
    return Transport(session=session, timeout=timeout, operation_timeout=timeout)


def make_soap_client(wsdl: str, timeout: int = 60) -> Client:
    return Client(wsdl, transport=make_transport(timeout))
