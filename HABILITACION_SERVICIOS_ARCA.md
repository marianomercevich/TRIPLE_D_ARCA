# Manual de habilitación de Web Services ARCA

Guía operativa para habilitar todos los servicios SOAP consumidos por
`afip-padron-ms`, tanto en homologación como en producción.

Para el procedimiento exclusivo de delegación cliente → SET API, consultar
[DELEGACION_ARCA.md](DELEGACION_ARCA.md). Referencia de API: [API.md](API.md).
Deploy: [STAGING.md](STAGING.md) · [PRODUCTION.md](PRODUCTION.md).

Última revisión: 30 de julio de 2026.

> La interfaz de Clave Fiscal puede cambiar de nombre o ubicación. Los conceptos
> que no cambian son: **representado**, **servicio**, **representante** y
> **computador/certificado**.

## 1. Conceptos indispensables

- **Certificado digital X.509**: identifica al backend frente a WSAA.
- **Clave privada**: se genera localmente, nunca se sube ni se entrega a ARCA.
- **CSR**: solicitud que se sube a ARCA para emitir el certificado.
- **Alias / Computador Fiscal / DN**: nombre administrativo del certificado.
- **CUIT representado**: contribuyente por el que se opera.
- **WSN**: Web Service de Negocio, por ejemplo `wsfe`.
- **WSAA**: autentica el certificado y entrega un Ticket de Acceso (TA).
- **TA**: contiene `Token` y `Sign`; normalmente dura unas 12 horas y es
  específico para un solo WSN.

La habilitación técnica siempre relaciona:

```text
certificado/computador + CUIT representado + servicio
```

Autorizar `wsfe` para un CUIT no autoriza automáticamente ningún otro CUIT ni
servicio.

## 2. Servicios que necesita este backend

### Servicios ARCA

- `wsfe` — Facturación Electrónica.
- `wsfex` — Factura Electrónica de Exportación.
- `wscdc` — Constatación de Comprobantes (WSCDCV1).
- `ws_sr_padron_a13` — Consulta a Padrón Alcance 13.
- `ws_sr_constancia_inscripcion` — Constancia de Inscripción.
- `wsct` — Comprobantes de Turismo clase T.
- `wscpe` — Carta de Porte Electrónica.
- `wsremcarne` — Remito Electrónico Cárnico.

### Función que no requiere habilitación ARCA

`qr` no es un WSN. `POST /api/comprobantes/qr` genera localmente una URL QR y
solo necesita permiso en la ACL interna del backend.

## 3. Antes de habilitar cualquier servicio

### 3.1 Elegir ambiente

Los ambientes no se mezclan:

- **Homologación**: certificado emitido por WSASS y URLs `*homo*` / testing.
- **Producción**: certificado emitido por Administración de Certificados
  Digitales y URLs productivas.

Un certificado de producción no funciona en homologación y viceversa.

En este proyecto:

```env
# Homologación / staging
AFIP_PRODUCTION=false

# Producción
AFIP_PRODUCTION=true
```

### 3.2 Generar clave privada y CSR

Desde la raíz del proyecto:

```bash
python scripts/generate_csr.py
```

Conservar:

- `key.key`: clave privada; no subir a Git ni enviar a terceros.
- archivo CSR: se presenta en ARCA.

Una vez descargado el certificado:

```text
certs/cert.crt
certs/key.key
```

Verificar que certificado y clave coincidan:

```bash
openssl x509 -noout -modulus -in certs/cert.crt | openssl sha256
openssl rsa -noout -modulus -in certs/key.key | openssl sha256
```

Los hashes deben ser iguales.

### 3.3 Definir el modelo de operación

#### Operación propia

El CUIT titular usa su propio computador/certificado. Se vincula directamente:

```text
CUIT titular → servicio → computador fiscal propio
```

#### SET API opera por un cliente

Hay dos relaciones:

```text
CUIT cliente → delega servicio → CUIT SET API
CUIT SET API → asigna servicio del cliente → computador fiscal SET API
```

La delegación del cliente a SET API por sí sola no alcanza. SET API debe
aceptarla y subdelegarla a su computador fiscal.

---

## 4. Homologación: preparar WSASS

WSASS es exclusivo del ambiente de testing/homologación.

### 4.1 Adherir WSASS

