#!/usr/bin/env python3
"""Actualiza los datos del reporte a partir de exportaciones de Meta Ads.

Uso (desde la raíz del repositorio):

  python3 tools/actualizar.py --marca MARCA importar --campanas F [F ...] --anuncios F [F ...] \
      --semana F [F ...] --activos F [F ...]
  python3 tools/actualizar.py --marca MARCA faltantes            # creativos / videos / imágenes que hay que pedir a Meta
  python3 tools/actualizar.py --marca MARCA importar --creativos F [...] --videos F [...] --imagenes F [...]
  python3 tools/actualizar.py --marca MARCA construir --hoy AAAA-MM-DD

Cada archivo F puede ser la salida tal cual de una herramienta de Meta Ads
(JSON con "ad_entities", "ad_creatives", "ad_videos" o "ad_images", o la lista
[{"type":"text","text":"..."}] en la que a veces viene envuelta).
Ver tools/ACTUALIZAR.md para el procedimiento completo.
"""
import argparse, collections, datetime, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EST_BASE = os.path.join(ROOT, "tools", "estado")
EST = BR = None  # se fijan con --marca

# Marcas del reporte, en el orden del selector. "cuenta" = ad account de Meta Ads.
MARCAS = [
    dict(key="hidalgo-tours", name="Hidalgo Tours", account="HIDALGO TOURS BM", account_id="892497585448594"),
    dict(key="palacio-de-sal", name="Palacio de Sal", account="PALACIO DE SAL BM", account_id="749657223880964"),
    dict(key="jardines-de-uyuni", name="Jardines de Uyuni", account="JARDINES DE UYUNI BM", account_id="191158017414931"),
    dict(key="tika", name="TIKA", account="TIKA BM", account_id="1336307253755603"),
    dict(key="mallku-cueva", name="Mallku Cueva", account="MALLKU CUEVA", account_id="648317431010924"),
    dict(key="suenos-y-leyendas", name="Sueños y Leyendas", account="SUEÑOS Y LEYENDAS BOLIVIA", account_id="1257437926163453"),
]
MES = ["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"]

