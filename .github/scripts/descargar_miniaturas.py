"""Descarga las miniaturas listadas en data/<marca>/miniaturas.json.

Cada archivo tiene la forma {"brand": "...", "images": {"<creative_id>": "<url>" o ["<url>", "<respaldo>"]}}.
Con una lista se prueba cada link en orden hasta que uno funcione.
Las imágenes se guardan en previews/<marca>/<creative_id>.jpg (máx. 400 px).
Si una miniatura ya existe no se vuelve a descargar.
"""
import glob
import io
import json
import os
import urllib.request

from PIL import Image

MAX = 400
ok = fail = skip = 0
for manifest in glob.glob("data/*/miniaturas.json"):
    data = json.load(open(manifest, encoding="utf-8"))
    brand = data["brand"]
    out_dir = os.path.join("previews", brand)
    os.makedirs(out_dir, exist_ok=True)
    for cid, urls in data.get("images", {}).items():
        path = os.path.join(out_dir, f"{cid}.jpg")
        if os.path.exists(path):
            skip += 1
            continue
        error = None
        for url in ([urls] if isinstance(urls, str) else urls):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                raw = urllib.request.urlopen(req, timeout=30).read()
                img = Image.open(io.BytesIO(raw)).convert("RGB")
                img.thumbnail((MAX, MAX))
                img.save(path, "JPEG", quality=82, optimize=True)
                ok += 1
                error = None
                break
            except Exception as e:  # link caducado o imagen no disponible
                error = e
        if error is not None:
            print(f"No se pudo descargar {brand}/{cid}: {error}")
            fail += 1
print(f"Descargadas: {ok} · ya existían: {skip} · fallidas: {fail}")
