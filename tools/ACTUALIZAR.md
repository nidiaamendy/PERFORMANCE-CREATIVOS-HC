# Actualización diaria de datos

Procedimiento que sigue la tarea programada cada día a las 00:00 (America/Managua).
Actualiza los datos hasta **ayer** (el día que acaba de cerrar). No toca el diseño (`index.html`).

Marcas activas en el reporte (hacer los pasos 1 a 3 **para cada una**, una después de otra):

| `--marca` | Cuenta de Meta Ads | `ad_account_id` |
|---|---|---|
| `hidalgo-tours` | HIDALGO TOURS BM | 892497585448594 |
| `palacio-de-sal` | PALACIO DE SAL BM | 749657223880964 |
| `jardines-de-uyuni` | JARDINES DE UYUNI BM | 191158017414931 |
| `tika` | TIKA BM | 1336307253755603 |
| `suenos-y-leyendas` | SUEÑOS Y LEYENDAS BOLIVIA | 1257437926163453 |

La lista completa de marcas está en `MARCAS` dentro de `tools/actualizar.py`; una marca entra al reporte
la primera vez que se construye (se crea `tools/estado/<marca>/`).
Estado acumulado: `tools/estado/<marca>/*.json`. Script: `tools/actualizar.py --marca <marca> ...`.

## 0. Fechas

- `HOY` = fecha actual en America/Managua. `AYER` = HOY − 1 día.
- `DESDE` = primer día del mes de AYER. Si AYER es día 1, 2 o 3 del mes, usar el primer día del **mes anterior**
  (así se cierra bien el mes que acaba de terminar).
- `SEMANA` = de AYER − 6 días a AYER.

## 1. Pedir datos a Meta Ads

En todas las llamadas usar `include_additional_context: false`. Si la respuesta trae `pagination.next_cursor`,
volver a llamar con ese `cursor` (mismos parámetros) hasta que no haya más páginas.

Guardar **cada respuesta** como archivo en `tools/entrada/<marca>/` (carpeta temporal, no se sube):
si la herramienta guardó la salida en un archivo, usar esa ruta; si la respuesta vino en el chat,
copiar el JSON exacto a un archivo con la herramienta Write.

| Archivo | Herramienta y parámetros |
|---|---|
| `campanas*.json` | `ads_get_ad_entities`, level `campaign`, filtering `amount_spent GREATER_THAN 0`, breakdowns `["country"]`, time_range `{since: DESDE, until: AYER}`, time_increment `"monthly"`, limit 500, fields `name, objective, effective_status, amount_spent, results, impressions, reach, link_click, frequency, ctr, cpm, cpc, clicks, cost_per_result` |
| `anuncios*.json` | `ads_get_ad_entities`, level `ad`, mismos filtro, breakdowns, time_range y time_increment, limit 500 (las páginas pueden venir pequeñas: seguir el cursor hasta el final), fields `name, campaign_id, campaign_name, adset_name, creative_id, effective_status, created_time, amount_spent, results, impressions, reach, link_click, frequency, ctr, cpm, cpc, clicks, cost_per_result` |
| `semana*.json` | `ads_get_ad_entities`, level `ad`, filtering `effective_status IN [ACTIVE, WITH_ISSUES]`, breakdowns `["country"]`, time_range `SEMANA`, limit 500, fields `name, creative_id, effective_status, amount_spent, results, impressions, reach, frequency, link_click, ctr, cpm, cpc, clicks, cost_per_result` |
| `activos*.json` | `ads_get_ad_entities`, level `ad`, filtering `effective_status IN [ACTIVE, WITH_ISSUES, DISAPPROVED]`, date_preset `maximum`, limit 500, reporting_purpose `["entity_lookup"]`, fields `name, campaign_id, campaign_name, adset_name, creative_id, effective_status, created_time, amount_spent, impressions, reach, clicks, ctr, cpm, frequency` |

## 2. Importar

```
python3 tools/actualizar.py --marca <marca> importar --activos tools/entrada/<marca>/activos*.json
python3 tools/actualizar.py --marca <marca> importar --campanas tools/entrada/<marca>/campanas*.json \
  --anuncios tools/entrada/<marca>/anuncios*.json --semana tools/entrada/<marca>/semana*.json
python3 tools/actualizar.py --marca <marca> faltantes
```

`faltantes` lista creativos, videos e imágenes que todavía no están en el estado:

- **creativos** → `ads_get_creatives` con `creative_ids` (máx. 100 por llamada), fields
  `id, object_type, video_id, thumbnail_url, effective_object_story_id, child_attachments, asset_feed_spec, object_story_spec`.
  Guardar en `tools/entrada/<marca>/creativos*.json` e importar con `--creativos`. Volver a correr `faltantes`.
- **videos** → `ads_get_ad_videos` con `video_ids` (máx. 100). Guardar e importar con `--videos`.
- **imagenes** → `ads_get_ad_images` con `hashes`. Guardar e importar con `--imagenes`.

Algunos videos antiguos ya no los devuelve Meta: si después de pedirlos siguen en la lista, ignorarlos
(la tarjeta usa la miniatura pequeña del creativo).

## 3. Construir y revisar

```
python3 tools/actualizar.py --marca <marca> construir --hoy HOY
```

El script imprime los totales del mes actual: inversión de campañas vs. de anuncios y % cubierto.
Importante: importar primero `--activos` (trae nombre, conjunto y fecha de creación de cada anuncio) y después el resto.

**No subir** si la inversión de campañas del mes es 0, si el % cubierto es menor a 90 %, o si algún paso falló;
en ese caso avisar qué pasó.

## 4. Subir

```
git add data tools/estado .github tools/actualizar.py tools/ACTUALIZAR.md
git commit -m "Datos actualizados al <AYER>"
git push
```

Al subir, GitHub Pages publica el reporte y el flujo **Descargar miniaturas** baja las imágenes nuevas.
No subir `tools/entrada/<marca>/`.
