# Seguridad y gobierno de datos · 8 controles

| # | Control | Cómo se cumple | Evidencia / cómo verificarlo |
|---|---|---|---|
| 1 | **Autenticación con hash** | Contraseñas con PBKDF2-SHA256 (210.000 iteraciones) y sal única. Sesión en cookie `httpOnly`, `SameSite=Strict` y `Secure` en producción, 8 horas. Bloqueo de 10 min tras 5 intentos fallidos **desde la misma IP** (así un intruso no bloquea al asesor ni al jurado); además, 30 fallos de una cuenta desde cualquier IP la bloquean 30 min. | `app/seguridad.py`. En la base, la tabla `usuarios` solo tiene `hash` y `salt`. Probar 6 claves malas → "Demasiados intentos". |
| 2 | **Rol verificado en la API; solo gerencia cambia precios** | Cada ruta interna usa `requiere("asesor","gerencia")` o `requiere("gerencia")`. La pantalla no decide permisos. | Con sesión de asesor: `PATCH /api/productos/FR-101` → **403**. Con gerencia → 200 (y queda en auditoría). |
| 3 | **Validación y consultas parametrizadas** | Pydantic valida tipos, largos, celular colombiano, correo, SKU y cantidades. Todo SQL usa `?`. Se quitan `<` y `>` del texto libre. | `app/main.py` (modelos), `app/db.py`. Probar celular "123" → 422. |
| 4 | **Claves en variables de entorno** | Gemini, Make, token de Power BI y contraseñas de prueba solo en `.env` (fuera del repositorio por `.gitignore`) o en el panel de Render. | `.env.example` sin valores; `git log -p` no muestra claves. |
| 5 | **Solo datos del caso** | La base se llena solo con los CSV del expediente. Teléfonos enmascarados en la bandeja (`*** *** 1234`). A Gemini no se le envía celular ni correo. | `app/main.py` (`caso = {...}`), `app/integraciones.py`. |
| 6 | **Usuario y hora de cada cambio** | Tabla `auditoria`: precio, existencias, reglas, respuestas, cierres, recordatorios, inicios de sesión. | Panel → **Auditoría** (solo gerencia) o `GET /api/auditoria`. |
| 7 | **Respaldo y restauración de SQLite** | `app/respaldo.py crear` usa la API de backup de SQLite (copia consistente). `restaurar` revisa integridad antes de reemplazar. | `python app/respaldo.py crear` → `respaldos/carsystem-AAAAMMDD-HHMMSS.db`. |
| 8 | **Gemini solo en la API; el asesor confirma** | La llamada a Gemini ocurre en el servidor. El borrador nunca llega al cliente sin que el asesor pulse "Revisar y enviar". Si el borrador menciona dinero o descuentos, se descarta. El precio lo agrega el sistema. | `app/integraciones.py`, prueba `tests/test_reglas.py::PruebasIA`. |

## Pagos (tienda)
- La tarjeta, PSE o Nequi se ingresan **en la página de Wompi**; Carsystem nunca ve ni guarda datos de pago.
- El monto lo calcula la API y va firmado con la **firma de integridad** de Wompi (SHA-256 con el secreto de integridad, que solo vive en el servidor).
- Un pedido solo pasa a "Pagado" si Wompi lo confirma: consulta de la transacción (referencia y monto deben coincidir) o evento con **checksum verificado** (`WOMPI_EVENTS_SECRET`). Un evento repetido no descuenta existencias dos veces (prueba `tests/test_tienda.py`).
- Sin llaves, el pago es **simulado** y la ruta de simulación se desactiva sola cuando se configuran las llaves.
- Seguimiento sin cuenta: enlace con token aleatorio o número de pedido + últimos 4 dígitos del celular.
- Límite de intentos (`app/seguridad.py`): las consultas con los últimos 4 dígitos del celular (seguimiento de pedido o de cotización, pago de una cotización, baja y fotos) se frenan tras 10 fallos por IP en 10 min o 10 fallos sobre el mismo pedido en 1 hora → **429**. Así no se pueden probar las 10.000 combinaciones para ver la dirección de un cliente. Los formularios públicos tienen tope por IP: 20 cotizaciones, 10 mensajes de contacto y 30 compras por hora (protege la cuota de Gemini y de Make).
- Fotos subidas: solo JPG/PNG/WEBP verificados por contenido, máximo 4 MB. Las fotos de clientes (cotizaciones) no son públicas: solo las ve el equipo con sesión.

## Al publicar
- Solo HTTPS (Render lo da por defecto) y `COOKIE_SECURE=1`.
- Cabeceras: `Content-Security-Policy`, `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy`; `Cache-Control: no-store` en la API.
- Usuarios de prueba **sin contraseña por defecto**: se definen en Render o se generan al azar.
- Verificación en dos pasos en GitHub, Render, Google y Make: `docs/evidencias/2fa-*.png`.
- Alerta de presupuesto de IA: `IA_MAX_LLAMADAS_DIA` (al llegar al límite se registra `alerta_presupuesto_ia` y se usan reglas).
- Seguimiento: autorización separada (casilla opcional), **máximo 2 mensajes** y baja con el enlace "No quiero más recordatorios de esta cotización" en `/seguimiento`.
- La cartera RFM solo la ve gerencia (`GET /api/rfm` → 403 para asesor).
- **Tras la calificación:** retirar la publicación en Render y revocar las claves de Gemini y Make.
