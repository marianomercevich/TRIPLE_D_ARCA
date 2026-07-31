# API del gateway ARCA

Referencia explícita de todos los endpoints del backend. OpenAPI sigue
disponible en `/docs`, `/redoc` y `/openapi.json`.

## Convenciones

### URL base

- Local: `http://localhost:3000`
- Staging: `https://<STAGING_DOMAIN>`
- Producción: `https://<PROD_DOMAIN>`

### Autenticación

Todas las rutas `/api/*` requieren uno de estos headers:

```http
X-API-Key: <API_KEY>
```

o:

```http
Authorization: Bearer <API_KEY>
```

La key debe tener permiso para el CUIT y servicio requeridos. Los endpoints
operativos `/health`, `/ready` y la documentación no requieren autenticación.

### Correlation ID

El gateway acepta y propaga:

```http
X-Correlation-ID: <uuid-o-id-cliente>
```

Si no se envía, genera uno. La respuesta siempre incluye el mismo header.
Los errores JSON también exponen `correlation_id` en el body.

### Error estándar

```json
{
  "error": "Nombre del error",
  "message": "Descripción segura",
  "details": {},
  "correlation_id": "…"
}
```

Códigos comunes:

- `400`: parámetro, CUIT, servicio o método inválido.
- `401`: API key ausente o inválida.
- `403`: CUIT o servicio fuera de la ACL del cliente.
- `404`: recurso no encontrado en ARCA.
- `409`: conflicto de idempotencia.
- `422`: body inválido o comprobante rechazado por ARCA.
- `502`: ARCA/WSAA/SOAP no disponible o respondió con error técnico.
- `503`: backend no listo para operar.

Los mensajes de error **no** reenvían texto crudo de SOAP/excepciones al
cliente; solo un `reason` con el tipo de excepción cuando aplica.

---

## Operación y documentación

### `GET /health`

Liveness público. Confirma que el proceso HTTP responde.

Respuesta `200`:

```json
{"status": "ok"}
```

### `GET /ready`

Readiness público. Valida localmente API key, CUIT del certificado, certificado
y clave privada. No realiza una llamada a ARCA.

Respuesta `200`:

```json
{
  "status": "ready",
  "environment": "staging",
  "checks": {
    "api_key": true,
    "afip_cuit": true,
    "certificate": true,
    "private_key": true
  }
}
```

Devuelve `503` y `status: not_ready` si algún control falla.

### Documentación automática

- `GET /docs`: Swagger UI.
- `GET /redoc`: ReDoc.
- `GET /openapi.json`: especificación OpenAPI.

---

## Contribuyentes

### `GET /api/contribuyente/{cuit}`

Consulta padrón A13 y constancia de inscripción; devuelve también un resumen
fiscal. Requiere permisos `padron_a13` y `constancia`.

Parámetros:

- `cuit` (path): CUIT consultado. Acepta números, guiones o espacios.

Ejemplo:

```bash
curl "http://localhost:3000/api/contribuyente/20-11111111-2" \
  -H "X-API-Key: $API_KEY"
```

Respuesta `200`:

```json
{
  "cuit": "20111111112",
  "data": {
    "persona": {}
  },
  "fiscal": {
    "condicion_iva": "IVA Responsable Inscripto",
    "impuestos": [],
    "categoria_monotributo": null,
    "data": {}
  }
}
```

---

## Facturación electrónica WSFE

### `POST /api/comprobantes`

Solicita CAE para Facturas, NC/ND y FCE MiPyME. Requiere permiso `wsfe`.

Header opcional recomendado:

```http
Idempotency-Key: <identificador-único-de-la-operación>
```

Reenviar la misma key y el mismo body devuelve la respuesta almacenada sin
emitir nuevamente. La misma key con otro body devuelve `409`.

Cada emisión (aprobada, rechazada o error técnico) se registra en auditoría
durable (`AUDIT_DIR/emisiones.jsonl`) con principal, CUIT, tipo/punto,
resultado, CAE si hubo, y `correlation_id`.

Body mínimo de factura:

```json
{
  "cuit_emisor": "20111111112",
  "cbteTipo": 11,
  "ptoVta": 1,
  "concepto": 1,
  "docTipo": 99,
  "docNro": 0,
  "cbteFch": "20260730",
  "impTotal": 1210.00,
  "impNeto": 1000.00,
  "impIVA": 210.00,
  "iva": [
    {
      "id": 5,
      "baseImp": 1000.00,
      "importe": 210.00
    }
  ]
}
```

Campos principales:

- `cuit_emisor`: CUIT representado y autorizado en la ACL.
- `cbteTipo`: tipo ARCA.
- `ptoVta`: punto de venta, mayor a cero.
- `concepto`: `1` productos, `2` servicios, `3` ambos.
- `docTipo`, `docNro`: documento del receptor.
- `cbteDesde`, `cbteHasta`: opcionales; si faltan se obtiene el próximo número.
- `cbteFch`: fecha `AAAAMMDD`.
- `impTotal`: suma de neto, no gravado, exento, IVA y tributos.
- `impTotConc`, `impOpEx`, `impTrib`: opcionales, default `0`.
- `monId`: default `PES`.
- `monCotiz`: default `1`.
- `condicionIVAReceptorId`: condición IVA RG 5616.
- `iva`: alícuotas `{id, baseImp, importe}`.
- `tributos`: `{id, desc, baseImp, alic, importe}`.
- `cbtesAsoc`: obligatorio para NC/ND.
- `opcionales`: campos WSFE/FCE `{id, valor}`.

