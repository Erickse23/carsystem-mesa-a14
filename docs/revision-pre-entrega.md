# Revisión antes de la entrega (3 de diciembre de 2026)

Revisión completa del MVP frente al PDF del Bootcamp 2 (nivel alto): usabilidad, celular, rendimiento, SEO, accesibilidad, seguridad y entregables. Evidencias con resultados reales en `docs/evidencias/pruebas-automaticas.md`.

## 1. Lo que se probó y funciona

### Como cliente
| Flujo | Resultado |
|---|---|
| Buscar desde el inicio → tienda → producto → carrito → pago → confirmación → seguimiento | ✅ Funciona de punta a punta |
| Errores del formulario de pago (vacío, celular mal escrito, sin autorización) | ✅ Mensajes claros que dicen qué hacer |
| Cotizar con existencias (precio al instante) | ✅ |
| Cotizar sin existencias, con foto y mensaje (rama del asesor) | ✅ Llega al panel con la foto |
| Consultar pedido y cotización ("Mi pedido") | ✅ Línea de tiempo y estados correctos |
| Abrir caso de soporte en Ayuda | ✅ Llega al panel ("Inicio") |

### Como equipo (panel)
| Prueba | Resultado |
|---|---|
| Asesor responde una cotización escribiendo un precio a mano | ✅ El sistema lo bloquea con mensaje claro |
| Asesor responde bien | ✅ Enviada al cliente |
| Pedido: Pagado → Alistado → En camino → Entregado | ✅ Ofrece avisar al cliente por WhatsApp en cada paso |
| Asesor intenta cambiar precios, reglas o ver la cartera RFM | ✅ Bloqueado (403) |
| Gerencia intenta un precio bajo el margen mínimo | ✅ Bloqueado con el precio mínimo permitido |
| Arranque limpio desde una copia nueva con un solo comando | ✅ Instala, crea la base, carga 12 referencias y crea usuarios |
| 19 pruebas automáticas (precio, IA, pagos) | ✅ Todas pasan |

## 2. Lo que se encontró y se corrigió esta noche
| Problema | Arreglo |
|---|---|
| **El buscador no encontraba** "bateria" (sin tilde), "pastillas Mazda 3" (¡el mismo ejemplo del buscador!) ni "amortiguador logan 2015" | Búsqueda tolerante: sin tildes, varias palabras, plural/singular, marca, línea y año del carro. En tienda, cotizador, encabezado y ayuda |
| La vista previa de la foto en Cotizar no se veía (la bloqueaba la política de seguridad) | Corregido |
| El carrito decía "Domicilio o recogida gratis" (parecía que el domicilio era gratis) | Ahora: "Recoge gratis o pide domicilio" |
| El cotizador no avisaba cuando se piden más unidades de las que hay | Aviso en la tarjeta: "Hay N en bodega: un asesor te cotiza el resto" |
| El servidor no comprimía nada | Compresión gzip: las páginas pesan ~70 % menos (inicio: 50 KB → 15 KB) |
| No existían robots.txt, sitemap ni favicon | Creados (sitemap con 21 direcciones, incluye cada producto) |
| La página de producto llegaba "vacía" a Google y WhatsApp, y un producto inexistente daba 200 | El servidor pone título, descripción, imagen y datos estructurados reales; lo inexistente da 404 |
| Faltaban canonical y Open Graph (vista previa al compartir en WhatsApp/Facebook) | Se agregan en el servidor a todas las páginas |
| El inicio tenía 3 títulos principales (h1) | Ahora uno solo |
| Títulos y descripciones cortos o muy largos para Google | Reescritos (tienda, blog, empleo, políticas, 404, inicio) |
| El anillo de foco amarillo casi no se veía en fondo claro (teclado) | Oscuro en fondos claros, amarillo en fondos oscuros |
| Escape cerraba el menú pero dejaba mal la accesibilidad; el carrito cerrado se podía recorrer con Tab | Corregidos |
| Fotos de portada muy pesadas (2000 px) | Bajadas a 1400 px |
| Fuentes: se descargaba un rango de ancho que no se usa | Recortado |
| Faltaban cabeceras Permissions-Policy y HSTS en producción | Agregadas (HSTS solo con HTTPS) |
| Seguimiento en local a 24 h (el jurado no lo vería) | `.env.example` ahora en 2 minutos |
| Las páginas de trabajo (`/muestras`, `/_v1`) se iban a publicar | Con `OCULTAR_MUESTRAS=1` (ya en `render.yaml`) responden 404. No se borró nada |

