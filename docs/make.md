# Make: escenarios que reciben los avisos de la API

La API envía cada evento por **POST (JSON)** a un solo webhook de Make, definido en la variable `MAKE_WEBHOOK_URL` (archivo `.env` o variables de Render; nunca en el código). Si la variable no existe, el evento se registra como `simulado` en la tabla `notificaciones` y el flujo sigue funcionando.

Cada envío queda registrado en `notificaciones` con fecha, evento, destino y estado (`enviado`, `simulado` o `fallido`). Esa tabla es la evidencia para el jurado.

## Cómo montarlo (una vez)
La API ya manda cada aviso **con el correo redactado**: `para` (destinatario), `asunto` y `cuerpo`. Por eso el escenario es corto:

1. **Webhooks → Custom webhook** → copiar la URL → ponerla en `MAKE_WEBHOOK_URL` (Render → Environment).
2. En Render, `CORREO_ASESOR` y `CORREO_GERENCIA`: los correos que reciben los avisos internos.
3. Después del webhook, un **Router** con 2 rutas: **Clientes** (`destino` = cliente y `para` existe) y **Equipo** (`destino` ≠ cliente y `para` existe). **Cada ruta necesita su propio módulo Gmail → Send an email** (si una ruta termina vacía, el aviso se pierde) con:
   - **To:** `{{para}}`
   - **Subject:** `{{asunto}}`
   - **Body type:** Raw HTML · **Content:** `{{cuerpo}}` (llega en HTML con saltos de línea y enlaces; `cuerpo_texto` trae la versión en texto plano)
4. Activar el escenario (**ON**, programación **Immediately**).
5. Para la prueba del jurado: `SEGUIMIENTO_MINUTOS=2`, así el recordatorio sale a los 2 minutos.

Si un cliente no dejó correo, `para` llega vacío y el filtro no envía nada: el aviso queda igual registrado en `notificaciones`.

## Eventos que envía la API

| `evento` | Destino | Cuándo | Datos principales | Acción en Make |
|---|---|---|---|---|
| `cotizacion_lista` | cliente | Al enviar la solicitud: **un solo correo** con lo que ya tiene precio (botón de pagar) y lo que revisa un asesor | código, con_precio, pendientes (con el carro de cada repuesto), total, vigencia_hasta, pagar | Correo al cliente |
| `solicitud_para_asesor` | asesor | Sin existencias: **un aviso por solicitud** con todos los repuestos pendientes y su carro | código, items, urgencia (la mayor) | Aviso al asesor (correo o Slack) |
| `respuesta_asesor` | cliente | El asesor confirmó la respuesta | correo, nombre, mensaje | Correo al cliente |
| `recordatorio_seguimiento` | cliente | Seguimiento autorizado (máximo 2) | versión A/B, texto, correo, baja | Correo con el texto de la versión |
| `pedido_confirmado` | cliente | Pago aprobado en la tienda | correo, nombre, total | Correo de confirmación |
| `pedido_nuevo` | asesor | Pago aprobado | total, entrega, problema | Aviso para alistar |
| `recordatorio_compra` | cliente | Pago sin terminar (máximo 2, con autorización) | correo, enlace | Correo de recordatorio |
| `contacto_web` | asesor | Formulario de contacto del inicio | nombre, tipo, vehículo, mensaje | Aviso al asesor |
| `alerta_reorden` | gerencia | Existencias ≤ mínimo (INV-01), una vez al día por referencia | sku, producto, existencias, mínimo | Correo a gerencia |
| `estado_pedido` | cliente | El asesor cambia el estado del pedido (alistado, despachado, entregado) | correo, nombre, estado, texto, seguimiento | Correo al cliente |
| `pago_rechazado` | cliente | Wompi rechaza el pago | correo, nombre, total, enlace | Correo para reintentar |
| `resumen_alertas` | gerencia | Al arrancar el servidor: un solo correo con las alertas pendientes | alertas | Correo a gerencia |
| `alerta_roas` | gerencia | ROAS de una campaña bajo `roas_minimo`, una vez al día por campaña | campaña, roas, umbral, inversión | Correo a gerencia (reto de Marketing) |

## Ejemplo de cuerpo recibido
```json
{
  "evento": "cotizacion_lista",
  "cotizacion_id": "A1B2C3",
  "destino": "cliente",
  "fecha": "2026-12-03 10:15:02",
  "correo": "cliente@ejemplo.com",
  "nombre": "Ana Pérez",
  "codigo": "A1B2C3",
  "total": 56100,
  "vigencia_hasta": "2026-12-05 10:15",
  "con_precio": [{"sku": "FI-601", "producto": "Filtro de aire", "cantidad": 1, "precio_unitario": 56100, "total": 56100, "vehiculo": "Renault Logan 1.6"}],
  "pendientes": [],
  "pagar": "/pagar?cotizacion=A1B2C3&k=...",
  "para": "cliente@ejemplo.com",
  "asunto": "...",
  "cuerpo": "<p>Hola Ana, ...</p>"
}
```

## Evidencia para entregar
- Captura del escenario de Make con el router y sus rutas.
- Captura de un correo recibido.
- Consulta de la tabla `notificaciones` (o del panel) con estado `enviado`.