Para concepto `2` o `3` también son obligatorios:

```json
{
  "fchServDesde": "20260701",
  "fchServHasta": "20260731",
  "fchVtoPago": "20260810"
}
```

Ejemplo de NC con comprobante asociado:

```json
{
  "cuit_emisor": "20111111112",
  "cbteTipo": 13,
  "ptoVta": 1,
  "concepto": 1,
  "docTipo": 99,
  "docNro": 0,
  "cbteFch": "20260730",
  "impTotal": 121.00,
  "impNeto": 100.00,
  "impIVA": 21.00,
  "iva": [{"id": 5, "baseImp": 100.00, "importe": 21.00}],
  "cbtesAsoc": [{"tipo": 11, "ptoVta": 1, "nro": 25}]
}
```

Tipos admitidos:

- `1`, `6`, `11`: Facturas A, B, C.
- `2`, `7`, `12`: Notas de Débito A, B, C.
- `3`, `8`, `13`: Notas de Crédito A, B, C.
- `201`–`203`, `206`–`208`, `211`–`213`: FCE MiPyME A, B, C.

Respuesta aprobada `200`:

```json
{
  "cuit_emisor": "20111111112",
  "resultado": "A",
  "observaciones": [],
  "data": {
    "FeCabResp": {"Resultado": "A"},
    "FeDetResp": {}
  }
}
```

Un rechazo funcional de ARCA devuelve `422` con `resultado`, observaciones y
respuesta cruda en `details`.

### `GET /api/comprobantes/ultimo/{cbte_tipo}/{pto_vta}`

Obtiene el último número autorizado en WSFE. Requiere permiso `wsfe`.

Query:

- `cuit_emisor`: CUIT representado.

Ejemplo:

```bash
curl "http://localhost:3000/api/comprobantes/ultimo/11/1?cuit_emisor=20111111112" \
  -H "X-API-Key: $API_KEY"
```

Respuesta:

```json
{
  "cuit_emisor": "20111111112",
  "cbte_tipo": 11,
  "pto_vta": 1,
  "data": {"CbteNro": 25}
}
```

### `GET /api/comprobantes/{cbte_tipo}/{pto_vta}/{cbte_nro}`

Consulta un comprobante WSFE emitido. Requiere permiso `wsfe`.

Query:

- `cuit_emisor`: CUIT representado.

Respuesta:

```json
{
  "cuit_emisor": "20111111112",
  "resultado": null,
  "observaciones": [],
  "data": {
    "CbteDesde": 25,
    "CAE": "12345678901234"
  }
}
```

### `GET /api/puntos-venta`

Lista los puntos de venta WSFE del emisor. Requiere permiso `wsfe`.

Query:

- `cuit_emisor`: CUIT representado.

Respuesta:

```json
{
  "cuit_emisor": "20111111112",
  "puntos_venta": [
    {"Nro": 1, "EmisionTipo": "CAE", "Bloqueado": "N"}
  ]
}
```

---

## QR fiscal

### `POST /api/comprobantes/qr`

Genera el payload y URL oficial del QR. No consulta ARCA. Requiere permiso
`qr` y ACL para el CUIT.

Body:

```json
{
  "fecha": "2026-07-30",
  "cuit": "20111111112",
  "ptoVta": 1,
  "tipoCmp": 11,
  "nroCmp": 25,
  "importe": 1210.00,
  "moneda": "PES",
  "ctz": 1,
  "tipoDocRec": 99,
  "nroDocRec": 0,
  "tipoCodAut": "E",
  "codAut": "12345678901234"
}
```

`tipoDocRec` y `nroDocRec` son opcionales. `moneda`, `ctz` y `tipoCodAut`
tienen defaults `PES`, `1` y `E`.

Respuesta:

```json
{
  "payload": {},
  "url": "https://www.afip.gob.ar/fe/qr/?p=..."
}
```

---

## Constatación WSCDC

### `POST /api/constataciones`

Valida un comprobante CAE/CAEA. Requiere permiso `wscdc`.

Body:

```json
{
  "cuit_consulta": "20111111112",
  "cbteModo": "CAE",
  "cuitEmisor": "20111111112",
  "ptoVta": 1,
  "cbteTipo": 11,
  "cbteNro": 25,
  "cbteFch": "20260730",
  "impTotal": 1210.00,
  "codAutorizacion": "12345678901234",
  "docTipoReceptor": "99",
  "docNroReceptor": "0"
}
```

- `cuit_consulta` es opcional; por defecto usa `AFIP_CUIT`.
- `docTipoReceptor` y `docNroReceptor` son opcionales.

Respuesta:

```json
{
  "data": {
    "Resultado": "A"
  }
}
```

