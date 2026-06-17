"""Pruebas manuales contra el servidor en ejecucion."""

import httpx

BASE = "http://127.0.0.1:3000"
CASES = [
    ("Health", "/health", 200),
    ("CUIT valido", "/api/contribuyente/20111111112", 200),
    ("CUIT con guiones (valido)", "/api/contribuyente/20-11111111-2", 200),
    ("CUIT con guiones (invalido, 12 digitos)", "/api/contribuyente/20-11111111-12", 400),
    ("CUIT corto", "/api/contribuyente/123", 400),
    ("CUIT con letras", "/api/contribuyente/2011111111a", 400),
    ("CUIT inexistente", "/api/contribuyente/20999999994", 500),
    ("OpenAPI", "/openapi.json", 200),
]


def main() -> None:
    print("=== PRUEBAS EN VIVO ===\n")
    for name, path, expected in CASES:
        response = httpx.get(f"{BASE}{path}")
        ok = "OK" if response.status_code == expected else f"FAIL (esperaba {expected})"
        print(f"[{ok}] {name} -> HTTP {response.status_code}")

    print("\n=== DATOS DE EJEMPLO (CUIT 20111111112) ===\n")
    response = httpx.get(f"{BASE}/api/contribuyente/20111111112")
    data = response.json()
    persona = data["data"]["persona"]
    print(f"CUIT:         {data['cuit']}")
    print(f"Tipo:         {persona.get('tipoPersona')}")
    print(f"Nombre:       {persona.get('nombre', '')} {persona.get('apellido', '')}".strip())
    print(f"Razon social: {persona.get('razonSocial') or '(persona fisica)'}")
    print(f"DNI:          {persona.get('numeroDocumento')}")
    print(f"Estado:       {persona.get('estadoClave')}")
    print(f"Actividad:    {persona.get('descripcionActividadPrincipal')}")
    domicilios = persona.get("domicilio", [])
    if domicilios:
        print(
            f"Domicilio:    {domicilios[0].get('direccion')} ({domicilios[0].get('tipoDomicilio')})"
        )


if __name__ == "__main__":
    main()
