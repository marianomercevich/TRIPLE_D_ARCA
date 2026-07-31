"""Consulta uno o mas CUITs via el gateway.

Uso:
  set API_KEY=tu-clave
  python scripts/test_cuits.py [CUIT ...]
"""

from __future__ import annotations

import os
import sys

import httpx

BASE = os.getenv("BASE_URL", "http://127.0.0.1:3000").rstrip("/")
API_KEY = os.getenv("API_KEY", "").strip()
CUITS = sys.argv[1:] or ["20286947930", "30716024187"]


def main() -> None:
    if not API_KEY:
        print("Falta API_KEY en el entorno.", file=sys.stderr)
        sys.exit(2)

    headers = {"X-API-Key": API_KEY}
    with httpx.Client(timeout=60.0) as client:
        for cuit in CUITS:
            print(f"=== CUIT {cuit} ===")
            response = client.get(f"{BASE}/api/contribuyente/{cuit}", headers=headers)
            cid = response.headers.get("X-Correlation-ID", "-")
            print("HTTP", response.status_code, "cid=", cid)
            if response.status_code == 200:
                data = response.json()
                persona = data["data"].get("persona", data["data"])
                nombre = (
                    persona.get("razonSocial")
                    or f"{persona.get('nombre', '')} {persona.get('apellido', '')}".strip()
                )
                print("Nombre:", nombre)
                print("Tipo:", persona.get("tipoPersona"))
                print("Estado:", persona.get("estadoClave"))
            else:
                print(response.text[:400])
            print()


if __name__ == "__main__":
    main()
