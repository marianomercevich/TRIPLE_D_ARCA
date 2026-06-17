from typing import Any

IVA_CONDITIONS: dict[int, str] = {
    30: "IVA Responsable Inscripto",
    20: "Responsable Monotributo",
    32: "IVA Sujeto Exento",
    34: "IVA No Alcanzado",
}


def extract_impuestos(constancia: dict[str, Any]) -> list[dict[str, Any]]:
    impuestos: list[dict[str, Any]] = []
    regimen = constancia.get("datosRegimenGeneral") or {}
    mono = constancia.get("datosMonotributo") or {}

    for item in regimen.get("impuesto", []) or []:
        impuestos.append(item)
    for item in mono.get("impuesto", []) or []:
        impuestos.append(item)

    return impuestos


def infer_condicion_iva(impuestos: list[dict[str, Any]]) -> str:
    ids = {item.get("idImpuesto") for item in impuestos}
    for imp_id, label in IVA_CONDITIONS.items():
        if imp_id in ids:
            return label
    return "No determinada"


def extract_categoria_monotributo(constancia: dict[str, Any]) -> dict[str, Any] | None:
    mono = constancia.get("datosMonotributo") or {}
    categoria = mono.get("categoriaMonotributo")
    return categoria if isinstance(categoria, dict) else None


def build_fiscal_summary(constancia: dict[str, Any]) -> dict[str, Any]:
    impuestos = extract_impuestos(constancia)

    return {
        "condicion_iva": infer_condicion_iva(impuestos),
        "impuestos": impuestos,
        "categoria_monotributo": extract_categoria_monotributo(constancia),
        "data": constancia,
    }
