# afip-padron-ms

Gateway **ARCA consumible** (Python / FastAPI) para **SET API**.
Sin front: el sitio/ERP llama esta API.

## Documentación

| Documento | Contenido |
|-----------|-----------|
| [API.md](API.md) | Endpoints, bodies, códigos HTTP, correlation ID |
| [HABILITACION_SERVICIOS_ARCA.md](HABILITACION_SERVICIOS_ARCA.md) | Certificados, WSASS, habilitación por servicio |
| [DELEGACION_ARCA.md](DELEGACION_ARCA.md) | Delegación cliente → SET API |
| [STAGING.md](STAGING.md) | Deploy VPS homologación + Caddy |
| [PRODUCTION.md](PRODUCTION.md) | Deploy VPS producción + secretos + auditoría |
| `/docs` · `/redoc` · `/openapi.json` | OpenAPI interactivo en runtime |

## Auth

`X-API-Key: <API_KEY>` o `Authorization: Bearer <API_KEY>` en todas las rutas `/api/*`.  
Públicos: `/health`, `/ready`, `/docs`, `/redoc`, `/openapi.json`.

### ACL por CUIT / servicio

- `ALLOWED_CUITS` / `ALLOWED_SERVICES`: restringen la `API_KEY` admin (CSV; vacío/`*` = todos).
- `API_CLIENTS_JSON`: clientes adicionales con `cuits` y `services` propios.
- Servicios típicos: `wsfe`, `wscdc`, `wsfex`, `padron_a13`, `constancia`, `qr`, `wsct`, `wscpe`, `wsremcarne`.

### Emisión segura y operación

- Header opcional `Idempotency-Key` en `POST /api/comprobantes` (reintento seguro).
- Lock por CUIT/tipo/punto de venta para evitar carrera de numeración.
- NC/ND exigen `cbtesAsoc`; totales IVA validados; rechazo ARCA → HTTP 422.
- Auditoría JSONL (`AUDIT_DIR`) de emisiones OK / rechazo / error.
- `X-Correlation-ID` en cada respuesta (y `correlation_id` en errores JSON).
- TA WSAA con lock multi-worker y cifrado opcional (`SECRETS_FERNET_KEY`).

## Mapeo docs SET API → endpoints

| Docs SET API | Endpoint MS |
|---------------|-------------|
| Facturación A/B/C + NC/ND + MiPyME FCE | `POST /api/comprobantes` (tipos 1–13 y 201–213) |
| Consultar / último / puntos de venta | `GET /api/comprobantes/...`, `GET /api/puntos-venta` |
| Helper QR | `POST /api/comprobantes/qr` |
| Factura de exportación | `POST/GET /api/comprobantes/exportacion...` |
| Padrón + constancia | `GET /api/contribuyente/{cuit}` |
| Constatación | `POST /api/constataciones` |
| Turismo | `POST /api/turismo/ejecutar` |
| Carta de porte | `POST /api/carta-porte/ejecutar` |
| Remito cárnico | `POST /api/remitos-carnicos/ejecutar` |
| Otro web service (genérico) | `GET /api/arca/servicios`, `POST /api/arca/ejecutar` |

## Setup local

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
copy .env.example .env
```

Colocar `certs/cert.crt` + `certs/key.key` y completar `.env` (ver variables abajo).

```bash
uvicorn afip_padron_ms.main:app --reload --port 3000
```

Docker local (homologación):

```bash
docker compose up -d --build
```

## Variables de entorno relevantes

| Variable | Uso |
|----------|-----|
| `API_KEY` | Clave admin |
| `ALLOWED_CUITS` / `ALLOWED_SERVICES` | ACL admin |
| `API_CLIENTS_JSON` | Clientes con ACL propia |
| `AFIP_CUIT` / `AFIP_CERT_PATH` / `AFIP_KEY_PATH` | Certificado ARCA |
| `AFIP_PRODUCTION` | `false` homologación · `true` producción |
| `APP_ENVIRONMENT` | `development` · `staging` · `production` |
| `AFIP_TA_CACHE_DIR` | Cache de Tickets de Acceso |
| `IDEMPOTENCY_DIR` | Persistencia `Idempotency-Key` |
| `AUDIT_DIR` | JSONL de emisiones |
| `SECRETS_FERNET_KEY` | Cifrado TA en disco (obligatorio en prod) |
| `LOG_LEVEL` / `LOG_JSON` | Logging (JSON con correlation id) |

Plantillas: `.env.example`, `.env.staging.example`, `.env.prod.example`.

## Scripts manuales

Requieren `API_KEY` (y opcionalmente `BASE_URL`):

```bash
set API_KEY=tu-clave
python scripts/live_test.py
python scripts/quick_test.py 30645160394
python scripts/test_cuits.py 20286947930 30716024187
```

## Staging / producción en VPS

- Staging (homologación): [STAGING.md](STAGING.md)
- Producción: [PRODUCTION.md](PRODUCTION.md)

```bash
docker compose --env-file .env.staging -f docker-compose.staging.yml up -d --build
docker compose --env-file .env.prod -f docker-compose.prod.yml up -d --build
```

## Tests

```bash
pytest
pytest --cov=afip_padron_ms --cov-report=term-missing
ruff check .
ruff format --check .
```

## Operativo ARCA

Antes de usar un WS en producción, autorizarlo en el certificado del gateway
(como `wsfe` / `wscdc`) y completar delegaciones. Sin autorización:
*Computador no autorizado*. Detalle en
[HABILITACION_SERVICIOS_ARCA.md](HABILITACION_SERVICIOS_ARCA.md).
