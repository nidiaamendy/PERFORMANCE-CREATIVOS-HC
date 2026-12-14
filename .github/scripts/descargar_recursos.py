"""Descarga los recursos de marca (gráficos complementarios y logos) de los manuales.

Lee assets/marcas/recursos.json ({"<marca>": {"<archivo>": "<url>"}}) y guarda cada
archivo en assets/marcas/<marca>/<archivo>. Los que ya existen no se vuelven a bajar.
"""
import json, os, urllib.request

cfg = json.load(open("assets/marcas/recursos.json", encoding="utf-8"))
ok = fail = skip = 0
for marca, files in cfg.items():
    os.makedirs(f"assets/marcas/{marca}", exist_ok=True)
    for name, url in files.items():
        path = f"assets/marcas/{marca}/{name}"
        if os.path.exists(path):
            skip += 1
            continue
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            data = urllib.request.urlopen(req, timeout=60).read()
            open(path, "wb").write(data)
            ok += 1
        except Exception as e:
            print(f"No se pudo descargar {marca}/{name}: {e}")
            fail += 1
print(f"Descargados: {ok} · ya existían: {skip} · fallidos: {fail}")
