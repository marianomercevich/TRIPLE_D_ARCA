from afip_padron_ms.fiscal import build_fiscal_summary, infer_condicion_iva


def test_infer_condicion_iva_responsable_inscripto():
    impuestos = [{"idImpuesto": 30, "descripcionImpuesto": "IVA"}]
    assert infer_condicion_iva(impuestos) == "IVA Responsable Inscripto"


def test_infer_condicion_iva_monotributo():
    impuestos = [{"idImpuesto": 20, "descripcionImpuesto": "MONOTRIBUTO"}]
    assert infer_condicion_iva(impuestos) == "Responsable Monotributo"


def test_build_fiscal_summary_includes_categoria_monotributo():
    constancia = {
        "datosRegimenGeneral": {"impuesto": [{"idImpuesto": 20}]},
        "datosMonotributo": {
            "impuesto": [{"idImpuesto": 20}],
            "categoriaMonotributo": {"descripcionCategoria": "A SERVICIOS"},
        },
    }

    summary = build_fiscal_summary(constancia)

    assert summary["condicion_iva"] == "Responsable Monotributo"
    assert summary["categoria_monotributo"]["descripcionCategoria"] == "A SERVICIOS"
