# afip-padron-ms

Microservicio en **Python / FastAPI** para consultar datos de contribuyentes en ARCA usando **AfipSDK** y el web service **Padron A13**.

Pensado para:

- Inyectar datos de un CUIT en **Odoo** (u otro ERP)
- Exponer una API REST que un **agente** pueda consumir (OpenAPI en `/docs`)

## Stack

- FastAPI + Uvicorn
- Pytest + Ruff
- Docker
- Husky (pre-commit)
- GitHub Actions

## Requisitos

- Python 3.11+
- Cuenta en [afipsdk.com](https://afipsdk.com) con `access_token`
- Certificado y clave privada de ARCA autorizados para **ws_sr_padron_a13** (produccion)

En modo desarrollo podes usar el CUIT de prueba `20409378472` sin certificado.

## Setup local

```bash
cd afip-padron-ms

python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

pip install -e ".[dev]"
cp .env.example .env
# Windows: copy .env.example .env
```

Completar `.env` y, si corresponde, colocar cert/key en `certs/`:

```
certs/
  cert.crt
  key.key
```

### Husky (hooks de git)

```bash
pnpm install
```

El hook `pre-commit` ejecuta Ruff y Pytest antes de cada commit.

## Uso

```bash
# desarrollo con recarga
uvicorn afip_padron_ms.main:app --reload --port 3000

# o
python -m afip_padron_ms.main
```

### Endpoints

| Metodo | Ruta | Descripcion |
|--------|------|-------------|
| GET | `/health` | Health check |
| GET | `/api/contribuyente/{cuit}` | Consulta padron por CUIT |
| GET | `/docs` | Swagger UI (util para agentes) |
| GET | `/openapi.json` | Esquema OpenAPI |

### Ejemplo

```bash
curl http://localhost:3000/api/contribuyente/20111111112
```

Respuesta exitosa:

```json
{
  "cuit": "20111111112",
  "data": { "...": "datos del contribuyente segun ARCA" }
}
```

## Docker

```bash
docker compose up --build
```

## Calidad de codigo

```bash
ruff check .
ruff format .
pytest
```

## Homologacion vs produccion

Por defecto usa homologacion (`AFIP_PRODUCTION=false`). Cuando estes listo:

```
AFIP_PRODUCTION=true
```

## Integracion

- **Odoo**: llamar `GET /api/contribuyente/{cuit}` desde un modulo o job y mapear `data` a los campos del partner.
- **Agente**: usar `/openapi.json` o `/docs` para descubrir el contrato de la API.

## Notas

- Las credenciales (token, cert, key) quedan solo en el servidor; el cliente solo envia el CUIT.
- Este MS usa el paquete Python `afip.py` de AfipSDK.