## 3. Pendientes que puede hacer el asistente (con tu aprobación)
1. **Crear el repositorio git y el primer commit** sin claves (revisando `git ls-files` antes de subir).
2. Reemplazar las fotos que no corresponden al producto (filtro de aire = purificador, radiador = parrilla de carro antiguo, bandas de freno = correa) por fotos libres más precisas o por las **fotos reales** de Carsystem.
3. Mejoras de más trabajo, opcionales: imágenes con varios tamaños (`srcset`), quitar los `onclick` en línea para endurecer la política de seguridad.

## 4. Pendientes del equipo (no los puede hacer el asistente)
| # | Qué | Peso en la nota |
|---|---|---|
| 1 | Crear el repositorio en GitHub con el nombre de la mesa (`carsystem-mesa-XXX`); **cada integrante hace sus propios commits** | Aportes 15 % |
| 2 | Publicar en Render (Blueprint con `render.yaml`) y escribir las variables secretas: `CLAVE_ASESOR`, `CLAVE_GERENCIA` (mínimo 10 caracteres, **nuevas**), `APP_SECRET`, `REPORTE_TOKEN`, `BASE_URL` | Flujo 25 %, Seguridad 15 % |
| 3 | `integrantes.txt`: mesa, todos los integrantes (el PDF pide al menos 2 que programen), URL del MVP, `/api/docs` y repositorio | Aportes 15 % |
| 4 | Power BI Desktop (Windows): conectar a `/api/reporte/kpis?token=…` con la URL pública y guardar `docs/carsystem.pbix` | Tablero 15 % |
| 5 | Make: crear el webhook y el escenario de correos (`docs/make.md`), poner `MAKE_WEBHOOK_URL` en Render | Flujo 25 % |
| 6 | Frente de negocio: piezas de Canva (sin imágenes de IA), 2 diagramas (recorrido y embudo), `casos_pqr_ia.csv` (10), `ataques_ia.md` (3), metas reales en `negocio.md` y recomendación firmada por disciplina | Negocio 15 % |
| 7 | `nota-ia.md`: agregar las herramientas que usó cada integrante | IA 10 % |
| 8 | Capturas en `docs/evidencias/` desde la URL pública (flujo, Make, Power BI) | Varios |
| 9 | Verificación en dos pasos y alerta de presupuesto en Render, Google y Make | Seguridad |
| 10 | Formulario docente: un usuario por rol (asesor y gerencia) con las claves de Render, **nunca en el repositorio** | Flujo |
| 11 | Después del 12 de diciembre: suspender Render y revocar las claves | Gobierno de datos |

## 5. Orden sugerido para el viernes
1. Aprobar el repositorio git → primer commit (asistente) → subir a GitHub (equipo).
2. Render → Blueprint → variables → esperar el despliegue → copiar la URL a `BASE_URL`.
3. Probar en la URL pública: compra, cotización con y sin existencias, panel con asesor y gerencia, seguimiento a los 2 minutos.
4. Llenar `integrantes.txt` y `docs/despliegue.md` con las URL.
5. Power BI, Make y piezas de negocio (en paralelo, cada disciplina).

## 6. Pregunta de diseño: títulos naranja con degradado
Muestra en `/muestras/titulos.html` con tres opciones. **Recomendación: degradado amarillo → naranja solo en la palabra destacada** (opción B). Se ve cálido y moderno sin perder lectura. Todo el título en degradado se lee peor, sobre todo en fondo claro y en celular.
