from afip_padron_ms.schemas import AlicuotaIva, ComprobanteAsociado, ComprobanteCreateRequest
from afip_padron_ms.wsfe_payload import build_fecae_req


def test_build_fecae_req_factura():
    body = ComprobanteCreateRequest(
        cuit_emisor="20111111112",
        cbteTipo=11,
        ptoVta=1,
        concepto=1,
        docTipo=99,
        docNro=0,
        cbteDesde=1,
        cbteHasta=1,
        cbteFch="20260722",
        impTotal=121.0,
        impNeto=100.0,
        impIVA=21.0,
        iva=[AlicuotaIva(id=5, baseImp=100.0, importe=21.0)],
    )
    req = build_fecae_req(body)
    assert req["FeCabReq"]["CbteTipo"] == 11
    det = req["FeDetReq"]["FECAEDetRequest"][0]
    assert det["ImpTotal"] == 121.0
    assert det["Iva"]["AlicIva"][0]["Id"] == 5


def test_build_fecae_req_nc_con_asociado():
    body = ComprobanteCreateRequest(
        cuit_emisor="20111111112",
        cbteTipo=13,
        ptoVta=1,
        concepto=1,
        docTipo=99,
        docNro=0,
        cbteDesde=2,
        cbteHasta=2,
        cbteFch="20260722",
        impTotal=121.0,
        impNeto=100.0,
        impIVA=21.0,
        cbtesAsoc=[ComprobanteAsociado(tipo=11, ptoVta=1, nro=1)],
    )
    req = build_fecae_req(body)
    det = req["FeDetReq"]["FECAEDetRequest"][0]
    assert det["CbtesAsoc"]["CbteAsoc"][0]["Nro"] == 1
