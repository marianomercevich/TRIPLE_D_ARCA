# Staging del backend

Entorno para un VPS con Docker Compose, Caddy y HTTPS automático. Siempre usa
los web services de **homologación** de ARCA (`AFIP_PRODUCTION=false`).

## Requisitos

- VPS Linux con Docker Engine y Docker Compose v2.
- Puertos TCP `80` y `443` abiertos (y UDP `443` para HTTP/3).
- Registro DNS `A`/`AAAA` del subdominio de staging apuntando al VPS.
- Certificado y clave ARCA de homologación.

## Primera instalación

```bash
git clone <URL_DEL_REPOSITORIO> afip-padron-ms
cd afip-padron-ms

cp .env.staging.example .env.staging
mkdir -p certs/staging
```

Editar `.env.staging`:

```env
STAGING_DOMAIN=api-stage.tudominio.com
ACME_EMAIL=infra@tudominio.com
API_KEY=<secreto-largo-y-aleatorio>
ALLOWED_CUITS=<cuit-de-homologacion>
AFIP_CUIT=<cuit-del-certificado>
```

Copiar las credenciales ARCA:

```bash
cp /ruta/segura/cert.crt certs/staging/cert.crt
cp /ruta/segura/key.key certs/staging/key.key
chmod 640 certs/staging/cert.crt certs/staging/key.key
```

El usuario del contenedor es UID/GID `10001`. Si el host no permite leer la
clave montada, asignar el grupo o ACL correspondiente sin hacerla pública.

## Levantar staging

```bash
docker compose \
  --env-file .env.staging \
  -f docker-compose.staging.yml \
  up -d --build
```

Verificar:

```bash
docker compose --env-file .env.staging -f docker-compose.staging.yml ps
curl https://api-stage.tudominio.com/health
curl https://api-stage.tudominio.com/ready
```

`/health` confirma que el proceso responde. `/ready` valida API key, CUIT,
certificado y clave privada. No contacta ARCA.

## Actualizar

```bash
git pull --ff-only
docker compose \
  --env-file .env.staging \
  -f docker-compose.staging.yml \
  up -d --build --remove-orphans
docker image prune -f
```

## Observabilidad

- Header `X-Correlation-ID` (acepta el del cliente o genera uno).
- Logs JSON con `LOG_JSON=true`.
- Auditoría de emisiones en el volumen `staging_audit`.

```bash
docker compose --env-file .env.staging -f docker-compose.staging.yml logs -f api
docker compose --env-file .env.staging -f docker-compose.staging.yml logs -f caddy
```

## Rollback

```bash
git checkout <TAG_O_COMMIT_ESTABLE>
docker compose \
  --env-file .env.staging \
  -f docker-compose.staging.yml \
  up -d --build
```

## Persistencia y backups

Los Tickets de Acceso, las respuestas idempotentes, la auditoría de emisiones
y los certificados TLS de Caddy viven en volúmenes Docker. Antes de eliminar
volúmenes, respaldarlos:

```bash
docker volume ls | grep afip-padron-ms-staging
```

Auditoría (JSONL):

```bash
docker compose --env-file .env.staging -f docker-compose.staging.yml exec api \
  sh -c 'tail -n 20 /app/.cache/audit/emisiones.jsonl'
```

Nunca ejecutar `docker compose down -v` salvo que se quiera borrar
deliberadamente toda la persistencia de staging.

Producción: ver [PRODUCTION.md](PRODUCTION.md).
