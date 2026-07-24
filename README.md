# afip-padron-ms

Gateway **ARCA consumible** (Python / FastAPI) para [Triple D](https://triple-d-pay.vercel.app/docs).
Sin front: el sitio/ERP llama esta API.

## Auth

`X-API-Key: <API_KEY>` o `Authorization: Bearer <API_KEY>` en todas las rutas `/api/*`.  
Publicos: `/health`, `/docs`, `/openapi.json`.

## Mapeo docs Triple D → endpoints

### Web services

| Docs Triple D | Endpoint MS |
|---------------|-------------|
| Facturacion A/B/C + NC/ND + MiPyME FCE | `POST /api/comprobantes` (tipos 1–13 y 201–213) |
| Consultar / ultimo / puntos de venta | `GET /api/comprobantes/...`, `GET /api/puntos-venta` |
| Helper QR | `POST /api/comprobantes/qr` |
| Factura de exportacion | `POST/GET /api/comprobantes/exportacion...` |
| Padron + constancia | `GET /api/contribuyente/{cuit}` |
| Constatacion | `POST /api/constataciones` |
| Turismo | `POST /api/turismo/ejecutar` |
| Carta de porte | `POST /api/carta-porte/ejecutar` |
| Remito carnico | `POST /api/remitos-carnicos/ejecutar` |
| Otro web service (generico) | `GET /api/arca/servicios`, `POST /api/arca/ejecutar` |

### Automatizaciones

**Diferidas** (posible implementacion custom mas adelante): Mis Comprobantes, crear/autorizar certs, delegar WS, etc.

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
copy .env.example .env
```

Colocar `certs/cert.crt` + `certs/key.key` y completar `.env`.

```bash
uvicorn afip_padron_ms.main:app --reload --port 3000
```

## Gateway generico

```bash
curl -X POST http://localhost:3000/api/arca/ejecutar ^
  -H "X-API-Key: ..." -H "Content-Type: application/json" ^
  -d "{\"service\":\"wsfe\",\"method\":\"FEDummy\",\"wsid\":\"wsfe\",\"cuit\":\"20286947930\",\"params\":{}}"
```

Servicios allowlist: `padron_a13`, `constancia`, `wsfe`, `wscdc`, `wsfex`, `wsct`, `wscpe`, `wsremcarne`.

## Verticales (turismo / CPE / remito)

Body comun:

```json
{ "cuit": "20111111112", "method": "nombreMetodoSoap", "params": {} }
```

El MS obtiene TA WSAA e inyecta auth segun el servicio.

## Operativo ARCA

Antes de usar un WS en produccion, autorizarlo en el cert `padron-ms` (como `wsfe` / `wscdc`).  
Sin autorizacion: *Computador no autorizado*.

## Tests

```bash
pytest
ruff check .
```
