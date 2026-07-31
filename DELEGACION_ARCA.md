# Manual paso a paso: delegación de Web Services ARCA

Guía para que un cliente autorice a SET API a operar un Web Service de ARCA en
su nombre. Habilitación completa de servicios:
[HABILITACION_SERVICIOS_ARCA.md](HABILITACION_SERVICIOS_ARCA.md).

Última revisión: 30 de julio de 2026.

## Importante antes de empezar

La **delegación** se usa en producción. En homologación no se delega desde el
Administrador de Relaciones: se crea una autorización en WSASS para el alias,
CUIT representado y servicio.

Una delegación productiva tiene tres etapas:

```text
1. Cliente delega el servicio al CUIT de SET API
2. SET API acepta la designación
3. SET API asigna el servicio al Computador Fiscal/certificado
```

Si falta cualquiera de las tres, ARCA puede responder:

```text
Computador no autorizado a acceder al servicio
```

Cada servicio se delega individualmente. Delegar Facturación Electrónica no
habilita WSFEX, WSCDC, Carta de Porte ni otros servicios.

## Datos que deben intercambiarse

SET API debe informar al cliente:

- Razón social del proveedor.
- CUIT de SET API/proveedor.
- Nombre exacto de cada Web Service solicitado.
- Ambiente: producción.
- Fecha y responsable de la solicitud.

El cliente debe informar:

- Razón social.
- CUIT representado.
- Servicios delegados.
- Nombre y contacto del Administrador de Relaciones.
- Constancia F.3283/E de cada delegación.

Plantilla:

```text
CUIT representado (cliente):
Razón social:
CUIT representante (SET API):
Servicios:
  - Facturación Electrónica
  - ...
Administrador de Relaciones:
Fecha:
```

---

## Parte A — Lo que debe hacer el cliente

Esta parte la realiza el Administrador o Subadministrador de Relaciones del CUIT
que será representado.

### Paso 1: ingresar a ARCA

