"""Pruebas manuales contra el servidor en ejecucion.

Uso:
  set API_KEY=tu-clave
  set BASE_URL=http://127.0.0.1:3000
  python scripts/live_test.py
"""

from __future__ import annotations

import os
import sys

import httpx

BASE = os.getenv("BASE_URL", "http://127.0.0.1:3000").rstrip("/")
API_KEY = os.getenv("API_KEY", "").strip()
CUIT = os.getenv("TEST_CUIT", "20111111112")

CASES = [
    ("Health", "GET", "/health", None, 200, False),
    ("Ready", "GET", "/ready", None, None, False),
    ("OpenAPI", "GET", "/openapi.json", None, 200, False),
    ("CUIT valido", "GET", f"/api/contribuyente/{CUIT}", None, 200, True),
    ("CUIT con guiones", "GET", "/api/contribuyente/20-11111111-2", None, 200, True),
    ("CUIT invalido", "GET", "/api/contribuyente/20-11111111-12", None, 400, True),
    ("CUIT corto", "GET", "/api/contribuyente/123", None, 400, True),
    ("Sin API key", "GET", f"/api/contribuyente/{CUIT}", None, 401, False),
]


def main() -> None:
    if not API_KEY:
        print("Falta API_KEY en el entorno.", file=sys.stderr)
        sys.exit(2)

    print(f"=== PRUEBAS EN VIVO ({BASE}) ===\n")
    auth = {"X-API-Key": API_KEY}

    with httpx.Client(timeout=60.0) as client:
        for name, method, path, body, expected, needs_auth in CASES:
            headers = auth if needs_auth else {}
            response = client.request(method, f"{BASE}{path}", headers=headers, json=body)
            cid = response.headers.get("X-Correlation-ID", "-")
            if expected is None:
                ok = "OK" if response.status_code < 500 else f"FAIL ({response.status_code})"
            else:
                ok = (
                    "OK"
                    if response.status_code == expected
                    else f"FAIL (esperaba {expected})"
                )
            print(f"[{ok}] {name} -> HTTP {response.status_code} cid={cid}")

        print(f"\n=== DATOS DE EJEMPLO (CUIT {CUIT}) ===\n")
        response = client.get(f"{BASE}/api/contribuyente/{CUIT}", headers=auth)
        if response.status_code != 200:
            print(response.text[:500])
            sys.exit(1)
        data = response.json()
        persona = data.get("data", {}).get("persona", {})
        print(f"CUIT:         {data.get('cuit')}")
        print(f"Tipo:         {persona.get('tipoPersona')}")
        print(
            f"Nombre:       {persona.get('nombre', '')} {persona.get('apellido', '')}".strip()
        )
        print(f"Razon social: {persona.get('razonSocial') or '(persona fisica)'}")
        print(f"Estado:       {persona.get('estadoClave')}")


if __name__ == "__main__":
    main()
