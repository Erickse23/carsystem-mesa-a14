# Recordatorio A/B y correo de cotización

Los textos activos están en `app/main.py` (`TEXTOS_AB`). Proponer cambios aquí y Desarrollo los actualiza.

- **Versión A (recordatorio de vigencia):** Hola {nombre}, tu cotización {qid} de {producto} sigue vigente hasta {vig}. ¿Te la separamos? Responde SÍ y la alistamos.
- **Versión B (urgencia por existencias):** {nombre}, quedan pocas unidades de {producto}. Tu precio de la cotización {qid} se mantiene hasta {vig}. ¿La confirmamos hoy?
- **Correo de cotización automática (la API lo envía ya redactado al webhook de Make como evento `cotizacion_lista`):** lo que ya tiene precio con su vigencia y botón de pagar, y lo que revisa un asesor. Texto en `app/integraciones.py`; ejemplo real en `docs/evidencias/correo-cotizacion.png`.
