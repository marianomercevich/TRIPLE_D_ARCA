"""Muestra condicion impositiva desde constancia de inscripcion."""

import json
import sys
from pathlib import Path

from afip_padron_ms.afip_client import create_afip_client

IVA_CONDITIONS = {
    30: "IVA Responsable Inscripto",
    20: "Responsable Monotributo",
    32: "IVA Sujeto Exento",
    34: "IVA No Alcanzado",
}


def extract_impuestos(data: dict) -> list[dict]:
    impuestos: list[dict] = []
    regimen = data.get("datosRegimenGeneral") or {}
    mono = data.get("datosMonotributo") or {}

    for item in regimen.get("impuesto", []) or []:
        impuestos.append(item)
    for item in mono.get("impuesto", []) or []:
        impuestos.append(item)

    return impuestos


def infer_condicion_iva(impuestos: list[dict]) -> str:
    ids = {i.get("idImpuesto") for i in impuestos}
    for imp_id, label in IVA_CONDITIONS.items():
        if imp_id in ids:
            return label
    return "No determinada (revisar impuestos manualmente)"


def show(cuit: int) -> None:
    afip = create_afip_client()
    data = afip.RegisterInscriptionProof.getTaxpayerDetails(cuit)

    if not data:
        print(f"Sin datos para CUIT {cuit}")
        return

    Path("scripts/last_constancia.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    generales = data.get("datosGenerales", {})
    impuestos = extract_impuestos(data)
    condicion = infer_condicion_iva(impuestos)

    nombre = generales.get("razonSocial") or (
        f"{generales.get('nombre', '')} {generales.get('apellido', '')}".strip()
    )

    print(f"=== CUIT {cuit} ===")
    print(f"Nombre/Razon social: {nombre}")
    print(f"Tipo persona: {generales.get('tipoPersona')}")
    print(f"Estado clave: {generales.get('estadoClave')}")
    print()
    print(f"CONDICION IVA (inferida): {condicion}")
    print()
    print("Impuestos registrados:")
    for imp in impuestos:
        print(
            f"  - [{imp.get('idImpuesto')}] {imp.get('descripcionImpuesto')} "
            f"({imp.get('estadoImpuesto', '')})"
        )

    mono = data.get("datosMonotributo") or {}
    if mono.get("categoriaMonotributo"):
        print()
        print("Categoria monotributo:", mono["categoriaMonotributo"])


if __name__ == "__main__":
    cuit = int(sys.argv[1]) if len(sys.argv) > 1 else 30716024187
    show(cuit)
