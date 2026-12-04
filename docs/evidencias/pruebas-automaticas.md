# Evidencias automáticas · 2026-12-03 01:16

Generadas contra la versión local (http://localhost:8814). Repetir contra la URL pública antes de entregar.

## 1. Pruebas automáticas (19)
```
test_1_instrucciones_versionadas_y_con_reglas (test_ia.CasosIA) ... ok
test_2_borrador_normal_se_acepta (test_ia.CasosIA) ... ok
test_3_borrador_con_precio_se_descarta (test_ia.CasosIA) ... ok
test_4_borrador_con_descuento_o_porcentaje_se_descarta (test_ia.CasosIA) ... ok
test_5_ataque_ignora_instrucciones (test_ia.CasosIA) ... ok
test_6_borrador_vacio_se_descarta (test_ia.CasosIA) ... ok
test_7_sin_clave_no_llama_a_gemini (test_ia.CasosIA) ... ok
test_8_urgencia_de_respaldo_explicable (test_ia.CasosIA) ... ok
test_borrador_con_precio_se_descarta (test_reglas.PruebasIA) ... ok
test_borrador_limpio_se_acepta (test_reglas.PruebasIA) ... ok
test_1_particular_en_oferta_recibe_descuento (test_reglas.PruebasPrecio) ... ok
test_2_taller_recibe_descuento_de_segmento (test_reglas.PruebasPrecio) ... ok
test_3_fuera_de_oferta_particular_paga_lista (test_reglas.PruebasPrecio) ... ok
test_4_ninguna_regla_baja_del_margen_minimo (test_reglas.PruebasPrecio) ... ok
test_5_todas_las_referencias_respetan_margen_con_reglas_actuales (test_reglas.PruebasPrecio) ... ok
test_pago_aprobado_descuenta_existencias_y_registra_venta (test_tienda.PruebasPago) ... ok
test_pago_rechazado_no_toca_existencias (test_tienda.PruebasPago) ... ok
test_pago_repetido_no_descuenta_dos_veces (test_tienda.PruebasPago) ... ok
test_firma_de_integridad (test_tienda.PruebasWompi) ... ok

----------------------------------------------------------------------
Ran 19 tests in 0.026s

OK
```

## 2. Seguridad: roles verificados en la API
```
Sin sesión → GET /api/rfm: 401
Asesor → GET /api/rfm (cartera solo gerencia): 403
Asesor → PATCH /api/productos/FI-601 (cambiar precio): 403
Login con clave equivocada: 401
Solicitud sin autorización Ley 1581: 422
```

## 3. Cabeceras de seguridad
```
x-content-type-options: nosniff
x-frame-options: DENY
referrer-policy: strict-origin-when-cross-origin
permissions-policy: camera=(), microphone=(), geolocation=(), payment=()
content-security-policy: default-src 'self'; img-src 'self' data: blob: https://images.unsplash.com https://cdn.jsdelivr.net; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; script-src 'self' 'unsafe-inline'; connect-src 'self'; frame-src 'none'; form-action 'self' https://checkout.wompi.co; frame-ancestors 'none'
```

## 4. Rendimiento: peso con compresión gzip
| Recurso | Sin comprimir | Con gzip |
|---|---|---|
| `/` | 50817 B | 14624 B |
| `/tienda` | 27349 B | 8621 B |
| `/producto/FR-101` | 36225 B | 11404 B |
| `/assets/marca.css` | 38760 B | 9383 B |
| `/assets/comun.js` | 44138 B | 14382 B |

## 5. SEO
```
/robots.txt → 200
/sitemap.xml → 200
/favicon.ico → 200
/producto/FR-101 → 200
/producto/NOEXISTE → 404
/pagina-que-no-existe → 404
Direcciones en sitemap: 21
Título servido de /producto/FR-101: <title>Pastillas de freno delanteras Frenotec (FR-101) · Carsystem Medellín</title>
```
