# Produccion del backend SET API

Entorno productivo con Docker Compose, Caddy (HTTPS) y web services ARCA de
**produccion** (`AFIP_PRODUCTION=true`, `APP_ENVIRONMENT=production`).

Antes de pasar a prod: validar en [STAGING.md](STAGING.md) con homologacion.

## Requisitos

- VPS Linux con Docker Engine y Docker Compose v2.
- DNS `A`/`AAAA` del dominio productivo.
- Certificado y clave ARCA de **produccion** (no homologacion).
- Servicios ARCA habilitados y delegaciones vigentes (ver
  [HABILITACION_SERVICIOS_ARCA.md](HABILITACION_SERVICIOS_ARCA.md)).

## Primera instalacion

```bash
git clone <URL_DEL_REPOSITORIO> afip-padron-ms
cd afip-padron-ms

cp .env.prod.example .env.prod
mkdir -p certs/prod
```

Generar clave Fernet para cifrado del TA en reposo:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Editar `.env.prod`:

```env
PROD_DOMAIN=api.tudominio.com
ACME_EMAIL=infra@tudominio.com
API_KEY=<secreto-largo-aleatorio-min-24>
SECRETS_FERNET_KEY=<clave-fernet>
ALLOWED_CUITS=<cuits-autorizados>
AFIP_CUIT=<cuit-del-certificado-prod>
AFIP_PRODUCTION=true
```

Copiar credenciales ARCA de produccion (fuera de Git):

```bash
cp /ruta/segura/cert.crt certs/prod/cert.crt
cp /ruta/segura/key.key certs/prod/key.key
chmod 640 certs/prod/cert.crt certs/prod/key.key
```

El contenedor corre como UID/GID `10001`. Ajustar ownership/ACL del host si
hace falta leer el montaje RO.

## Arranque

```bash
docker compose \
  --env-file .env.prod \
  -f docker-compose.prod.yml \
  up -d --build
```

Verificar:

```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml ps
curl https://api.tudominio.com/health
curl https://api.tudominio.com/ready
```

El proceso **falla al arrancar** si:

- `API_KEY` es placeholder o tiene menos de 24 caracteres
- `AFIP_PRODUCTION` no es `true`
- falta `SECRETS_FERNET_KEY`

## Actualizar

```bash
git pull --ff-only
docker compose \
  --env-file .env.prod \
  -f docker-compose.prod.yml \
  up -d --build --remove-orphans
docker image prune -f
```

## Observabilidad

- Header `X-Correlation-ID` en respuestas (y en errores JSON como `correlation_id`).
- Logs JSON del proceso (`LOG_JSON=true`) incluyen `correlation_id`.
- Auditoria durable de emisiones: volumen `prod_audit` →
  `/app/.cache/audit/emisiones.jsonl` (principal, CUIT, CAE/rechazo, cid).

```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml logs -f api
docker compose --env-file .env.prod -f docker-compose.prod.yml exec api \
  sh -c 'tail -n 20 /app/.cache/audit/emisiones.jsonl'
```

## Secretos y TA

- Certificados montados RO desde `certs/prod/` (nunca en la imagen).
- TA WSAA cifrado en disco con `SECRETS_FERNET_KEY`.
- Lock de archivo por servicio al renovar TA (multi-worker / volumen compartido).
- Idempotencia y auditoria en volumenes persistentes.

Para secret manager externo: inyectar `API_KEY` y `SECRETS_FERNET_KEY` via
env del orquestador (Docker secrets, Vault, etc.) en lugar del `.env.prod`
en disco.

## Rollback

```bash
git checkout <TAG_O_COMMIT_ESTABLE>
docker compose \
  --env-file .env.prod \
  -f docker-compose.prod.yml \
  up -d --build
```

## Persistencia

Volumenes: TA, idempotencia, auditoria, datos TLS de Caddy.

```bash
docker volume ls | grep afip-padron-ms-prod
```

Nunca `docker compose down -v` en produccion salvo destruccion deliberada.
Respaldar `prod_audit` antes de cualquier mantenimiento destructivo.