---

## Factura de exportación WSFEX

Todas las rutas requieren permiso `wsfex`.

### `POST /api/comprobantes/exportacion`

Autoriza una factura de exportación. `cmp` se envía a `FEXAuthorize` y debe
respetar la estructura WSFEX vigente.

```json
{
  "cuit_emisor": "20111111112",
  "cmp": {
    "Id": 1,
    "Fecha_cbte": "20260730",
    "Tipo_cbte": 19,
    "Punto_vta": 1
  }
}
```

Respuesta:

```json
{
  "cuit_emisor": "20111111112",
  "resultado": null,
  "observaciones": [],
  "data": {}
}
```

### `GET /api/comprobantes/exportacion/ultimo/{cbte_tipo}/{pto_vta}`

Query obligatorio: `cuit_emisor`.

Ejemplo:

```bash
curl "http://localhost:3000/api/comprobantes/exportacion/ultimo/19/1?cuit_emisor=20111111112" \
  -H "X-API-Key: $API_KEY"
```

### `GET /api/comprobantes/exportacion/{cbte_tipo}/{pto_vta}/{cbte_nro}`

Consulta un comprobante WSFEX. Query obligatorio: `cuit_emisor`.

---

## Gateway SOAP genérico

### `GET /api/arca/servicios`

Lista servicios permitidos, `wsid` y estilo de autenticación por defecto.

Respuesta:

```json
{
  "servicios": [
    {
      "key": "wsfe",
      "wsid": "wsfe",
      "description": "Facturacion electronica",
      "default_auth_style": "wsfe"
    }
  ]
}
```

Servicios disponibles: `padron_a13`, `constancia`, `wsfe`, `wscdc`, `wsfex`,
`wsct`, `wscpe` y `wsremcarne`.

### `POST /api/arca/ejecutar`

Ejecuta un método de un servicio SOAP allowlisted. Requiere ACL del servicio y
CUIT.

Body recomendado:

```json
{
  "service": "wsfe",
  "method": "FEDummy",
  "cuit": "20111111112",
  "params": {}
}
```

Campos opcionales:

- `wsid`: se deriva del servicio; si se envía debe coincidir.
- `inject_auth`: default `true`.
- `auth_style`: `wsfe`, `token_sign`, `auth_request` o `none`; se deriva por
  servicio cuando se omite.

Respuesta:

```json
{
  "service": "wsfe",
  "method": "FEDummy",
  "data": {}
}
```

---

## Servicios verticales

Los tres endpoints aceptan el mismo body:

```json
{
  "cuit": "20111111112",
  "method": "nombreMetodoSoap",
  "params": {}
}
```

El gateway obtiene el TA e inyecta `authRequest`. `method` y `params` deben
corresponder al WSDL vigente.

Respuesta común:

```json
{
  "cuit": "20111111112",
  "method": "nombreMetodoSoap",
  "data": {}
}
```

### `POST /api/turismo/ejecutar`

Gateway WSCT para comprobantes de turismo. Requiere permiso `wsct`.

### `POST /api/carta-porte/ejecutar`

Gateway WSCPE para Carta de Porte Electrónica. Requiere permiso `wscpe`.

### `POST /api/remitos-carnicos/ejecutar`

Gateway para Remito Electrónico Cárnico. Requiere permiso `wsremcarne`.

---

## Observabilidad

- Header de respuesta `X-Correlation-ID` en todas las rutas.
- Errores JSON incluyen `correlation_id`.
- Con `LOG_JSON=true` los logs de proceso son JSON e incluyen el mismo id.
- Emisiones WSFE: archivo append-only `AUDIT_DIR/emisiones.jsonl`.

Ejemplo de línea de auditoría:

```json
{
  "event": "emision_ok",
  "principal": "admin",
  "cuit_emisor": "20111111112",
  "cbte_tipo": 11,
  "pto_vta": 1,
  "resultado": "A",
  "cae": "12345678901234",
  "correlation_id": "…",
  "ts": 1753910000.0
}
```

Eventos: `emision_ok`, `emision_rechazada`, `emision_error`.

---

## Resumen de endpoints

- `GET /health`
- `GET /ready`
- `GET /docs`
- `GET /redoc`
- `GET /openapi.json`
- `GET /api/contribuyente/{cuit}`
- `POST /api/comprobantes`
- `GET /api/comprobantes/ultimo/{cbte_tipo}/{pto_vta}`
- `GET /api/comprobantes/{cbte_tipo}/{pto_vta}/{cbte_nro}`
- `GET /api/puntos-venta`
- `POST /api/comprobantes/qr`
- `POST /api/constataciones`
- `POST /api/comprobantes/exportacion`
- `GET /api/comprobantes/exportacion/ultimo/{cbte_tipo}/{pto_vta}`
- `GET /api/comprobantes/exportacion/{cbte_tipo}/{pto_vta}/{cbte_nro}`
- `GET /api/arca/servicios`
- `POST /api/arca/ejecutar`
- `POST /api/turismo/ejecutar`
- `POST /api/carta-porte/ejecutar`
- `POST /api/remitos-carnicos/ejecutar`
