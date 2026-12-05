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

## Pruebas
- [pruebas-automaticas.md](pruebas-automaticas.md): resultado de las pruebas automáticas.

## Pendientes de captura
- Correo recibido (cotización, confirmación al cliente o resumen de alertas).
- Panel del asesor con un «Borrador de Gemini».
- Power BI con datos después de crear una cotización en la página.
