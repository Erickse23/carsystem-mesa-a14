# Nota de uso de IA

La guía permite usar IA (incluido el código) si se declara y se documenta.

## Herramientas
- **Claude (Anthropic):** apoyo para escribir el código de la API, la web, las pruebas y la documentación. Todo fue ejecutado y probado por el equipo.
- **Gemini (Google):** dentro del producto, clasifica la urgencia y redacta borradores que el asesor revisa. No fija precios.
- [AGREGAR otras herramientas usadas por el equipo]

## Tres ejemplos donde la IA se equivocó y lo corregimos
1. **Redondeo de precios.** El cálculo inicial usaba el redondeo de Python (al par más cercano): 385.000 − 3 % daba $373.400 en vez de $373.500. La prueba de precio lo detectó y se cambió a redondeo comercial (`app/reglas.py`).
2. **Formato del mensaje del asesor.** Para poner puntos de miles en el precio, se reemplazaban todas las comas del texto, y el mensaje del asesor quedaba con puntos en lugar de comas. Se separó el formato del dinero (`pesos()` en `app/main.py`).
3. **Cotizaciones del MVP mezcladas con el histórico.** Las nuevas cotizaciones se guardaban sin la marca `mvp`, así que el tablero las contaba como histórico y la línea base cambiaba. Se detectó al probar el tablero y se corrigió.
4. **Compatibilidades inventadas (primera versión del sitio).** El prototipo inicial ponía las pastillas FR-101 para Spark GT. Según el expediente son para Mazda. Ahora la compatibilidad sale solo de `data/compatibilidad.csv`, derivado de la columna del expediente.

## Barreras para que la IA del producto no se salga de las reglas
- El texto del cliente se envía como **dato**, con instrucciones explícitas de no obedecerlo.
- Si el borrador menciona dinero, descuentos o porcentajes, **se descarta** y se usa la plantilla por reglas.
- El precio lo agrega el sistema; el asesor no puede escribir precios en el mensaje (la API lo rechaza).
- Pruebas: `tests/test_reglas.py::PruebasIA`. Ataques documentados por Contenidos en `docs/negocio/ataques_ia.md`.
