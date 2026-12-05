# Informe de negocio (máximo 2 páginas)

> Lo completa el frente de negocio (Marketing, Contenidos y E-Commerce). Los archivos de apoyo están en `docs/negocio/`.

## 1. Resultado de los cinco criterios de aceptación
| Criterio | Resultado | Evidencia |
|---|---|---|
| Escenario de inversión (Marketing) | [COMPLETAR] | |
| Precisión de la IA en 10 PQR y 3 ataques (Contenidos) | [COMPLETAR] | `negocio/casos_pqr_ia.csv`, `negocio/ataques_ia.md` |
| Pruebas de precio con margen (E-Commerce) | 5 de 5 pasan | `tests/test_reglas.py`, `negocio/casos_precio.csv` |
| Lanzamiento y plantillas hechas por el equipo | [COMPLETAR] | enlaces de Canva |
| Diagramas del recorrido y del embudo | [COMPLETAR] | enlaces |

## 2. Lectura del tablero
[COMPLETAR: qué muestran los indicadores frente a la línea base]

## 3. Marketing
- Enlaces con código de campaña: `?c=WA-CMP01` (formato: 2 letras de canal + campaña). Para el lanzamiento: `?c=WA-LANZ01`.
- ROAS por campaña: lo calcula la API (panel → Indicadores y `/api/reporte/kpis`, una fila por campaña con línea base del expediente).
- Alerta de Make: si el ROAS de una campaña baja de `roas_minimo` (tabla `reglas`), la API envía `alerta_roas` a gerencia (ver `docs/make.md`). Marketing fija el umbral.
- Costo por venta y escenario con 20 % menos de inversión: [COMPLETAR]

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
| Desarrollo | | |
| Datos y analítica | | |
| Seguridad | | |
