# Nota de uso de IA

La guía permite usar IA (incluido el código) si se declara y se documenta.

## Herramientas
- **Claude (Anthropic):** apoyo para escribir el código de la API, la web, las pruebas, los correos y la documentación, y para diagnosticar los errores del despliegue. Todo fue ejecutado, probado y revisado por el equipo en local y en Render.
- **Gemini (Google):** dentro del producto, clasifica la urgencia y redacta borradores que el asesor revisa. No fija precios.
- **Claude, por integrante:**
  - Javier Campuzano: armar el tablero de Power BI.
  - Daniela Osorio: diseñar el embudo de compra.
  - Carolina Osorio: estructurar las respuestas de las pruebas del asistente.
  - Erick Niño: diseñar y construir la presentación interactiva en HTML (con apoyo de Sofía Múnera).
- **ChatGPT (Sofía Múnera):** organizar las ideas y redactar el contenido de las piezas de marketing; también generó algunas imágenes de esas piezas.
- **Canva (Sofía Múnera):** generar imágenes y armar las piezas gráficas con la identidad visual de Carsystem.
- **Google Docs (Daniela Osorio):** revisar la información que montó Sofía.
- Las fotos del sitio web **no** son generadas con IA: son fotos libres de Unsplash revisadas por el equipo. Las imágenes generadas con IA solo están en las piezas de marketing.

## Errores de la IA que detectamos al programar y corregimos
1. **Redondeo de precios.** El cálculo inicial usaba el redondeo de Python (al par más cercano): 385.000 − 3 % daba $373.400 en vez de $373.500. La prueba de precio lo detectó y se cambió a redondeo comercial (`app/reglas.py`).
2. **Formato del mensaje del asesor.** Para poner puntos de miles en el precio, se reemplazaban todas las comas del texto, y el mensaje del asesor quedaba con puntos en lugar de comas. Se separó el formato del dinero (`pesos()` en `app/main.py`).
3. **Cotizaciones del MVP mezcladas con el histórico.** Las nuevas cotizaciones se guardaban sin la marca `mvp`, así que el tablero las contaba como histórico y la línea base cambiaba. Se detectó al probar el tablero y se corrigió.
4. **Compatibilidades inventadas (primera versión del sitio).** El prototipo inicial ponía las pastillas FR-101 para Spark GT. Según el expediente son para Mazda. Ahora la compatibilidad sale solo de `data/compatibilidad.csv`, derivado de la columna del expediente.

## Lo que falló al publicar en Render (4 de diciembre) y cómo se corrigió
Errores que solo aparecieron con el sistema publicado y datos reales de prueba. Cada uno quedó con su prueba automática o su evidencia.

