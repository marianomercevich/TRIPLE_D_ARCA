"""Consulta rapida de un CUIT via el gateway local.

Uso:
  set API_KEY=tu-clave
  python scripts/quick_test.py [CUIT]
"""

from __future__ import annotations

import os
import sys

import httpx

BASE = os.getenv("BASE_URL", "http://127.0.0.1:3000").rstrip("/")
API_KEY = os.getenv("API_KEY", "").strip()
CUIT = (sys.argv[1] if len(sys.argv) > 1 else os.getenv("TEST_CUIT", "30645160394")).strip()


def main() -> None:
    if not API_KEY:
        print("Falta API_KEY en el entorno.", file=sys.stderr)
        sys.exit(2)

    response = httpx.get(
        f"{BASE}/api/contribuyente/{CUIT}",
        headers={"X-API-Key": API_KEY},
        timeout=60.0,
    )
    print("HTTP", response.status_code, "cid=", response.headers.get("X-Correlation-ID", "-"))
    body = response.json()
    if response.status_code != 200:
        print(body)
        sys.exit(1)

    persona = body.get("data", {}).get("persona", {})
    fiscal = body.get("fiscal", {})
    print("cuit:", body.get("cuit"))
    print("razon social:", persona.get("razonSocial"))
    print("condicion_iva:", fiscal.get("condicion_iva"))
    impuestos = fiscal.get("impuestos") or []
    print("impuestos:", [i.get("descripcionImpuesto") for i in impuestos])


if __name__ == "__main__":
    main()
