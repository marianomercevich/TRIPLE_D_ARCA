import sys

import httpx

BASE = "http://127.0.0.1:3000"
CUITS = sys.argv[1:] or ["20286947930", "30716024187"]

for cuit in CUITS:
    print(f"=== CUIT {cuit} ===")
    response = httpx.get(f"{BASE}/api/contribuyente/{cuit}", timeout=60)
    print("HTTP", response.status_code)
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
