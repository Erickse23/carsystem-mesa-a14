# Evidencias

Capturas tomadas el 4 de diciembre de 2026 sobre el sistema publicado. Los datos personales (correos, fotos de perfil, códigos de respaldo) están tapados porque el repositorio es público.

## Seguridad: verificación en dos pasos
| Servicio | Para qué se usa | Captura |
|---|---|---|
| GitHub | Código del proyecto | [2fa-github.png](2fa-github.png) |
| Render | Sitio publicado y claves secretas | [2fa-render.png](2fa-render.png) |
| Google | Cuenta que envía los correos de Make | [2fa-google.png](2fa-google.png) |
| Make | Escenario de correos | [2fa-make.png](2fa-make.png) |

## Automatización (Make)
- [make-escenario.png](make-escenario.png): escenario activo con las dos rutas (Clientes y Equipo, cada una con Gmail) y el historial del 4 de diciembre: ejecuciones exitosas de 2 operaciones (webhook → correo enviado).
- [make-ejecucion.png](make-ejecucion.png): detalle de la ejecución del 4 de diciembre, 22:59. El router manda el aviso por la ruta Equipo (filtro cumplido, 1) y no por Clientes (0); el Gmail del equipo envía el correo en 1,1 s.
- [correo-cotizacion.png](correo-cotizacion.png): correo «Tu cotización COT-1004 está lista» que llegó al cliente por la ruta Clientes de Make (foto de perfil tapada).

## Asistente de IA (Gemini)
- [panel-gemini.png](panel-gemini.png): cotización de 50 baterías con 7 en bodega y el mensaje «Es muy muy urgente, lo necesito Hoy». El panel la marca con urgencia alta y muestra el «Borrador de Gemini»: ofrece las 7 disponibles y el resto en unos 10 días, sin escribir precios. El celular sale enmascarado.

## Tablero (Power BI)
- [powerbi-datos.jpg](powerbi-datos.jpg): tablero de Javier Campuzano actualizado desde la API el 4 de diciembre a las 23:19, después de crear cotizaciones en la página. El tiempo de respuesta pasó de 4 h (línea base) a 0 h con las respuestas automáticas (75 %, meta 60 %) y el 100 % de las cotizaciones tienen canal y origen.

## Pruebas
- [prueba-urgencia-gemini.md](prueba-urgencia-gemini.md): 10 mensajes de urgencia con Gemini real, 9 de 10 aciertos; el error («sin afán» → alta) quedó corregido con su prueba.
- [pruebas-automaticas.md](pruebas-automaticas.md): resultado de las pruebas automáticas.
