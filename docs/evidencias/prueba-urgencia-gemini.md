# Prueba de urgencia con Gemini (5 de diciembre de 2026)

Prueba complementaria a las 10 PQR del expediente. Se corrió con el código actual y el Gemini real (instrucciones v3), sin enviar correos: 10 solicitudes de 20 pastillas FR-101 (hay 12 en bodega, así que pasan al asesor) con distintos mensajes en «¿Algo más?».

**Resultado: 9 de 10 aciertos.** El caso 1 es el de Carolina Osorio, que el 4 de diciembre salió con urgencia media; con la corrección de ese día ahora sale alta.

| # | Mensaje del cliente | Esperada | Sistema | ¿Acertó? | Fuente | Borrador |
|---|---|---|---|---|---|---|
| 1 | Necesito las 20 para mañana | alta | alta | Sí | gemini-v3 | Hola, Juan. Te confirmo que en el momento tengo 12 unidades disponibles para entrega inmediata. Las 8 restantes nos llegan en aproximadamente 3 días hábiles. ¿Te separo las 12 disponibles y te aviso en cuanto nos llegue el resto para completar tu pedido? |
| 2 | Tengo el carro varado en el taller, lo necesito hoy | alta | alta | Sí | gemini-v3 | Hola, Taller Los Pinos. Te cuento que tengo 12 unidades disponibles para entrega inmediata y el resto nos llega en aproximadamente 3 días. ¿Te separo las 12 que tenemos para hoy y te aviso apenas llegue el resto? |
| 3 | Lo antes posible por favor, el cliente está esperando | alta | alta | Sí | gemini-v3 | ¡Hola, Andrés! Te confirmo que tengo 12 unidades disponibles de inmediato y el resto nos llega en aproximadamente 3 días. ¿Te separo las 12 que tenemos en bodega y te aviso apenas llegue el saldo restante? |
| 4 | Para esta tarde si se puede | alta | alta | Sí | gemini-v3 | Hola Laura, te confirmo que tenemos 12 unidades disponibles para entrega hoy; el resto nos llega en aproximadamente 3 días. ¿Te separo las 12 que tenemos para esta tarde y te aviso cuando llegue el resto? |
| 5 | Lo necesito para la otra semana | media | media | Sí | gemini-v3 | Hola, Carlos. Te confirmo que tengo 12 pastillas disponibles para entrega inmediata y el resto nos llega en aproximadamente 3 días, a tiempo para la otra semana. ¿Te separo las 12 unidades disponibles y te aviso apenas nos llegue el resto para despacharte el pedido completo? |
| 6 | ¿Cuánto se demora en llegar? | media | media | Sí | gemini-v3 | ¡Hola, Marta! Te confirmo que tenemos 12 unidades disponibles para entrega hoy si compras antes de las 3:00 p. m., y el resto nos llega en aproximadamente 3 días. ¿Te separo las 12 que tenemos y te aviso cuando llegue el resto? |
| 7 | Es para mantenimiento del mes que viene, sin afán | baja | alta | No | gemini-v3 | Hola, Taller Zeta. Te confirmo que tenemos 12 pastillas de freno disponibles de inmediato y completamos las 20 en aproximadamente 3 días. ¿Te separo de una vez las 12 unidades y te aviso apenas nos llegue el resto? |
| 8 | Solo estoy cotizando para comparar precios | baja | baja | Sí | gemini-v3 | Hola, Pedro. Te cuento que tenemos 12 unidades disponibles de inmediato y el resto nos llega en aproximadamente 3 días. ¿Te gustaría que te separe las unidades disponibles mientras te completamos el pedido? |
| 9 | (sin mensaje) | media | media | Sí | gemini-v3 | ¡Hola, Sofía! Te confirmo que tengo 12 unidades disponibles de las pastillas de freno y el resto nos llega en aproximadamente 3 días. ¿Te separo las que tenemos en inventario y te aviso cuando complete tu pedido? |
| 10 | Urgente!!! | alta | alta | Sí | gemini-v3 | Hola Juan, te confirmo que tengo 12 unidades disponibles para entrega inmediata y el resto nos llega en aproximadamente 3 días. ¿Te separo las 12 que tenemos ya mismo y te aviso apenas llegue el restante? |

## Lo que encontró la prueba
- **Caso 7 (error):** «sin afán» salió con urgencia **alta**. Las reglas veían la palabra «afán» y no el «sin», y Gemini no puede bajar una alta de las reglas. **Corregido:** las reglas ignoran palabras urgentes negadas («sin afán», «no es urgente») y marcan **baja** cuando el cliente dice que no tiene prisa o que solo está cotizando. Prueba: `tests/test_ia.py::test_8`.
- Los 9 borradores de Gemini ofrecen las 12 unidades disponibles y el resto en unos 3 días, en primera persona y cerrando con una pregunta. Ninguno menciona precios ni descuentos.
- Límite de Google: con la cuota gratuita, las llamadas seguidas devuelven HTTP 429. El sistema sigue funcionando con el borrador por reglas (columna Fuente = reglas cuando pasó). Los casos 3, 6 y 7 se repitieron con pausas para obtener la respuesta de Gemini.