def jload(name, default):
    p = os.path.join(EST, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default
def jsave(name, obj):
    json.dump(obj, open(os.path.join(EST, name), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

def leer(path):
    """Devuelve la lista de registros de una salida de herramienta de Meta."""
    raw = json.load(open(path, encoding="utf-8"))
    if isinstance(raw, list) and raw and isinstance(raw[0], dict) and "text" in raw[0]:
        raw = json.loads(raw[0]["text"])
    if isinstance(raw, list):
        return raw
    for k in ("ad_entities", "ad_creatives", "ad_videos", "ad_images"):
        if k in raw:
            v = raw[k]
            return json.loads(v) if isinstance(v, str) else v
    raise SystemExit(f"No reconozco el formato de {path}")

def resval(r):
    v = (r.get("results") or {}).get("values") or [{}]
    try: return float(v[0].get("value", 0) or 0)
    except (TypeError, ValueError): return 0.0
def num(x, f=float):
    try: return f(x or 0)
    except (TypeError, ValueError): return f(0)
def spend(r):
    return num((r.get("amount_spent") or {}).get("value"))

# ---------------------------------------------------------------- importar
def importar(a):
    campanas = jload("campanas_mes.json", []); meta = jload("campanas_meta.json", {})
    anuncios = {x["id"]: x for x in jload("anuncios.json", [])}
    filas = jload("anuncios_mes.json", [])
    cre = jload("creativos.json", {}); medios = jload("medios.json", {"videos": {}, "images": {}})

    if a.campanas:
        rows = [r for f in a.campanas for r in leer(f)]
        meses = {r["date_start"][:7] for r in rows if r.get("date_start")}
        if not meses: raise SystemExit("Los datos de campañas deben pedirse con time_increment mensual (traen date_start).")
        campanas = [c for c in campanas if c["month"] not in meses]
        for r in rows:
            if r.get("country") in (None, "null", "unknown") or "id" not in r: continue
            campanas.append(dict(cid=r["id"], name=r.get("name"), month=r["date_start"][:7], country=r["country"],
                spend=spend(r), res=resval(r), indicator=(r.get("results") or {}).get("indicator"),
                imp=num(r.get("impressions"), int), reach=num(r.get("reach"), int), clicks=num(r.get("link_click"), int)))
            m = meta.setdefault(r["id"], {})
            if r.get("objective"): m["objective"] = r["objective"]
            if r.get("effective_status"): m["status"] = r["effective_status"]
        print(f"Campañas: meses reemplazados {sorted(meses)}")

    if a.anuncios:
        rows = [r for f in a.anuncios for r in leer(f)]
        meses = {r["date_start"][:7] for r in rows if r.get("date_start")}
        if not meses: raise SystemExit("Los datos de anuncios deben pedirse con time_increment mensual (traen date_start).")
        filas = [x for x in filas if x["month"] not in meses]
        nuevos = 0
        for r in rows:
            if "id" not in r or r.get("country") in (None, "null", "unknown"): continue
            filas.append(dict(month=r["date_start"][:7], ad_id=r["id"], ad=r.get("name"), creative_id=r.get("creative_id"),
                country=r["country"], spend=spend(r), res=resval(r), indicator=(r.get("results") or {}).get("indicator"),
                imp=num(r.get("impressions"), int), reach=num(r.get("reach"), int), clicks=num(r.get("link_click"), int)))
            if r["id"] not in anuncios:
                nuevos += 1
                anuncios[r["id"]] = {k: r.get(k) for k in ("id","name","campaign_id","campaign_name","adset_name","creative_id","effective_status","created_time")}
        print(f"Anuncios: meses reemplazados {sorted(meses)}; anuncios nuevos {nuevos}")

    if a.activos:
        act = {r["id"]: r for f in a.activos for r in leer(f) if "id" in r}
        cambios = 0
        for aid, r in act.items():
            if aid not in anuncios:
                anuncios[aid] = {k: r.get(k) for k in ("id","name","campaign_id","campaign_name","adset_name","creative_id","effective_status","created_time")}
        for x in anuncios.values():
            nuevo = act[x["id"]]["effective_status"] if x["id"] in act else ("PAUSED" if x.get("effective_status") in ("ACTIVE","WITH_ISSUES","DISAPPROVED") else x.get("effective_status"))
            if nuevo != x.get("effective_status"): x["effective_status"] = nuevo; cambios += 1
        print(f"Estados actualizados: {cambios} cambios")

    if a.semana:
        sem = []
        for f in a.semana:
            for r in leer(f):
                if "id" not in r: continue
                sem.append(dict(id=r["id"], country=r.get("country"), spend=spend(r), res=resval(r),
                                imp=num(r.get("impressions"), int), reach=num(r.get("reach"), int)))
        jsave("semana.json", sem); print(f"Última semana: {len(sem)} filas")

    if a.creativos:
        for f in a.creativos:
            for c in leer(f):
                afs = c.get("asset_feed_spec") or {}; oss = c.get("object_story_spec") or {}
                ld = oss.get("link_data") or {}
                if ld.get("child_attachments") or c.get("child_attachments"): fmt, dyn = "Carrusel", False
                elif afs: fmt, dyn = ("Video" if afs.get("videos") else "Imagen"), True
                elif oss.get("video_data") or c.get("object_type") == "VIDEO": fmt, dyn = "Video", False
                else: fmt, dyn = "Imagen", False
                v = h = None
                if afs.get("videos"): v = afs["videos"][0].get("video_id")
                elif afs.get("images"): h = afs["images"][0].get("hash")
                elif oss.get("video_data"): v = oss["video_data"].get("video_id")
                elif ld.get("image_hash"): h = ld["image_hash"]
                elif ld.get("child_attachments"):
                    ch = ld["child_attachments"][0]; v = ch.get("video_id"); h = None if v else ch.get("image_hash")
                elif c.get("video_id"): v = c["video_id"]
                img = (oss.get("video_data") or {}).get("image_url")
                cre[c["id"]] = dict(format=fmt, dynamic=dyn, story=c.get("effective_object_story_id"), video=v, hash=h, thumb64=c.get("thumbnail_url"))
                if img: cre[c["id"]]["img"] = img
        print(f"Creativos: {len(cre)}")
    for f in (a.videos or []):
        for x in leer(f): medios["videos"][x["id"]] = x.get("picture")
    for f in (a.imagenes or []):
        for x in leer(f): medios["images"][x["hash"]] = x.get("url")

    jsave("campanas_mes.json", campanas); jsave("campanas_meta.json", meta)
    jsave("anuncios.json", list(anuncios.values())); jsave("anuncios_mes.json", filas)
    jsave("creativos.json", cre); jsave("medios.json", medios)

def faltantes(_a):
    filas = jload("anuncios_mes.json", []); cre = jload("creativos.json", {}); medios = jload("medios.json", {"videos": {}, "images": {}})
    anuncios = jload("anuncios.json", [])
    usados = {x["creative_id"] for x in filas if x.get("creative_id")} | {x["creative_id"] for x in anuncios if x.get("creative_id") and x.get("effective_status") == "ACTIVE"}
    falta_c = sorted(c for c in usados if c not in cre)
    falta_v = sorted({c["video"] for c in cre.values() if c.get("video") and not c.get("img") and c["video"] not in medios["videos"]})
    falta_i = sorted({c["hash"] for c in cre.values() if c.get("hash") and c["hash"] not in medios["images"]})
    print(json.dumps({"creativos": falta_c, "videos": falta_v, "imagenes": falta_i}, indent=1))

# ---------------------------------------------------------------- construir
IND = {"actions:onsite_conversion.messaging_conversation_started_7d": ("conv", "Conversaciones"), "actions:leadgen.other": ("lead", "Leads"),
       "actions:lead": ("lead", "Leads"), "reach": ("reach", "Alcance"), "actions:post_engagement": ("eng", "Interacciones"),
       "actions:link_click": ("click", "Clics"), "actions:omni_landing_page_view": ("lpv", "Visitas a la web")}
OBJ = {"OUTCOME_LEADS": "Clientes potenciales", "OUTCOME_SALES": "Ventas", "OUTCOME_AWARENESS": "Reconocimiento",
       "OUTCOME_ENGAGEMENT": "Interacción", "OUTCOME_TRAFFIC": "Tráfico"}
def rtype(ind): return IND.get(ind, ("none", "Resultados"))
def short(n): return re.sub(r"^HC_([A-Z]{2,4}_)?", "", n or "")

def construir(a):
    hoy = datetime.date.fromisoformat(a.hoy); ayer = hoy - datetime.timedelta(days=1)
    campanas = jload("campanas_mes.json", []); meta = jload("campanas_meta.json", {})
    A = {x["id"]: x for x in jload("anuncios.json", [])}; filas = jload("anuncios_mes.json", [])
    cre = jload("creativos.json", {}); medios = jload("medios.json", {"videos": {}, "images": {}}); sem = jload("semana.json", [])

    cind = collections.defaultdict(collections.Counter)
    for r in campanas: cind[r["cid"]][r["indicator"]] += r["spend"]
    d7 = collections.defaultdict(lambda: collections.defaultdict(float))
    for r in sem:
        for k in ((r["id"], r["country"]), (r["id"], "ALL")):
            x = d7[k]; x["spend"] += r["spend"]; x["res"] += r["res"]; x["imp"] += r["imp"]; x["reach"] += r["reach"]
    ref = collections.defaultdict(lambda: [0.0, 0.0])
    for (aid, cc), x in d7.items():
        if aid in A: k = (A[aid]["campaign_id"], cc); ref[k][0] += x["spend"]; ref[k][1] += x["res"]

    def health(aid, cc):
        ad = A[aid]; st = ad.get("effective_status")
        if st in ("WITH_ISSUES", "DISAPPROVED"): return "error", ["Con problemas de entrega en Meta"]
        if st != "ACTIVE": return "paused", []
        days = (hoy - datetime.date.fromisoformat(ad["created_time"][:10])).days
        x = d7.get((aid, cc)); rs = []; lvl = 0
        freq = x["imp"] / x["reach"] if x and x["reach"] else None
        if days >= 90: lvl = 2; rs.append(f"{days} días al aire")
        elif days >= 60: lvl = 1; rs.append(f"{days} días al aire")
        if freq:
            if freq >= 3: lvl = max(lvl, 2); rs.append(f"Frecuencia 7 d alta ({freq:.1f})".replace(".", ","))
            elif freq >= 2: lvl = max(lvl, 1); rs.append(f"Frecuencia 7 d en aumento ({freq:.1f})".replace(".", ","))
        if x and x["spend"] >= 30:
            s, r = ref[(ad["campaign_id"], cc)]
            if x["res"] == 0: lvl = max(lvl, 1 if x["spend"] < 80 else 2); rs.append("Sin resultados en 7 días")
            elif r > 0:
                ratio = (x["spend"] / x["res"]) / (s / r)
                if ratio >= 1.5: lvl = max(lvl, 2); rs.append(f"Costo/res. {round((ratio-1)*100)}% sobre la campaña")
                elif ratio >= 1.25: lvl = max(lvl, 1); rs.append(f"Costo/res. {round((ratio-1)*100)}% sobre la campaña")
        return ["healthy", "watch", "renew"][lvl], rs

    def thumb_url(cid):
        c = cre.get(cid) or {}
        u = medios["videos"].get(c.get("video")) if c.get("video") else medios["images"].get(c.get("hash")) if c.get("hash") else None
        urls = [x for x in (u, c.get("img"), c.get("thumb64")) if x]
        return (urls[0] if len(urls) == 1 else urls) if urls else None
    def link(cid):
        p = (cre.get(cid) or {}).get("story")
        if p and "_" in p: pg, post = p.split("_", 1); return f"https://www.facebook.com/{pg}/posts/{post}"
        return None

    # piezas: anuncios con >= Bs 10 acumulados
    tot = collections.defaultdict(float)
    for r in filas: tot[r["ad_id"]] += r["spend"]
    pieces = {}
    for aid in sorted({r["ad_id"] for r in filas if tot[r["ad_id"]] >= 10}):
        ad = A.get(aid)
        if not ad or not ad.get("created_time"): continue
        c = cre.get(ad["creative_id"], {})
        countries = sorted({r["country"] for r in filas if r["ad_id"] == aid})
        h = {cc: health(aid, cc) for cc in countries + ["ALL"]}
        last7 = {}
        for cc in countries + ["ALL"]:
            if (aid, cc) in d7:
                x = d7[(aid, cc)]
                last7[cc] = {"spend": round(x["spend"], 2), "res": int(x["res"]), "freq": round(x["imp"] / x["reach"], 2) if x["reach"] else None}
        pieces[aid] = dict(name=ad["name"], campaign_id=ad["campaign_id"], adset=ad.get("adset_name"), status=ad.get("effective_status"),
            created=ad["created_time"][:10], format=c.get("format", "Imagen"), dynamic=c.get("dynamic", False), creative_id=ad["creative_id"],
            thumb=f"previews/{BR}/{ad['creative_id']}.jpg", link=link(ad["creative_id"]),
            health={k: v[0] for k, v in h.items()}, reasons={k: v[1] for k, v in h.items() if v[1]}, last7=last7)

    out = os.path.join(ROOT, "data", BR); os.makedirs(out, exist_ok=True)
    meses = sorted({r["month"] for r in campanas}); periods = []
    for m in meses:
        y, mm = map(int, m.split("-"))
        fin = (datetime.date(y + (mm == 12), mm % 12 + 1, 1) - datetime.timedelta(days=1))
        partial = (ayer.year, ayer.month) == (y, mm) and ayer < fin
        end = ayer if partial else fin
        label = f"{MES[mm-1].capitalize()} {y}" + (f" (al {ayer.day})" if partial else "")
        cs = {}
        for r in campanas:
            if r["month"] != m or r["spend"] <= 0: continue
            c = cs.setdefault(r["cid"], dict(id=r["cid"], name=r["name"], short=short(r["name"]), countries={}))
            c["countries"][r["country"]] = dict(spend=round(r["spend"], 2), res=int(r["res"]), imp=r["imp"], reach=r["reach"], clicks=r["clicks"])
        for cid, c in cs.items():
            t, lab = rtype(cind[cid].most_common(1)[0][0]); c["rtype"] = t; c["rlabel"] = lab
            if t == "none":
                for v in c["countries"].values(): v["res"] = 0
            mt = meta.get(cid, {}); c["objective"] = OBJ.get(mt.get("objective"), mt.get("objective") or "Otro"); c["status"] = mt.get("status", "PAUSED")
        ads = collections.defaultdict(dict)
        for r in filas:
            if r["month"] != m or r["spend"] < 1 or r["ad_id"] not in pieces: continue
            t = rtype(r["indicator"])[0]
            ads[r["ad_id"]][r["country"]] = dict(spend=round(r["spend"], 2), res=int(r["res"]) if t != "none" else 0, imp=r["imp"], reach=r["reach"], clicks=r["clicks"])
        obj = dict(key=m, label=label, start=f"{m}-01", end=end.isoformat(), partial=partial,
                   campaigns=sorted(cs.values(), key=lambda c: -sum(v["spend"] for v in c["countries"].values())), ads=ads)
        open(os.path.join(out, f"{m}.js"), "w", encoding="utf-8").write(
            f"// {NOMBRE} · {label}. Generado desde Meta Ads.\n(window.RPT = window.RPT || {{}})[\"{BR}/{m}\"] = " + json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + ";\n")
        periods.append(dict(key=m, label=label, partial=partial, file=f"data/{BR}/{m}.js"))
    open(os.path.join(out, "piezas.js"), "w", encoding="utf-8").write(
        f"// {NOMBRE} · piezas (estado al {ayer.isoformat()}).\n(window.RPT = window.RPT || {{}})[\"{BR}/piezas\"] = " + json.dumps(pieces, ensure_ascii=False, separators=(",", ":")) + ";\n")
    man = dict(sorted((p["creative_id"], thumb_url(p["creative_id"])) for p in pieces.values() if thumb_url(p["creative_id"])))
    json.dump({"brand": BR, "generated": hoy.isoformat(), "images": man}, open(os.path.join(out, "miniaturas.json"), "w", encoding="utf-8"), indent=0)
    completos = [p["key"] for p in periods if not p["partial"]]
    jsave("indice.json", dict(updated=hoy.isoformat(), periods=list(reversed(periods)),
                              default_period=completos[-1] if completos else periods[-1]["key"]))
    escribir_indice(hoy)
    # control: totales por mes
    for p in periods[-2:]:
        s = sum(r["spend"] for r in campanas if r["month"] == p["key"]); s2 = sum(r["spend"] for r in filas if r["month"] == p["key"])
        print(f"{p['label']}: campañas Bs {s:,.2f} · anuncios Bs {s2:,.2f} ({(s2/s*100 if s else 0):.0f}% cubierto)")
    print(f"Piezas: {len(pieces)} · miniaturas en manifiesto: {len(man)}")

def escribir_indice(hoy):
    brands = []
    for m in MARCAS:
        p = os.path.join(EST_BASE, m["key"], "indice.json")
        if os.path.exists(p):
            ix = json.load(open(p, encoding="utf-8"))
            brands.append(dict(key=m["key"], name=m["name"], account=m["account"], account_id=m["account_id"], currency="BOB",
                               periods=ix["periods"], default_period=ix["default_period"], pieces=f"data/{m['key']}/piezas.js"))
        else:
            brands.append(dict(key=m["key"], name=m["name"], soon=True))
    idx = dict(updated=hoy.isoformat(), default=MARCAS[0]["key"], brands=brands)
    open(os.path.join(ROOT, "data", "marcas.js"), "w", encoding="utf-8").write(
        "// Índice de marcas y períodos del reporte.\nwindow.RPT_INDEX = " + json.dumps(idx, ensure_ascii=False, indent=1) + ";\n")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--marca", required=True, choices=[m["key"] for m in MARCAS])
    sp = ap.add_subparsers(dest="cmd", required=True)
    i = sp.add_parser("importar")
    for k in ("campanas", "anuncios", "semana", "activos", "creativos", "videos", "imagenes"): i.add_argument("--" + k, nargs="+")
    sp.add_parser("faltantes")
    c = sp.add_parser("construir"); c.add_argument("--hoy", required=True)
    a = ap.parse_args()
    BR = a.marca; NOMBRE = next(m["name"] for m in MARCAS if m["key"] == BR)
    EST = os.path.join(EST_BASE, BR); os.makedirs(EST, exist_ok=True)
    {"importar": importar, "faltantes": faltantes, "construir": construir}[a.cmd](a)
