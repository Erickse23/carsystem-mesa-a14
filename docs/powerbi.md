# Power BI · tablero con línea base y metas

Power BI **no toca la base**: lee un endpoint **de solo lectura** de la API (la conexión a SQLite se abre en modo `ro`), protegido con un token.

## Conectar (Power BI Desktop, Windows)
1. Define `REPORTE_TOKEN` en `.env` (o en Render) y reinicia la API.
2. **El token nunca va en la URL ni en la consulta** (el `.pbix` se sube al repositorio público y lo guardaría adentro). Se usa la credencial de Power BI:
   - **Obtener datos → Consulta en blanco → Editor avanzado** y pega:
     ```
     let
       Fuente = Json.Document(Web.Contents("https://carsystem-conecta.onrender.com/api/reporte/kpis", [ApiKeyName = "token"]))
     in
       Fuente
     ```
   - Power BI pide credenciales: elige **API web** y pega el token en **Clave**. Queda guardado en tu computador, no en el archivo.
   - Tablas: igual, cambiando `kpis` por `cotizaciones`, `ventas`, `campanas`, `productos`, `interacciones` o `pqr`.
   - Si ya tenías el token en la URL: **Transformar datos → Configuración del origen de datos → Borrar permisos**, corrige las consultas y vuelve a guardar.
3. En Power Query: **A tabla → Expandir** columnas.
   - `/api/reporte/kpis` devuelve **una fila por indicador** con `id`, `indicador`, `linea_base`, `actual`, `meta`, `sentido` y `actualizado`: los 9 indicadores, con la conversión separada por segmento, el ROAS por campaña y el A/B por versión.
4. Página **Operación**: tarjetas de tiempo de respuesta, cierre y canal con línea base y meta.
5. **Hito del jurado:** crear una cotización en el sitio → en Power BI, **Actualizar** → el tiempo de respuesta cambia.

## Indicadores (mismo cálculo que el panel)

| Indicador | Línea base | Meta |
|---|---|---|
| Tiempo de respuesta (mediana) | 4 h (COT-01) | ≤ 1 h |
| Respuestas automáticas | 0 % | ≥ 60 % |
| Tasa de cierre | 45,8 % (COT-01) | 60 % (`meta_cierre`) |
| Cotizaciones con canal y origen | 76 % (COT-01; en contactos, 83 % según INT-01) | 100 % |
| Recuperadas tras recordatorio | 0 (sin registro) | `meta_recuperadas` en reglas (EJEMPLO 5) |
| Venta cruzada | 0 % (sin registro) | `meta_venta_cruzada` (EJEMPLO 15 %) |
| Conversión por segmento | Taller 48,1 % · Particular 42,9 % | `meta_conversion_taller` / `_particular` (EJEMPLO 55 % / 40 %) |
| ROAS por campaña | por campaña, del expediente | `roas_minimo` = 4 (plan de Marketing; hoy 1,07x); por debajo, alerta a Make |
| Conversión A/B del recordatorio | — | gana la que convierta mejor |

Guardar el archivo como `docs/carsystem.pbix`.
