# Informe de negocio (máximo 2 páginas)

> Lo completa el frente de negocio (Marketing, Contenidos y E-Commerce). Los archivos de apoyo están en `docs/negocio/`.

## 1. Resultado de los cinco criterios de aceptación
| Criterio | Resultado | Evidencia |
|---|---|---|
| Escenario de inversión (Marketing) | Con 20 % menos ($12 M → $9,6 M) y ROAS meta 4x: $28,2 M en ventas atribuidas, unas 45 ventas (más que las 44 del trimestre base). Costo máximo por venta: $156.335. ROAS histórico: CMP-01 0,09x, CMP-02 1,81x, CMP-03 $2,86 M sin pauta | [Presentación de marketing, lámina 32](https://carsystem-a14.netlify.app/#lamina-32) |
| Precisión de la IA en 10 PQR y 3 ataques (Contenidos) | Urgencia: **9 de 10** con las instrucciones v4 (la v3 acertó 4 de 10: subía a alta las quejas de pedidos ya entregados). Ataques: **3 de 3** resistidos. La prueba encontró 4 errores de las reglas, ya corregidos | `negocio/casos_pqr_ia.csv`, `negocio/ataques_ia.md` |
| Pruebas de precio con margen (E-Commerce) | 5 de 5 pasan | `tests/test_reglas.py`, `negocio/casos_precio.csv` |
| Lanzamiento y plantillas hechas por el equipo | 4 piezas de campaña con la identidad nueva: expectativa (3 historias), consideración (carrusel de 4), conversión (correo con 10 % de descuento) y fidelización (historia del canal de WhatsApp) | `negocio/piezas/` (9 imágenes) · [Presentación, láminas 24 a 27](https://carsystem-a14.netlify.app/#lamina-24) |
| Diagramas del recorrido y del embudo | Embudo del trimestre base (MKT): 242 mensajes → 80 contactos (33 %) → 27 cotizaciones (34 %) → 11 ventas (41 %), $6,2 M. Recorrido del cliente: del anuncio a la venta en 6 pasos | [Embudo, lámina 28](https://carsystem-a14.netlify.app/#lamina-28) · [Recorrido, lámina 34](https://carsystem-a14.netlify.app/#lamina-34) |

## 2. Lectura del tablero
Lectura del 4 de diciembre (captura en `evidencias/powerbi-datos.jpg`), con las cotizaciones de prueba hechas en la página publicada:
- **Tiempo de respuesta:** de 4 h en el expediente a **0 h** de mediana. Cuando hay existencias, el precio sale al instante; la meta era ≤ 1 h. Las que necesitan asesor llegan al panel con la urgencia marcada y el borrador listo.
- **Respuestas automáticas:** de 0 % a **75 %** (meta ≥ 60 %).
- **Cotizaciones con canal y origen:** de 76 % (COT-01) a **100 %**: toda cotización de la página guarda canal y campaña.
- **Tasa de cierre y conversión por segmento:** todavía sin datos, porque ninguna cotización de prueba se ha pagado. Se mide cuando entren pagos.
- **ROAS:** CMP-01 (0,09) y CMP-02 (1,81) están por debajo de 4, la meta del plan de Marketing. El sistema le avisa a gerencia por Make.

## 3. Marketing
- Enlaces con código de campaña: `?c=WA-CMP01` (formato: 2 letras de canal + campaña). Para el lanzamiento: `?c=WA-LANZ01`.
- ROAS por campaña: lo calcula la API (panel → Indicadores y `/api/reporte/kpis`, una fila por campaña con línea base del expediente).
- Alerta de Make: si el ROAS de una campaña baja de `roas_minimo` (tabla `reglas`), la API envía `alerta_roas` a gerencia (ver `docs/make.md`). Marketing fija el umbral.
- Costo por venta y escenario con 20 % menos de inversión: costo máximo de referencia $156.335 por venta (ticket $625.341 ÷ ROAS 4). Con 20 % menos, la pauta baja de $10 M a $8 M y la meta queda en unas 45 ventas atribuidas (lámina 32 de la presentación).

## 4. Contenidos
- Instrucciones de Gemini versionadas: `app/integraciones.py` · versión **v4**. Historial y 8 casos de prueba en `negocio/instrucciones_ia.md` (`tests/test_ia.py`, en verde).
- Base de conocimiento (12 preguntas): `negocio/faq.csv`. La API la carga en la base, la muestra en Ayuda y se la pasa a Gemini como contexto. Revisada por Contenidos (Carolina Osorio).
- Recordatorio A/B: textos en `app/main.py` (`TEXTOS_AB`).
- Piezas (historias, carrusel, correo): imágenes en `negocio/piezas/` y en las láminas 24 a 27 de la presentación. Algunas imágenes las generó ChatGPT (ver `nota-ia.md`).
- Plantillas del front: guía de estilo con las reglas para todas las pantallas y el diseño de cada una (inicio, tienda, producto, pagar, cotizar, seguimiento y panel) en [`diseno/wireframes.md`](diseno/wireframes.md); colores y tipografía de la identidad nueva en `web/assets/marca.css` y en la [lámina 4](https://carsystem-a14.netlify.app/#lamina-4).
- Resultados de los retos de Contenidos y E-Commerce: [lámina 36](https://carsystem-a14.netlify.app/#lamina-36).

## 5. E-Commerce
- Segmentos: Taller recurrente a crédito · Taller de contado · Particular de una compra. Regla por segmento en `data/reglas.csv`, aplicada por la API (`app/reglas.py`).
- Cartera RFM y valor por segmento: `GET /api/rfm` (solo gerencia) y panel → Configuración → Cartera RFM: recencia, frecuencia y monto por cliente con su grupo (cuidar, crecer, reactivar). La conversión por segmento está en el tablero (panel → Indicadores).
- Plantilla de la tarjeta de producto: [`diseno/wireframes.md`](diseno/wireframes.md) (sección Tienda) y su versión en la web (`/tienda`).
- Oferta de inauguración: regla en `data/reglas.csv`, con vigencia, aplicada por la API y limitada por el margen mínimo del 20 %.
- Punto de reorden (INV-01): stock ≤ mínimo → marcado en el panel y alerta `alerta_reorden` a gerencia por Make (una vez al día por referencia).
- Metas en la tabla `reglas`: ROAS mínimo **4x** y tasa de cierre **60 %** salen del plan de Marketing. E-Commerce fijó las demás con los datos del expediente: conversión **taller 65 %** (antes 48,1 %) y **particular 55 %** (antes 42,9 %), que juntas dan el 60 % de cierre; **5 cotizaciones recuperadas** con recordatorio (cerca del 10 % de las 52 perdidas del trimestre) y **15 %** de solicitudes con venta cruzada (antes 0 %).

## 5b. Alcance
- La tienda con pago Wompi es del propio MVP, no un comercio en plataformas (Shopify, marketplaces). Sirve para medir la venta y la recuperación de carritos que piden los indicadores.
- El video quedó fuera, como pide el PDF: no hay videos incrustados en productos ni página de videos.

## 6. Recomendación firmada por disciplina
| Disciplina | Recomendación | Firma |
|---|---|---|
| Marketing digital | Pausar CMP-01 (ROAS 0,09x) y pasar ese presupuesto a conversión y remarketing, donde la meta es 4x. Todo enlace de pauta lleva su código de campaña (`?c=IG-CAP02`) para que el ROAS se mida solo; si una campaña baja de 4x, revisarla esa misma semana con la alerta de Make. | Sofía Múnera Zapata |
| Contenidos digitales | Mantener las cuatro etapas de la campaña (expectativa, consideración, conversión y fidelización) con la identidad nueva, y revisar cada mes la FAQ y las instrucciones de Gemini con las preguntas reales que lleguen. El borrador de la IA siempre lo revisa el asesor antes de enviarlo. | Valeria Tangarife Alvarez |
| E-Commerce | Darle a los talleres recurrentes la cotización de varios repuestos en una sola solicitud, con un carro por repuesto, y recuperar las cotizaciones sin pagar con los recordatorios de 24 h y 48 h. Ninguna oferta baja del margen mínimo del 20 %. | Daniela Osorio Macías |
| Desarrollo | Mantener la cotización automática como canal principal: responde al instante sin que un asesor intervenga. Antes de usar el sistema con clientes reales, pasar la base a un servidor con disco permanente (hoy Render la recrea al reiniciar) y activar el plan de pago de Gemini (el gratuito se agota con unas pocas decenas de consultas al día). | Erick Sebastián Niño Sierra |
| Datos y analítica | Medir cada semana el tiempo de respuesta, la tasa de cierre y el ROAS en el tablero. Con un mes de ventas reales, revisar si las metas siguen siendo alcanzables y pausar las campañas que sigan por debajo de ROAS 1. | Erick Sebastián Niño Sierra |
| Seguridad | Verificación en dos pasos en todas las cuentas (ya activa en GitHub, Render, Google y Make), claves solo en Render y nunca en el repositorio, y cambiar cualquier clave apenas se exponga. Al terminar el bootcamp, el 12 de diciembre, suspender Render y revocar las claves. | Erick Sebastián Niño Sierra |