1. Ingresar a [ARCA](https://www.arca.gob.ar/) con Clave Fiscal.
2. Usar la clave de una **persona física**, no la de una sociedad.
3. La cuenta debe tener nivel de seguridad 2 o superior.
4. Abrir **Administrador de Relaciones de Clave Fiscal**.
5. Seleccionar **Adherir servicio**.
6. Buscar dentro de servicios interactivos:
   **WSASS - Autogestión Certificados Homologación**.
7. Confirmar la adhesión.
8. Cerrar sesión y volver a ingresar.
9. Confirmar que WSASS aparece en “Mis Servicios”.

WSASS no es delegable.

### 4.2 Crear el certificado de homologación

1. Abrir **WSASS - Autogestión Certificados Homologación**.
2. Elegir **Nuevo Certificado**.
3. Crear un alias descriptivo, por ejemplo `set-api-stage-01`.
4. Subir el CSR generado localmente.
5. Confirmar la solicitud.
6. Descargar el certificado emitido.
7. Guardarlo junto con la clave privada usada para generar ese CSR.
8. Verificar en WSASS que el alias figure en **Certificados**.

### 4.3 Autorizar un servicio en WSASS

Este procedimiento debe repetirse por cada servicio y CUIT:

1. Abrir WSASS.
2. Entrar en **Crear Autorización a Servicio**.
3. En **Nombre simbólico del DN a autorizar**, elegir el alias del certificado.
4. Verificar el **CUIT del DN** mostrado por WSASS.
5. En **CUIT representado**, ingresar el CUIT que operará el backend.
6. En **Servicio al que desea acceder**, seleccionar el WSN correspondiente.
7. Presionar **Crear Autorización de Acceso**.
8. Abrir **Autorizaciones**.
9. Confirmar que figuren alias, CUIT representado y servicio correctos.

No reutilizar una autorización con otro CUIT: crear una nueva.

---

## 5. Producción: certificado y relaciones

### 5.1 Crear el certificado productivo

1. Ingresar a ARCA con Clave Fiscal nivel 3 o superior.
2. Seleccionar correctamente la persona/empresa representada.
3. Abrir **Administración de Certificados Digitales**.
4. Si no aparece, adherirla desde Administrador de Relaciones y volver a
   iniciar sesión.
5. Seleccionar **Agregar alias**.
6. Usar un nombre como `set-api-prod-01`.
7. Subir el CSR de producción.
8. Confirmar.
9. Entrar en **Ver** y descargar el certificado.
10. Guardarlo junto a la clave privada correspondiente.

### 5.2 Desarrollo propio: asociar servicio al computador

Realizarlo como Administrador de Relaciones del CUIT titular:

1. Abrir **Administrador de Relaciones de Clave Fiscal**.
2. Elegir como representado al CUIT que utilizará el WSN.
3. Seleccionar **Nueva Relación**.
4. Presionar **Buscar** en Servicio.
5. Abrir **ARCA** → **WebServices** (mismo lugar para facturación, padrón,
   constancia y el resto de WSN de este backend).
6. Seleccionar el servicio requerido.
7. En Representante elegir el **Computador Fiscal** asociado al certificado.
8. Revisar representado, servicio y computador.
9. Presionar **Confirmar**.
10. Guardar la constancia F.3283/E.

### 5.3 Tercerización: cliente delega a SET API

El Administrador de Relaciones del **cliente** realiza:

1. Ingresar a Administrador de Relaciones.
2. Elegir como representado al CUIT del cliente.
3. Seleccionar **Nueva Relación**.
4. Buscar el servicio en **ARCA → WebServices** y seleccionarlo.
5. En Representante ingresar el CUIT de SET API/proveedor.
6. Confirmar la delegación.
7. Guardar la constancia F.3283/E.

Luego, el Administrador de Relaciones de **SET API** realiza:

1. Ingresar a Administrador de Relaciones.
2. Abrir las designaciones pendientes.
3. Aceptar la delegación del cliente.
4. Volver a **Nueva Relación**.
5. Elegir como representado al CUIT del cliente.
6. Elegir el servicio delegado.
7. Seleccionar el Computador Fiscal de SET API.
8. Confirmar y guardar la constancia.

Repetir todo el circuito por cada WSN que el cliente delegue.

---

## 6. Habilitación específica de cada servicio

## 6.1 Facturación Electrónica — `wsfe`

Ubicación en Administrador de Relaciones:

```text
ARCA → WebServices → Facturación Electrónica
```

Nombre a buscar:

```text
Facturación Electrónica
```

ID enviado a WSAA:

```text
wsfe
```

Pasos:

1. Crear/asociar el certificado según el ambiente.
2. Autorizar `Facturación Electrónica` para el CUIT emisor.
3. En producción tercerizada, completar delegación, aceptación y asignación al
   computador SET API.
4. En **Administración de Puntos de Venta y Domicilios**, crear un punto de
   venta para Web Services/RECE según corresponda.
5. Esperar que el punto de venta quede activo.
6. Configurar ese número como `ptoVta` en las solicitudes.
7. Verificar:

```bash
curl "https://<HOST>/api/puntos-venta?cuit_emisor=<CUIT>" \
  -H "X-API-Key: <KEY>"
```

8. Consultar el último comprobante antes de la primera emisión:

```bash
curl "https://<HOST>/api/comprobantes/ultimo/11/<PTO_VTA>?cuit_emisor=<CUIT>" \
  -H "X-API-Key: <KEY>"
```

Checklist:

- [ ] Certificado del ambiente correcto.
- [ ] Servicio `wsfe` asociado al computador y CUIT.
- [ ] Punto de venta Web Services activo.
- [ ] `ALLOWED_CUITS` incluye al emisor.
- [ ] `ALLOWED_SERVICES` incluye `wsfe`.

## 6.2 Factura Electrónica de Exportación — `wsfex`

Nombre a buscar:

```text
Factura Electrónica de exportación
```

ID WSAA:

```text
wsfex
```

Pasos:

1. Completar certificado y relación para el CUIT exportador.
2. Autorizar `Factura Electrónica de exportación`.
3. Verificar que el contribuyente cumpla las condiciones registrales y
   aduaneras aplicables. La autorización técnica no otorga esas condiciones.
4. Crear/validar el punto de venta habilitado para exportación.
5. Probar la consulta del último comprobante:

```bash
curl "https://<HOST>/api/comprobantes/exportacion/ultimo/19/<PTO_VTA>?cuit_emisor=<CUIT>" \
  -H "X-API-Key: <KEY>"
```

6. Antes de emitir, obtener códigos vigentes (monedas, idiomas, Incoterms,
   países, unidades y tipos de comprobante) mediante los métodos WSFEX.

Checklist:

- [ ] Servicio `wsfex` autorizado.
- [ ] CUIT habilitado para operar exportaciones.
- [ ] Punto de venta de exportación activo.
- [ ] ACL interna incluye `wsfex`.

## 6.3 Constatación de Comprobantes — `wscdc`

Nombre a buscar:

```text
Constatación de Comprobantes (WSCDCV1)
```

ID WSAA:

```text
wscdc
```

Pasos:

1. Autorizar WSCDCV1 para el CUIT que efectuará la consulta.
2. No confundir:
   - `cuit_consulta`: CUIT autenticado/delegado.
   - `cuitEmisor`: CUIT que emitió el comprobante a validar.
3. No requiere punto de venta propio para consultar.
4. Probar con un comprobante real conocido:

```bash
curl -X POST "https://<HOST>/api/constataciones" \
  -H "X-API-Key: <KEY>" \
  -H "Content-Type: application/json" \
  -d '{
    "cuit_consulta":"<CUIT_AUTORIZADO>",
    "cbteModo":"CAE",
    "cuitEmisor":"<CUIT_EMISOR>",
    "ptoVta":1,
    "cbteTipo":11,
    "cbteNro":1,
    "cbteFch":"20260730",
    "impTotal":1210,
    "codAutorizacion":"12345678901234"
  }'
```

Checklist:

- [ ] `wscdc` autorizado al CUIT de consulta.
- [ ] ACL interna incluye `wscdc`.
- [ ] Datos del comprobante coinciden exactamente con el original.

## 6.4 Padrón Alcance 13 — `ws_sr_padron_a13`

Ubicación en Administrador de Relaciones:

```text
ARCA → WebServices → Consulta a Padrón Alcance 13
```

(También puede figurar como “WS de Consulta Padrón A13”.) Está en el **mismo
aplicativo ARCA / WebServices** que Facturación Electrónica; no hay que buscarlo
en otro organismo.

Nombre a buscar:

```text
Consulta a Padrón Alcance 13 (ws_sr_padron_a13)
```

ID WSAA:

```text
ws_sr_padron_a13
```

Pasos:

1. Autorizar el servicio A13 al certificado.
2. Autorizar también Constancia de Inscripción, porque el endpoint combinado
   `/api/contribuyente/{cuit}` usa ambos servicios.
3. En la ACL interna usar el nombre del backend: `padron_a13`.
4. Probar:

```bash
curl "https://<HOST>/api/contribuyente/20111111112" \
  -H "X-API-Key: <KEY>"
```

No se requiere relación con el CUIT consultado: A13 devuelve datos públicos. El
CUIT representado para el TA sí debe estar autorizado al certificado.

Checklist:

- [ ] `ws_sr_padron_a13` autorizado en ARCA.
- [ ] `padron_a13` autorizado en la ACL interna.
- [ ] Constancia también habilitada para usar el endpoint combinado.

## 6.5 Constancia de Inscripción — `ws_sr_constancia_inscripcion`

Ubicación en Administrador de Relaciones:

```text
ARCA → WebServices → Consulta a Padrón Constancia de Inscripción
```

Mismo aplicativo que el resto de Web Services ARCA.

Nombre a buscar:

```text
Consulta a Padrón Constancia de Inscripción
(ws_sr_constancia_inscripcion)
```

ID WSAA:

```text
ws_sr_constancia_inscripcion
```

Pasos:

1. Autorizar el servicio al mismo certificado/CUIT usado para A13.
2. No seleccionar el antiguo `ws_sr_padron_a5`: está deprecado.
3. En la ACL interna usar `constancia`.
4. Probar el endpoint combinado de contribuyente.

Checklist:

- [ ] Se eligió `ws_sr_constancia_inscripcion`, no A5.
- [ ] `constancia` figura en `ALLOWED_SERVICES`.
- [ ] A13 también está autorizado.

## 6.6 Comprobantes de Turismo — `wsct`

Nombre a buscar:

```text
Web Service Turismo / Comprobantes de Turismo
```

ID WSAA:

```text
wsct
```

Pasos:

1. Autorizar `wsct` para el CUIT emisor.
2. Verificar que el contribuyente esté habilitado normativamente para emitir
   comprobantes clase T.
3. Crear un punto de venta habilitado para comprobantes T.
4. Consultar tipos y parámetros antes de autorizar.
5. Probar un método de consulta:

```bash
curl -X POST "https://<HOST>/api/turismo/ejecutar" \
  -H "X-API-Key: <KEY>" \
  -H "Content-Type: application/json" \
  -d '{
    "cuit":"<CUIT>",
    "method":"consultarTiposComprobantes",
    "params":{}
  }'
```

Checklist:

- [ ] `wsct` autorizado.
- [ ] Emisor habilitado para comprobantes T.
- [ ] Punto de venta correspondiente activo.
- [ ] ACL interna incluye `wsct`.

## 6.7 Carta de Porte Electrónica — `wscpe`

Nombre a buscar:

```text
Carta de Porte Electrónica (WSCPE)
```

ID WSAA:

```text
wscpe
```

Pasos:

1. Autorizar `wscpe` al certificado/CUIT.
2. Verificar que el CUIT cumpla los requisitos registrales del régimen de Carta
   de Porte y los roles necesarios para la operación.
3. Confirmar que establecimientos, plantas, domicilios, actividades y demás
   datos de negocio requeridos estén activos.
4. Probar primero el método `dummy` exacto publicado por el WSDL vigente.
5. Consultar los métodos y parámetros de referencia antes de autorizar una CPE.
6. Invocar operaciones mediante:

```bash
curl -X POST "https://<HOST>/api/carta-porte/ejecutar" \
  -H "X-API-Key: <KEY>" \
  -H "Content-Type: application/json" \
  -d '{
    "cuit":"<CUIT>",
    "method":"<METODO_WSDL>",
    "params":{}
  }'
```

La habilitación WSAA solo resuelve autenticación. ARCA puede rechazar por
condiciones de negocio aunque el TA sea válido.

Checklist:

- [ ] `wscpe` autorizado.
- [ ] Roles y registros del régimen CPE correctos.
- [ ] ACL interna incluye `wscpe`.
- [ ] Método y mayúsculas coinciden con el WSDL.

## 6.8 Remito Electrónico Cárnico — `wsremcarne`

Nombre a buscar:

```text
Remito Electrónico Cárnico
```

ID WSAA:

```text
wsremcarne
```

Pasos:

1. Autorizar `wsremcarne` al certificado/CUIT.
2. Verificar que el CUIT esté alcanzado y habilitado para el régimen.
3. Abrir **Administración de Puntos de Venta y Domicilios**.
4. Ingresar en **ABM Puntos de Venta/Emisión**.
5. Crear el punto de emisión para:

```text
Remito Electrónico Web Services
```

6. Asociar un domicilio comercial declarado en Sistema Registral.
7. Confirmar que los establecimientos, categorías y domicilios necesarios
   estén disponibles.
8. Probar primero una consulta de códigos o el método `dummy` del WSDL.
9. Invocar:

```bash
curl -X POST "https://<HOST>/api/remitos-carnicos/ejecutar" \
  -H "X-API-Key: <KEY>" \
  -H "Content-Type: application/json" \
  -d '{
    "cuit":"<CUIT>",
    "method":"<METODO_WSDL>",
    "params":{}
  }'
```

Checklist:

- [ ] `wsremcarne` autorizado.
- [ ] Punto de emisión “Remito Electrónico Web Services” activo.
- [ ] Domicilio comercial asociado.
- [ ] Requisitos registrales del régimen cumplidos.
- [ ] ACL interna incluye `wsremcarne`.

---

## 7. Configurar el backend después de ARCA

Ver también [STAGING.md](STAGING.md) y [PRODUCTION.md](PRODUCTION.md).

### Homologación

```env
APP_ENVIRONMENT=staging
AFIP_PRODUCTION=false
AFIP_CUIT=<CUIT_DEL_CERTIFICADO>
AFIP_CERT_PATH=/app/certs/cert.crt
AFIP_KEY_PATH=/app/certs/key.key
ALLOWED_CUITS=<CUIT_1>,<CUIT_2>
ALLOWED_SERVICES=wsfe,wscdc,wsfex,padron_a13,constancia,qr,wsct,wscpe,wsremcarne
LOG_JSON=true
# SECRETS_FERNET_KEY=   # opcional en staging; obligatorio en producción
```

### Producción

```env
APP_ENVIRONMENT=production
AFIP_PRODUCTION=true
API_KEY=<secreto-largo-min-24>
SECRETS_FERNET_KEY=<clave-fernet>
AFIP_CUIT=<CUIT_DEL_CERTIFICADO>
ALLOWED_CUITS=<CUIT_1>,<CUIT_2>
ALLOWED_SERVICES=wsfe,wscdc,wsfex,padron_a13,constancia,qr
LOG_JSON=true
```

El proceso **no arranca** en producción si la API key es débil, falta Fernet
o `AFIP_PRODUCTION` no es `true`.

### Clientes separados

```env
API_CLIENTS_JSON=[{"name":"cliente-a","api_key":"<KEY>","cuits":["<CUIT>"],"services":["wsfe","wscdc","qr"]}]
```

Importante: los nombres de la ACL no siempre coinciden con el `service` de
WSAA:

- ARCA `ws_sr_padron_a13` → ACL `padron_a13`.
- ARCA `ws_sr_constancia_inscripcion` → ACL `constancia`.

### Limpiar TA después de cambiar autorizaciones

El backend reutiliza tickets vigentes (con lock multi-worker y cifrado
opcional). Tras corregir una autorización, reiniciar el servicio y, si
persiste el ticket anterior, limpiar solamente el TA del servicio afectado
en el volumen/cache.

No solicitar TA repetidamente: WSAA puede devolver “El CEE ya posee un TA
válido” si se pide otro durante su ventana preventiva.

Tras emisiones de prueba, revisar auditoría:

```bash
docker compose --env-file .env.staging -f docker-compose.staging.yml exec api \
  sh -c 'tail -n 20 /app/.cache/audit/emisiones.jsonl'
```

---

## 8. Verificación final

1. Verificar configuración local:

```bash
curl "https://<HOST>/ready"
```

2. Confirmar servicios conocidos:

```bash
curl "https://<HOST>/api/arca/servicios" \
  -H "X-API-Key: <KEY>"
```

3. Probar cada servicio primero con una consulta sin efectos.
4. Revisar logs:

```bash
docker compose --env-file .env.staging \
  -f docker-compose.staging.yml logs -f api
```

5. Confirmar que ARCA entrega TA para el `service` exacto.
6. Confirmar que la respuesta del WSN no informa errores registrales.

## 9. Diagnóstico de errores frecuentes

### “Certificado no emitido por AC de confianza”

- Certificado del ambiente equivocado.
- Certificado vencido.
- Certificado no emitido por la CA de ARCA.
- Certificado y clave privada no coinciden.

### “Computador no autorizado a acceder al servicio”

- El certificado no está asociado al WSN.
- Se autorizó otro alias/certificado.
- Se autorizó el servicio para otro CUIT representado.
- En tercerización falta aceptar la delegación.
- Falta asignar la delegación al computador fiscal de SET API.
- El `service` solicitado al WSAA es incorrecto.

### “El CEE ya posee un TA válido”

Ya existe un TA vigente. El backend debe reutilizarlo; no generar uno por cada
request. Este proyecto usa cache de TA.

### Errores de fecha, expiración o firma

- Sincronizar reloj del VPS mediante NTP.
- Verificar zona horaria y fecha del sistema.
- Confirmar certificado vigente.
- Confirmar que el TRA respeta el formato requerido.

### Se obtiene TA pero el WSN rechaza la operación

La habilitación técnica está completa; falta una condición de negocio:

- punto de venta/emisión,
- actividad o régimen,
- domicilio/establecimiento,
- rol registral,
- numeración o códigos de referencia,
- datos obligatorios del comprobante.

---

## 10. Revocar un servicio

1. Ingresar como Administrador de Relaciones del CUIT representado.
2. Abrir **Consultar**.
3. Buscar el representante/computador.
4. Abrir el detalle.
5. Presionar **Revocar** sobre el WSN.
6. Confirmar y guardar la constancia.
7. Si era tercerizado, retirar también la subdelegación al computador.
8. Eliminar el CUIT/servicio de la ACL interna.
9. Rotar la API key si el vínculo comercial finalizó.

Cada WSN se revoca de manera independiente.

## 11. Fuentes oficiales

- [Certificados ARCA](https://www.arca.gob.ar/ws/documentacion/certificados.asp)
- [Documentación WSAA](https://www.arca.gob.ar/ws/documentacion/wsaa.asp)
- [Manual del desarrollador WSAA](https://arca.gob.ar/ws/WSAA/WSAAmanualDev.pdf)
- [Manual WSASS](https://www.arca.gob.ar/ws/WSASS/html/index.html)
- [Crear autorización en WSASS](https://www.arca.gob.ar/ws/WSASS/html/crearautorizacion.html)
- [Delegación de Web Services](https://arca.gob.ar/ws/WSAA/ADMINREL.DelegarWS.pdf)
- [Asociar certificado a WSN](https://arca.gob.ar/ws/WSAA/wsaa_asociar_certificado_a_wsn_produccion.pdf)
- [Catálogo oficial de WSN](https://www.arca.gob.ar/ws/documentacion/catalogo.asp)
- [Manual WSFE](https://www.arca.gob.ar/ws/documentacion/manuales/manual-desarrollador-ARCA-COMPG.pdf)
- [Manual WSFEX](https://arca.gob.ar/ws/documentacion/manuales/WSFEX-Manualparaeldesarrollador_V3.1.1_ARCA.pdf)
- [Manual WSCDC](https://arca.gob.ar/ws/WSCDCV1/WSCDC-manual-desarrollador-v4.pdf)
- [Manual Padrón A13](https://www.arca.gob.ar/ws/ws-padron-a13/manual-ws-sr-padron-a13-v1.3.pdf)
- [Manual WSCT](https://www.arca.gob.ar/ws/documentacion/manuales/Manual_Desarrollador_WSCT_v1.6.4.pdf)
- [Manual WSCPE](https://www.arca.gob.ar/ws/documentos/manual_wscpe_v2-0-5.pdf)
- [Manual WSREMCARNE](https://www.arca.gob.ar/ws/remitoElecCarnico/Manual-Desarrollador-WSREMCARNE-v3-4.pdf)
