"""Descarga las miniaturas listadas en data/<marca>/miniaturas.json.

Cada archivo tiene la forma {"brand": "...", "images": {"<creative_id>": "<url>"}}.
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
    for cid, url in data.get("images", {}).items():
        path = os.path.join(out_dir, f"{cid}.jpg")
        if os.path.exists(path):
            skip += 1
            continue
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            raw = urllib.request.urlopen(req, timeout=30).read()
            img = Image.open(io.BytesIO(raw)).convert("RGB")
            img.thumbnail((MAX, MAX))
            img.save(path, "JPEG", quality=82, optimize=True)
            ok += 1
        except Exception as e:  # link caducado o imagen no disponible
            print(f"No se pudo descargar {brand}/{cid}: {e}")
            fail += 1
print(f"Descargadas: {ok} · ya existían: {skip} · fallidas: {fail}")
