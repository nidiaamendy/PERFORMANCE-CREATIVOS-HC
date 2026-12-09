# Performance de creativos · Hidalgo Corp

Reporte de Meta Ads, compacto y fácil de leer, para las marcas de Hidalgo Corp.
Hoy tiene **Hidalgo Tours**; Palacio de Sal, Jardines de Uyuni, TIKA, Mallku Cueva y Sueños y Leyendas
aparecen como "próximamente" y se suman agregando su carpeta de datos.

## Cómo se navega

1. **Marca y período** (arriba a la derecha). Cada mes calendario por separado; el mes en curso se marca como tal.
2. **Vista general:** todas las campañas con gasto en el período, con inversión, resultado, costo por resultado, CTR e impresiones.
3. **Detalle de campaña:** al hacer clic en una campaña se ven sus países (con inversión y costo por resultado)
   y las **piezas creativas** en tarjetas: miniatura, estado (Activa / Pausada / Con error),
   salud (Sana / Vigilar / Renovar), métricas clave, días al aire y botón "Ver publicación".

El link guarda la vista: `#marca=hidalgo-tours&mes=2026-11&campana=<id>&pais=PE`.

## Estructura

```
index.html                         La página (sin dependencias externas)
data/marcas.js                     Índice de marcas y períodos
data/<marca>/AAAA-MM.js            Campañas, países y piezas con sus métricas del mes
data/<marca>/piezas.js             Datos de cada pieza: nombre, conjunto, formato, estado, salud, link
data/<marca>/miniaturas.json       Links (temporales) de Meta para descargar las miniaturas
previews/<marca>/<creative_id>.jpg Miniaturas guardadas (las crea GitHub Actions)
.github/workflows/miniaturas.yml   Descarga las miniaturas cuando cambia miniaturas.json
```

## Miniaturas

Meta entrega las imágenes con links que caducan en pocos días. Por eso, cada vez que se sube un
`miniaturas.json` nuevo, el flujo **Descargar miniaturas** (pestaña *Actions*) las baja y las guarda en
`previews/`. Si una miniatura no está, la tarjeta muestra el formato (Video, Imagen o Carrusel) en su lugar.

## Actualización mensual

1. Se generan los archivos del mes nuevo en `data/<marca>/` y se actualiza `piezas.js` y `miniaturas.json`.
2. Si el mes anterior estaba en curso, se regenera con el mes cerrado.
3. En `data/marcas.js` se agrega el período y se cambia `default_period`.
4. Al subir los cambios, GitHub Pages publica el reporte y Actions descarga las miniaturas nuevas.

## Cómo se calcula

- **Costo/res.** = inversión ÷ resultados. El resultado depende del objetivo de la campaña (conversaciones, leads,
  interacciones…). En campañas de alcance se usa el costo por 1.000 personas alcanzadas.
- **CTR enlace** = clics en el enlace ÷ impresiones.
- **Frec. 7 d** = frecuencia de los últimos 7 días (solo piezas activas).
- **Salud** (solo piezas activas, últimos 7 días):
  - *Vigilar*: 60+ días al aire, frecuencia 2–3, costo/res. 25%+ sobre el promedio de la campaña, o sin resultados.
  - *Renovar*: 90+ días al aire, frecuencia 3+, costo/res. 50%+ sobre el promedio, o sin resultados con más de Bs 80.
  - *Sana*: ninguna de las anteriores.
- Las tarjetas muestran anuncios con al menos Bs 10 de inversión; los totales de campaña y país incluyen todo el gasto.
