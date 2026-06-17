# afip-padron-ms

Microservicio en **Python / FastAPI** para consultar datos de contribuyentes en ARCA usando **AfipSDK**.

Cada consulta combina:

- **Padron A13** (`ws_sr_padron_a13`): datos del contribuyente, domicilio y actividad
- **Constancia de inscripcion** (`ws_sr_constancia_inscripcion`): impuestos y condicion frente al IVA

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
- Certificado y clave privada de ARCA autorizados para **ws_sr_padron_a13** y **ws_sr_constancia_inscripcion** (produccion)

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
| GET | `/api/contribuyente/{cuit}` | Padron A13 + constancia fiscal por CUIT |
| GET | `/docs` | Swagger UI (util para agentes) |
| GET | `/openapi.json` | Esquema OpenAPI |

### Ejemplo

```bash
curl http://localhost:3000/api/contribuyente/20111111112
```

Respuesta exitosa:

```json
{
  "cuit": "30645160394",
  "data": {
    "metadata": { "fechaHora": "...", "servidor": "..." },
    "persona": {
      "razonSocial": "INSTITUTO DE LA SAGRADA FAMILIA DE NAZARETH I. C.",
      "tipoPersona": "JURIDICA",
      "domicilio": [{ "direccion": "CONESA 1070", "tipoDomicilio": "FISCAL" }]
    }
  },
  "fiscal": {
    "condicion_iva": "IVA Sujeto Exento",
    "impuestos": [
      { "idImpuesto": 32, "descripcionImpuesto": "IVA EXENTO", "estadoImpuesto": "AC" }
    ],
    "categoria_monotributo": null,
    "data": { "...": "constancia de inscripcion completa de ARCA" }
  }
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

- **Cliente externo / agente**: usar `GET /api/contribuyente/{cuit}` y mapear `data` + `fiscal.condicion_iva`.
- **OpenAPI**: `/openapi.json` o `/docs` para descubrir el contrato de la API.

## Notas

- Las credenciales (token, cert, key) quedan solo en el servidor; el cliente solo envia el CUIT.
- Este MS usa el paquete Python `afip.py` de AfipSDK.
