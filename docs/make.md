# Make: escenarios que reciben los avisos de la API

La API envía cada evento por **POST (JSON)** a un solo webhook de Make, definido en la variable `MAKE_WEBHOOK_URL` (archivo `.env` o variables de Render; nunca en el código). Si la variable no existe, el evento se registra como `simulado` en la tabla `notificaciones` y el flujo sigue funcionando.

Cada envío queda registrado en `notificaciones` con fecha, evento, destino y estado (`enviado`, `simulado` o `fallido`). Esa tabla es la evidencia para el jurado.

## Cómo montarlo (una vez)
1. En Make: **Create scenario → Webhooks → Custom webhook** → copiar la URL.
2. Ponerla en `MAKE_WEBHOOK_URL` y reiniciar la API.
3. Después del webhook, agregar un **Router** con una ruta por cada `evento` (filtro: `evento` = valor de la tabla).
4. En cada ruta, un módulo de correo (Gmail o Email) con los datos del evento.
5. Para la prueba del jurado: `SEGUIMIENTO_MINUTOS=2`, así el recordatorio sale a los 2 minutos.

## Eventos que envía la API

| `evento` | Destino | Cuándo | Datos principales | Acción en Make |
|---|---|---|---|---|
| `cotizacion_automatica` | cliente | Con existencias: precio calculado en segundos | correo, nombre, producto, cantidad, total, vigencia_hasta | Correo al cliente con precio y vigencia |
| `solicitud_para_asesor` | asesor | Sin existencias: borrador de IA listo | cotización, urgencia | Aviso al asesor (correo o Slack) |
| `respuesta_asesor` | cliente | El asesor confirmó la respuesta | correo, nombre, mensaje | Correo al cliente |
| `recordatorio_seguimiento` | cliente | Seguimiento autorizado (máximo 2) | versión A/B, texto, correo, baja | Correo con el texto de la versión |
| `pedido_confirmado` | cliente | Pago aprobado en la tienda | correo, nombre, total | Correo de confirmación |
| `pedido_nuevo` | asesor | Pago aprobado | total, entrega, problema | Aviso para alistar |
| `recordatorio_compra` | cliente | Pago sin terminar (máximo 2, con autorización) | correo, enlace | Correo de recordatorio |
| `contacto_web` | asesor | Formulario de contacto del inicio | nombre, tipo, vehículo, mensaje | Aviso al asesor |
| `alerta_reorden` | gerencia | Existencias ≤ mínimo (INV-01), una vez al día por referencia | sku, producto, existencias, mínimo | Correo a gerencia |
| `alerta_roas` | gerencia | ROAS de una campaña bajo `roas_minimo`, una vez al día por campaña | campaña, roas, umbral, inversión | Correo a gerencia (reto de Marketing) |

## Ejemplo de cuerpo recibido
```json
{
  "evento": "cotizacion_automatica",
  "cotizacion_id": "Q-0097",
  "destino": "cliente",
  "fecha": "2026-12-03 10:15:02",
  "correo": "cliente@ejemplo.com",
  "nombre": "Ana Pérez",
  "producto": "Filtro de aire",
  "cantidad": 1,
  "total": 56100,
  "vigencia_hasta": "2026-12-05 10:15"
}
```

## Evidencia para entregar
- Captura del escenario de Make con el router y sus rutas.
- Captura de un correo recibido.
- Consulta de la tabla `notificaciones` (o del panel) con estado `enviado`.
