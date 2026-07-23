# afip-padron-ms

Gateway **ARCA consumible** (Python / FastAPI). Sin front ni back de sitio: solo la API
que un ERP, agente u otro backend llama para operar web services de ARCA.

Incluye:

- **Padron A13 + Constancia** — datos y condicion IVA de un CUIT
- **WSFE** — Facturas A/B/C y notas de credito/debito + puntos de venta
- **WSCDC** — Constatacion de comprobantes (CAE/CAEA)

Modelo multi-cliente: **delegacion ARCA**. Un certificado del proveedor; el cliente
(ej. Juan) delega el WS en Administrador de Relaciones.

## Stack

- FastAPI + Uvicorn
- `cryptography` (CMS WSAA) + `zeep` (SOAP)
- Pytest + Ruff
- Docker

## Requisitos

- Python 3.11+
- Certificado ARCA del proveedor autorizado para los WS que expongas
- `API_KEY` para autenticar consumidores

## Setup

```bash
cd afip-padron-ms
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -e ".[dev]"
copy .env.example .env
```

Completar `.env` (`API_KEY`, `AFIP_CUIT`, cert/key) y colocar:

```
certs/cert.crt
certs/key.key
```

## Uso

```bash
uvicorn afip_padron_ms.main:app --reload --port 3000
```

### Auth

Todas las rutas `/api/*` requieren:

```
X-API-Key: <API_KEY>
```

o `Authorization: Bearer <API_KEY>`.

`/health`, `/docs` y `/openapi.json` son publicos.

### Endpoints

| Metodo | Ruta | Descripcion |
|--------|------|-------------|
| GET | `/health` | Health check |
| GET | `/api/contribuyente/{cuit}` | Padron A13 + constancia fiscal |
| POST | `/api/comprobantes` | Solicitar CAE (Factura / NC / ND) |
| GET | `/api/comprobantes/{tipo}/{ptoVta}/{nro}?cuit_emisor=` | Consultar comprobante |
| GET | `/api/comprobantes/ultimo/{tipo}/{ptoVta}?cuit_emisor=` | Ultimo nro autorizado |
| GET | `/api/puntos-venta?cuit_emisor=` | Puntos de venta WSFE |
| POST | `/api/constataciones` | Constatar comprobante (WSCDC) |
| GET | `/docs` | Swagger |
| GET | `/openapi.json` | OpenAPI |

### Ejemplo padron

```bash
curl -H "X-API-Key: change-me" http://localhost:3000/api/contribuyente/30645160394
```

### Ejemplo factura C (cuit_emisor delegado)

```bash
curl -X POST http://localhost:3000/api/comprobantes ^
  -H "X-API-Key: change-me" -H "Content-Type: application/json" ^
  -d "{\"cuit_emisor\":\"20111111112\",\"cbteTipo\":11,\"ptoVta\":1,\"concepto\":1,\"docTipo\":99,\"docNro\":0,\"cbteFch\":\"20260722\",\"impTotal\":1210,\"impNeto\":1000,\"impIVA\":210,\"iva\":[{\"id\":5,\"baseImp\":1000,\"importe\":210}]}"
```

Si omitis `cbteDesde`/`cbteHasta`, el MS consulta el ultimo autorizado y usa el siguiente.

### Tipos de comprobante soportados

| Codigo | Tipo |
|--------|------|
| 1 / 6 / 11 | Factura A / B / C |
| 2 / 7 / 12 | Nota de Debito A / B / C |
| 3 / 8 / 13 | Nota de Credito A / B / C |

Para NC/ND enviar `cbtesAsoc` con el comprobante asociado.

## Flujo para un cliente (Juan)

1. Juan delega `wsfe` (y lo que haga falta) a tu CUIT en ARCA
2. Vos vinculas ese CUIT a tu certificado
3. El sitio llama `POST /api/comprobantes` con `cuit_emisor` de Juan

## Docker

```bash
docker compose up --build
```

## Calidad

```bash
ruff check .
ruff format .
pytest
```

## Notas

- Homologacion: `AFIP_PRODUCTION=false`. Produccion: `true`.
- Tickets WSAA en `AFIP_TA_CACHE_DIR` (default `./.cache/ta`).
- No se usan automatizaciones con clave fiscal ni AfipSDK.
