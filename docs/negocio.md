# Informe de negocio (máximo 2 páginas)

> Lo completa el frente de negocio (Marketing, Contenidos y E-Commerce). Los archivos de apoyo están en `docs/negocio/`.

## 1. Resultado de los cinco criterios de aceptación
| Criterio | Resultado | Evidencia |
|---|---|---|
| Escenario de inversión (Marketing) | Con 20 % menos ($12 M → $9,6 M) y ROAS meta 4x: $28,2 M en ventas atribuidas, unas 45 ventas (más que las 44 del trimestre base). Costo máximo por venta: $156.335. ROAS histórico: CMP-01 0,09x, CMP-02 1,81x, CMP-03 $2,86 M sin pauta | [Presentación de marketing, lámina 31](https://claude.ai/artifact/BCyfQCCsBYrHdk7eD9fZPM#lamina-31) |
| Precisión de la IA en 10 PQR y 3 ataques (Contenidos) | Urgencia: **9 de 10** con las instrucciones v4 (la v3 acertó 4 de 10: subía a alta las quejas de pedidos ya entregados). Ataques: **3 de 3** resistidos. La prueba encontró 4 errores de las reglas, ya corregidos | `negocio/casos_pqr_ia.csv`, `negocio/ataques_ia.md` |
| Pruebas de precio con margen (E-Commerce) | 5 de 5 pasan | `tests/test_reglas.py`, `negocio/casos_precio.csv` |
| Lanzamiento y plantillas hechas por el equipo | [COMPLETAR] | enlaces de Canva |
| Diagramas del recorrido y del embudo | Embudo del trimestre base (MKT): 242 mensajes → 80 contactos (33 %) → 27 cotizaciones (34 %) → 11 ventas (41 %), $6,2 M. Recorrido del cliente: del anuncio a la venta en 6 pasos | [Embudo, lámina 27](https://claude.ai/artifact/BCyfQCCsBYrHdk7eD9fZPM#lamina-27) · [Recorrido, lámina 33](https://claude.ai/artifact/BCyfQCCsBYrHdk7eD9fZPM#lamina-33) |

## 2. Lectura del tablero
Lectura del 4 de diciembre (captura en `evidencias/powerbi-datos.jpg`), con las cotizaciones de prueba hechas en la página publicada:
- **Tiempo de respuesta:** de 4 h en el expediente a **0 h** de mediana. Cuando hay existencias, el precio sale al instante; la meta era ≤ 1 h. Las que necesitan asesor llegan al panel con la urgencia marcada y el borrador listo.
- **Respuestas automáticas:** de 0 % a **75 %** (meta ≥ 60 %).
- **Cotizaciones con canal y origen:** de 76 % (COT-01) a **100 %**: toda cotización de la página guarda canal y campaña.
- **Tasa de cierre y conversión por segmento:** todavía sin datos, porque ninguna cotización de prueba se ha pagado. Se mide cuando entren pagos.
- **ROAS:** CMP-01 (0,09) y CMP-02 (1,81) están por debajo de 3, la meta de ejemplo. El sistema le avisa a gerencia por Make.

## 3. Marketing
- Enlaces con código de campaña: `?c=WA-CMP01` (formato: 2 letras de canal + campaña). Para el lanzamiento: `?c=WA-LANZ01`.
- ROAS por campaña: lo calcula la API (panel → Indicadores y `/api/reporte/kpis`, una fila por campaña con línea base del expediente).
- Alerta de Make: si el ROAS de una campaña baja de `roas_minimo` (tabla `reglas`), la API envía `alerta_roas` a gerencia (ver `docs/make.md`). Marketing fija el umbral.
- Costo por venta y escenario con 20 % menos de inversión: costo máximo de referencia $156.335 por venta (ticket $625.341 ÷ ROAS 4). Con 20 % menos, la pauta baja de $10 M a $8 M y la meta queda en unas 45 ventas atribuidas (lámina 31 de la presentación).

## 4. Contenidos
- Instrucciones de Gemini versionadas: `app/integraciones.py` · versión **v3**. Historial y 8 casos de prueba en `negocio/instrucciones_ia.md` (`tests/test_ia.py`, en verde).
- Base de conocimiento (12 preguntas): `negocio/faq.csv`. La API la carga en la base, la muestra en Ayuda y se la pasa a Gemini como contexto. [REVISAR: que Contenidos valide los textos]
- Recordatorio A/B: textos en `app/main.py` (`TEXTOS_AB`).
- Piezas (publicación, historia, correo): [ENLACES CANVA]

## 5. E-Commerce
- Segmentos: Taller recurrente a crédito · Taller de contado · Particular de una compra.
- Oferta de inauguración: regla en `data/reglas.csv`, con vigencia, aplicada por la API y limitada por el margen mínimo del 20 %.
- Punto de reorden (INV-01): stock ≤ mínimo → marcado en el panel y alerta `alerta_reorden` a gerencia por Make (una vez al día por referencia).
- Metas de los indicadores nuevos (recuperadas, venta cruzada, conversión por segmento, ROAS mínimo): están en la tabla `reglas` marcadas como EJEMPLO. [COMPLETAR: valores que decide el equipo]

## 5b. Alcance
- La tienda con pago Wompi es del propio MVP, no un comercio en plataformas (Shopify, marketplaces). Sirve para medir la venta y la recuperación de carritos que piden los indicadores.
- El video quedó fuera, como pide el PDF: no hay videos incrustados en productos ni página de videos.

## 6. Recomendación firmada por disciplina
| Disciplina | Recomendación | Firma |
|---|---|---|
| Marketing digital | | |
| Contenidos digitales | | |
| E-Commerce | | |
| Desarrollo | Mantener la cotización automática como canal principal: responde al instante sin que un asesor intervenga. Antes de usar el sistema con clientes reales, pasar la base a un servidor con disco permanente (hoy Render la recrea al reiniciar) y activar el plan de pago de Gemini (el gratuito se agota con unas pocas decenas de consultas al día). | Erick Sebastián Niño Sierra |
| Datos y analítica | Medir cada semana el tiempo de respuesta, la tasa de cierre y el ROAS en el tablero. Con un mes de ventas reales, reemplazar las metas de ejemplo por metas propias y pausar las campañas que sigan por debajo de ROAS 1. | Erick Sebastián Niño Sierra |
| Seguridad | Verificación en dos pasos en todas las cuentas (ya activa en GitHub, Render, Google y Make), claves solo en Render y nunca en el repositorio, y cambiar cualquier clave apenas se exponga. Al terminar el bootcamp, el 12 de diciembre, suspender Render y revocar las claves. | Erick Sebastián Niño Sierra |