1. Abrir [https://www.arca.gob.ar/](https://www.arca.gob.ar/).
2. Presionar **Iniciar sesión**.
3. Ingresar CUIT/CUIL/CDI personal y Clave Fiscal.
4. Verificar que la cuenta tenga nivel de seguridad suficiente para administrar
   relaciones.

### Paso 2: abrir Administrador de Relaciones

1. Buscar **Administrador de Relaciones de Clave Fiscal**.
2. Abrir el servicio.
3. En el selector de representados, elegir la empresa/cliente correcto.

> No elegir por error a la persona física administradora. La pantalla debe
> mostrar el CUIT de la empresa que delegará el Web Service.

### Paso 3: iniciar una nueva relación

1. Seleccionar **Nueva Relación**.
2. Revisar que el **Representado** sea el CUIT del cliente.
3. En **Servicio**, presionar **Buscar**.

### Paso 4: elegir el servicio

En el buscador de servicios la navegación es siempre:

```text
ARCA  →  WebServices  →  <nombre del servicio>
```

1. Abrir el ícono / agrupación **ARCA** (ex AFIP). No elegir otro organismo.
2. Entrar en **WebServices** (a veces aparece como “Web Services”).
3. **Marcar / seleccionar solo el servicio que desean habilitar** en esa
   relación. No se habilitan todos de una vez: hay que crear **una relación por
   cada servicio** (Paso 7).

Todos estos servicios están bajo **ARCA → WebServices**, incluido el padrón:

| Si necesitan… | Marcar en pantalla (aprox.) | ID técnico |
|---------------|-----------------------------|------------|
| Emitir facturas A/B/C, NC, ND, FCE | **Facturación Electrónica** | `wsfe` |
| Facturas de exportación | **Factura Electrónica de exportación** | `wsfex` |
| Validar CAE de comprobantes recibidos | **Constatación de Comprobantes (WSCDCV1)** | `wscdc` |
| Consultar datos de un CUIT (padrón) | **Consulta a Padrón Alcance 13** | `ws_sr_padron_a13` |
| Condición IVA / impuestos / constancia | **Consulta a Padrón Constancia de Inscripción** | `ws_sr_constancia_inscripcion` |
| Comprobantes de turismo | **Web Service Turismo / Comprobantes de Turismo** | `wsct` |
| Carta de porte electrónica | **Carta de Porte Electrónica (WSCPE)** | `wscpe` |
| Remito electrónico cárnico | **Remito Electrónico Cárnico** | `wsremcarne` |

Recomendado para el uso típico del gateway SET API (contribuyente + facturación):

1. Marcar **Facturación Electrónica** (`wsfe`) → confirmar esa relación.
2. Volver a Nueva Relación y marcar **Consulta a Padrón Alcance 13**.
3. Volver a Nueva Relación y marcar **Consulta a Padrón Constancia de Inscripción**.

Agregar los demás solo si el cliente los usa (exportación, constatación,
turismo, CPE, remito).

Notas:

- Padrón A13 y Constancia están en el **mismo aplicativo ARCA / WebServices**
  que Facturación Electrónica; no buscarlos en otro organismo.
- No elegir el antiguo **Alcance 5** (`ws_sr_padron_a5`): está deprecado.
- Los rótulos de la UI pueden variar (p. ej. “WS de Consulta Padrón A13”);
  confirmar por la descripción o el ID.
- Si no aparece bajo **ARCA → WebServices**, revisar filtros o permisos de
  Administrador de Relaciones.

### Paso 5: designar a SET API

1. En **Representante**, presionar **Buscar**.
2. Elegir la opción para ingresar CUIT/CUIL/CDI.
3. Escribir el CUIT de SET API/proveedor, sin guiones.
4. Presionar **Buscar**.
5. Verificar que ARCA muestre la razón social correcta.
6. Seleccionar ese representante.

No elegir un Computador Fiscal del cliente: en este caso se está tercerizando
el servicio y el representante debe ser el CUIT de SET API.

### Paso 6: confirmar

Antes de confirmar, revisar:

```text
Representado: CUIT del cliente
Servicio: Web Service solicitado
Representante: CUIT de SET API
```

1. Presionar **Confirmar**.
2. Confirmar nuevamente si ARCA presenta una pantalla de revisión.
3. Descargar o imprimir la constancia **F.3283/E**.
4. Enviar la constancia a SET API.

### Paso 7: repetir por cada servicio

Volver a **Nueva Relación** y repetir los pasos 3 a 6 para **cada** WSN que
quieran habilitar. ARCA genera una relación y constancia separada por servicio.

Ejemplo: si el cliente pide facturar y consultar CUIT, deben quedar al menos
tres relaciones marcadas/confirmadas:

1. Facturación Electrónica  
2. Consulta a Padrón Alcance 13  
3. Consulta a Padrón Constancia de Inscripción  

Checklist del cliente:

- [ ] Entró como administrador del CUIT correcto.
- [ ] Seleccionó al cliente como representado.
- [ ] Marcó el servicio correcto en **ARCA → WebServices**.
- [ ] Ingresó el CUIT correcto de SET API.
- [ ] Confirmó la relación.
- [ ] Guardó F.3283/E.
- [ ] Repitió el proceso para cada servicio que desea habilitar.
- [ ] Avisó a SET API que las designaciones están pendientes de aceptación.

---

## Parte B — Lo que debe hacer SET API

Esta parte la realiza el Administrador de Relaciones del CUIT que recibió la
delegación.

### Paso 8: aceptar la designación

1. Ingresar a ARCA con Clave Fiscal.
2. Abrir **Administrador de Relaciones de Clave Fiscal**.
3. Seleccionar el CUIT de SET API como representado.
4. Abrir **Aceptación de Designación**, **Designaciones pendientes** o la cuarta
   opción del menú, según la interfaz vigente.
5. Buscar la relación enviada por el CUIT cliente.
6. Verificar:
   - CUIT del cliente,
   - servicio delegado,
   - fecha de designación.
7. Presionar **Aceptar**.
8. Guardar la constancia.
9. Repetir para todos los servicios delegados.

Aceptar la designación todavía no habilita el backend. Falta asignarla a un
Computador Fiscal.

### Paso 9: elegir el cliente como representado

1. Volver al menú principal del Administrador de Relaciones.
2. Seleccionar **Nueva Relación**.
3. En Representado, elegir el CUIT del cliente.

Después de aceptar la designación, el CUIT del cliente debe aparecer entre los
representados disponibles.

Si no aparece:

- cerrar sesión y volver a entrar,
- verificar que la designación fue aceptada,
- confirmar que el cliente delegó al CUIT correcto de SET API.

### Paso 10: seleccionar el servicio delegado

1. Presionar **Buscar** en Servicio.
2. La lista debe mostrar únicamente los servicios que el cliente autorizó a
   SET API.
3. Seleccionar el servicio correspondiente.

Si el servicio no aparece:

- el cliente delegó otro servicio,
- la designación sigue pendiente,
- se eligió otro CUIT representado,
- la relación fue revocada.

### Paso 11: asignar el Computador Fiscal

1. En Representante, presionar **Buscar**.
2. Seleccionar el **Computador Fiscal** asociado al certificado productivo que
   usa `afip-padron-ms`.
3. No ingresar otro CUIT: una subdelegación no puede continuar hacia una
   tercera empresa.
4. Confirmar el alias/nombre del computador.

Ejemplo de alias:

```text
set-api-prod-01
```

### Paso 12: confirmar la subdelegación

Revisar:

```text
Representado: CUIT del cliente
Servicio: WSN delegado
Representante: computador/certificado SET API
```

1. Presionar **Confirmar**.
2. Confirmar la pantalla final.
3. Descargar la constancia F.3283/E.
4. Repetir por cada servicio y cliente.

Checklist de SET API:

- [ ] Aceptó cada designación.
- [ ] El cliente aparece como representado.
- [ ] Seleccionó el mismo servicio delegado.
- [ ] Asignó el Computador Fiscal productivo correcto.
- [ ] Guardó cada F.3283/E.
- [ ] Configuró la ACL interna del backend.
- [ ] Probó la obtención de TA y una operación sin efectos.

---

## Parte C — Configurar el cliente en el backend

Agregar el CUIT y servicios a la API key correspondiente.

Ejemplo:

```env
API_CLIENTS_JSON=[{"name":"cliente-acme","api_key":"<API_KEY_CLIENTE>","cuits":["<CUIT_CLIENTE>"],"services":["wsfe","wscdc","qr"]}]
```

Nombres internos:

- Facturación: `wsfe`.
- Exportación: `wsfex`.
- Constatación: `wscdc`.
- Padrón A13: `padron_a13`.
- Constancia: `constancia`.
- Turismo: `wsct`.
- Carta de Porte: `wscpe`.
- Remito Cárnico: `wsremcarne`.
- QR local: `qr`.

Reiniciar el backend después de modificar el entorno:

```bash
# Staging (homologación)
docker compose --env-file .env.staging \
  -f docker-compose.staging.yml up -d

# Producción
docker compose --env-file .env.prod \
  -f docker-compose.prod.yml up -d
```

Detalle operativo: [STAGING.md](STAGING.md) y [PRODUCTION.md](PRODUCTION.md).

---

## Parte D — Verificar la delegación

### Paso 13: comprobar readiness

```bash
curl "https://<HOST>/ready"
```

Debe responder:

```json
{
  "status": "ready"
}
```

### Paso 14: ejecutar una consulta sin efectos

Ejemplo WSFE:

```bash
curl "https://<HOST>/api/puntos-venta?cuit_emisor=<CUIT_CLIENTE>" \
  -H "X-API-Key: <API_KEY_CLIENTE>"
```

Ejemplo Padrón/Constancia:

```bash
curl "https://<HOST>/api/contribuyente/<CUIT_A_CONSULTAR>" \
  -H "X-API-Key: <API_KEY_CLIENTE>"
```

Ejemplo Turismo:

```bash
curl -X POST "https://<HOST>/api/turismo/ejecutar" \
  -H "X-API-Key: <API_KEY_CLIENTE>" \
  -H "Content-Type: application/json" \
  -d '{
    "cuit":"<CUIT_CLIENTE>",
    "method":"consultarTiposComprobantes",
    "params":{}
  }'
```

### Paso 15: interpretar el resultado

La delegación está técnicamente correcta cuando:

- WSAA entrega un TA para el servicio.
- La respuesta no contiene “Computador no autorizado”.
- El WSN responde datos o un error funcional de negocio.

Un error funcional de punto de venta, actividad o datos no significa
necesariamente que la delegación esté mal: indica que la autenticación fue
superada y falta resolver una condición del servicio.

---

## Solución de problemas

### La designación no aparece en SET API

1. Verificar el CUIT representante usado por el cliente.
2. Confirmar que el cliente presionó Confirmar.
3. Solicitar la constancia F.3283/E.
4. Cerrar sesión y volver a ingresar.
5. Revisar Designaciones pendientes.

### El cliente no aparece como representado

1. Confirmar que SET API aceptó la designación.
2. Verificar que se ingresó con el Administrador del CUIT SET API correcto.
3. Cerrar sesión y reingresar.

### El servicio no aparece al crear la subdelegación

1. Seleccionar al cliente como representado.
2. Confirmar que el cliente delegó exactamente ese WSN.
3. Revisar que la relación no esté revocada.

### “Computador no autorizado a acceder al servicio”

Verificar en este orden:

1. Certificado de producción contra endpoints de producción.
2. `service`/wsid correcto.
3. Cliente delegó el WSN a SET API.
4. SET API aceptó la designación.
5. SET API asignó ese WSN y cliente al computador correcto.
6. El backend está firmando con el certificado de ese computador.
7. El CUIT enviado es el CUIT representado delegado.

### La delegación está bien pero ARCA rechaza

Revisar requisitos de negocio:

- punto de venta/emisión,
- régimen y actividad,
- domicilios y establecimientos,
- roles registrales,
- numeración,
- datos obligatorios.

---

## Revocar una delegación

La revocación principal la realiza el cliente:

1. Ingresar a Administrador de Relaciones.
2. Seleccionar al cliente como representado.
3. Abrir **Consultar**.
4. Buscar a SET API entre los representantes.
5. Abrir el detalle de relaciones.
6. Presionar **Revocar** junto al servicio.
7. Confirmar.
8. Guardar la constancia.
9. Repetir por cada servicio.

Luego SET API debe:

1. retirar el CUIT/servicio de `API_CLIENTS_JSON`,
2. revocar o eliminar la subdelegación al computador si aún figura,
3. limpiar el TA del servicio,
4. rotar la API key del cliente si finalizó la relación.

---

## Solicitud modelo para enviar al cliente

```text
Asunto: Delegación de Web Service ARCA a SET API

Solicitamos delegar desde el Administrador de Relaciones de Clave Fiscal:

Representado: <RAZÓN SOCIAL CLIENTE> — CUIT <CUIT CLIENTE>
Representante: <RAZÓN SOCIAL SET API> — CUIT <CUIT SET API>

Servicios:
- <SERVICIO 1>
- <SERVICIO 2>

Por cada servicio:
1. Ingresar como Administrador de Relaciones del cliente.
2. Nueva Relación.
3. Buscar el servicio dentro de Web Services.
4. Seleccionar como representante el CUIT de SET API.
5. Confirmar.
6. Enviar la constancia F.3283/E.

La delegación debe realizarse una vez por cada servicio.
```

## Fuente oficial

- [Delegación de Web Services con el Administrador de Relaciones](https://arca.gob.ar/ws/WSAA/ADMINREL.DelegarWS.pdf)
- [Asociar certificado a un WSN](https://arca.gob.ar/ws/WSAA/wsaa_asociar_certificado_a_wsn_produccion.pdf)
- [Administrador de Relaciones — guía ARCA](https://serviciosweb.arca.gob.ar/genericos/guiasPasoPaso/VerGuia.aspx?id=26)