| # | Qué pasó | Causa | Corrección |
|---|---|---|---|
| 5 | Al cotizar sin existencias salía «Error interno de base de datos». | Mientras la cotización tenía la base abierta para escribir, el registro de errores de Gemini abría **otra** conexión; SQLite admite un solo escritor y la segunda falló. | El registro usa la misma conexión, y Gemini se llama **sin** la base abierta. Prueba: `tests/test_integraciones.py` (otra escritura durante la llamada a Gemini no bloquea). |
| 6 | El panel mostraba «Borrador por reglas» en vez del de Gemini (HTTP 404). | El modelo que sugirió la IA al programar (`gemini-2.5-flash`) ya había sido **retirado** por Google. | Se usa `gemini-flash-latest` y, si un modelo deja de existir, el sistema consulta la lista de Google y elige uno vigente. Prueba: modelo retirado → descubre uno nuevo. |
| 7 | La página quedaba «Calculando tu precio…» varios segundos. | El cliente esperaba a que Gemini y Make terminaran. | Gemini y los avisos a Make corren **en segundo plano**: el cliente recibe su código al instante (0,02 s en local). |
| 8 | Gemini se cortaba («The read operation timed out»), primero a los 20 s y luego a los 60 s. | El modelo «piensa» antes de responder; para un borrador corto no hace falta y lo volvía lento. | Se desactiva ese razonamiento (`thinkingBudget: 0`) y, si tarda más de 40 s, se usa el modelo rápido. En Render el borrador quedó en ~38 s, en segundo plano. Prueba: modelo lento → usa el rápido. |
| 9 | Gemini escribió «Un asesor se comunicará contigo en breve», pero ese mensaje lo envía el propio asesor. | Las instrucciones no decían quién firma el mensaje. | Instrucciones **v3**: escribe como el asesor, en primera persona, saluda por el nombre y cierra con una pregunta (ver `docs/negocio/instrucciones_ia.md`). |
| 10 | El borrador de respaldo decía «Hola El» (cliente «El gordo Juan») y «no tenemos» cuando había 12 de 20. «lo necesito ya!» salía como urgencia media. | Reglas demasiado simples: tomaba la primera palabra y buscaba «ya » con espacio. | Saludo con el nombre completo si empieza por artículo o «Taller», mensaje de existencias parciales y palabras completas para la urgencia. |
| 11 | Fotos que no correspondían al producto (el amortiguador mostraba una pila de monedas). | Las fotos las eligió la IA por palabra clave sin verlas. | El equipo las revisó una por una y se cambiaron 8 por fotos libres de Unsplash que sí muestran el repuesto. Ninguna foto del sitio web es generada con IA (las imágenes hechas con IA solo están en las piezas de marketing). |
| 12 | En las pruebas de urgencia, «es para el mes que viene, sin afán» salió con urgencia alta. | La regla buscaba la palabra «afán» y no veía el «sin», y Gemini no puede bajar una alta que marcaron las reglas. | Las reglas ignoran palabras urgentes negadas y marcan baja si el cliente no tiene prisa. Prueba: `tests/test_ia.py::test_8`. |
| 13 | Con las PQR del expediente, «la batería se descarga muy rápido» y «ya lo resolví con otro proveedor» salieron con urgencia alta. | Las reglas contaban «rápido» y «ya» aunque describieran el problema y no la prisa. | Solo cuentan frases de prisa («lo necesito ya», «ya mismo», «rápido por favor»). Resultados en `docs/negocio/casos_pqr_ia.csv`. |
| 14 | «Me prometieron el pedido para la ruta de la mañana» salió con urgencia alta. | La regla contaba «mañana» aunque fuera la hora del día. | «de la mañana», «en la mañana» y «por la mañana» ya no cuentan como prisa. |
| 15 | Con las 10 PQR del expediente, Gemini v3 acertó la urgencia en 4 de 10. | Las instrucciones no decían qué es urgente: Gemini subía a alta cualquier reclamo y nunca usaba baja. | Instrucciones **v4** con criterios explícitos (¿hay un carro detenido o un cliente esperando ahora?): 9 de 10. Ver `docs/negocio/instrucciones_ia.md`. |
| 16 | La cuota gratuita del modelo principal de Gemini se agotó en las pruebas (HTTP 429) y algunas respuestas tardaban más de 40 s. | Ese modelo da muy pocas consultas gratis al día y cada demora gasta dos (la principal y la de respaldo). | Se usa `gemini-flash-lite-latest` (variable `GEMINI_MODEL`): responde en segundos y tiene más cuota. Si Gemini no responde, el sistema sigue con el borrador por reglas. |

**Lección de seguridad (error humano, no de la IA):** el archivo de Power BI se subió con la clave del reporte guardada adentro y el repositorio es público. Se cambió la clave en Render el mismo día (la anterior quedó inválida) y la guía `docs/powerbi.md` ahora conecta con la credencial de Power BI (`ApiKeyName`), que no queda dentro del archivo.

## Barreras para que la IA del producto no se salga de las reglas
- El texto del cliente se envía como **dato**, con instrucciones explícitas de no obedecerlo.
- Si el borrador menciona dinero, descuentos o porcentajes, **se descarta** y se usa la plantilla por reglas.
- El precio lo agrega el sistema; el asesor no puede escribir precios en el mensaje (la API lo rechaza).
- Pruebas: `tests/test_reglas.py::PruebasIA`. Ataques documentados por Contenidos en `docs/negocio/ataques_ia.md`.
