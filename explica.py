"""12.124: explicar un tema con imágenes, por partes, y recorrerlo hablando. Lógica pura.

Idea tomada de ITACHI (MIT), escrita de nuevo. El texto es de Wikipedia en español (CC BY-SA) y las fotos de Wikimedia
Commons con licencia libre, cada una con su autor. La IA no escribe nada aquí: si algo falta, no se rellena.
"""
import html
import re
import unicodedata
import urllib.parse

API = "https://es.wikipedia.org/w/api.php?format=json&formatversion=2&action=query"
_ABURRE = re.compile(r"^(?:v[eé]ase tambi[eé]n|referencias|notas|enlaces externos|bibliograf[ií]a|fuentes|lecturas? (?:adicional|recomendada)s?|galer[ií]a|"
                     r"filmograf[ií]a|discograf[ií]a|citas|premios.*|en la cultura popular)$", re.I)
_LIBRE = re.compile(r"^(?:cc|public domain|dominio p[uú]blico|pd|gfdl|fal|copyrighted free use|attribution)", re.I)


def norm(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return re.sub(r"[^a-z0-9ñ]+", " ", "".join(c for c in t if unicodedata.category(c) != "Mn")).strip()


def url_titulo(tema):
    """Primero el artículo que se llama así: la búsqueda a veces trae otro parecido (12.125)."""
    t = re.sub(r"^(?:el|la|los|las|un|una)\s+", "", tema.strip(), flags=re.I)
    return (API + "&redirects=1&titles=" + urllib.parse.quote(t, safe="") +
            "&prop=extracts%7Cinfo%7Cpageprops&ppprop=disambiguation&inprop=url&explaintext=1&exsectionformat=wiki&exlimit=1")


def url_texto(tema):
    return (API + "&redirects=1&generator=search&gsrlimit=1&gsrsearch=" + urllib.parse.quote(tema) +
            "&prop=extracts%7Cinfo&inprop=url&explaintext=1&exsectionformat=wiki&exlimit=1")


def url_fotos(titulo):
    return (API + "&titles=" + urllib.parse.quote(titulo) + "&generator=images&gimlimit=40&prop=imageinfo&iiprop=url%7Cmime%7Csize%7Cextmetadata&iiurlwidth=900"
            "&iiextmetadatafilter=LicenseShortName%7CArtist%7CImageDescription")


def frases(texto, n=2, maximo=330):
    """Frases completas del comienzo, hasta el tope (sin cortar una a la mitad)."""
    t = re.sub(r"\s+", " ", texto).strip()
    out = ""
    for f in re.findall(r".+?[.!?…](?=\s+[A-ZÁÉÍÓÚÑ¿¡«\"0-9]|$)", t)[:n]:
        if out and len(out) + len(f) > maximo:
            break
        out = (out + " " + f.strip()).strip()
    return out if out and len(out) <= maximo * 1.6 else ""


def partes(extracto, max_partes=6, max_tarjetas=4):
    """El artículo en pestañas: [{"nombre", "tarjetas": [{"titulo", "texto"}]}]."""
    trozos = re.split(r"^(={2,4})\s*(.+?)\s*\1\s*$", extracto, flags=re.M)
    intro = [f for f in (frases(p) for p in trozos[0].split("\n") if len(p) > 60) if f][:max_tarjetas]
    out = [{"nombre": "Lo principal", "tarjetas": [{"titulo": "", "texto": x} for x in intro]}] if intro else []
    secc, cur = [], None
    for i in range(1, len(trozos) - 2, 3):
        nivel, nombre, cuerpo = len(trozos[i]), trozos[i + 1].strip(), trozos[i + 2]
        ps = [f for f in (frases(p) for p in cuerpo.split("\n") if len(p) > 60) if f]
        if nivel == 2:
            cur = None
            if _ABURRE.match(nombre):
                continue
            cur = {"nombre": nombre, "tarjetas": [{"titulo": "", "texto": x} for x in ps[:max_tarjetas]], "peso": len(cuerpo), "n": len(secc)}
            secc.append(cur)
        elif cur is not None and ps:
            cur["peso"] += len(cuerpo)
            cur.setdefault("sub", []).append({"titulo": nombre, "texto": ps[0]})
    for s in secc:
        if s.get("sub"):
            s["tarjetas"] = (s["tarjetas"][:1] + s["sub"])[:max_tarjetas]
    secc = [s for s in secc if s["tarjetas"]]
    for s in sorted(sorted(secc, key=lambda s: -s["peso"])[:max_partes - 1], key=lambda s: s["n"]):
        out.append({"nombre": s["nombre"][:60], "tarjetas": s["tarjetas"]})
    return out


def _plano(h):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", str(h or "")))).strip()


def fotos(paginas, partes_, titulo, limite=8):
    """Las fotos con licencia libre, cada una con la parte que ilustra: [{"url", "pie", "autor", "licencia", "pagina", "parte"}]."""
    tema = {w[:6] for w in norm(titulo).split() if len(w) > 3}
    voc = [{w[:6] for w in norm(p["nombre"] + " " + " ".join(c["titulo"] + " " + c["texto"] for c in p["tarjetas"])).split() if len(w) > 4} for p in partes_]
    cand = []
    for p in paginas or []:
        ii = (p.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata") or {}
        lic = _plano((md.get("LicenseShortName") or {}).get("value"))
        name = re.sub(r"\.\w{3,4}$", "", str(p.get("title", "")).split(":", 1)[-1]).replace("_", " ")
        url = ii.get("thumburl") or ii.get("url") or ""
        if (not _LIBRE.match(lic) or ii.get("mime") not in ("image/jpeg", "image/png", "image/svg+xml") or int(ii.get("width") or 0) < 300 or
                re.search(r"\blogo\b|icon|\bicono\b|flag of|bandera|disambig|edit|question|commons|wiki|portal|star|nuvola|crystal", name, re.I) or
                not re.match(r"^https://(?:upload|thumb)\.wikimedia\.org/", url) or int(ii.get("height") or 1) * 5 < int(ii.get("width") or 0)):
            continue
        pie = _plano((md.get("ImageDescription") or {}).get("value"))[:160]
        ws = {w[:6] for w in norm(name + " " + pie).split() if len(w) > 3}
        sc = [len(ws & v) for v in voc] or [0]
        best = max(range(len(sc)), key=lambda k: (sc[k], -k))
        cand.append((len(ws & tema) * 3 + sc[best] + (1 if ii["mime"] == "image/jpeg" else 0), {
            "url": url, "pie": pie or name, "autor": _plano((md.get("Artist") or {}).get("value"))[:80] or "autor en Commons", "licencia": lic,
            "pagina": ii.get("descriptionurl") or "", "parte": best}))
    cand.sort(key=lambda t: -t[0])
    return [c for s, c in cand if s > 0][:limite]


def armar(d):
    """La respuesta de url_texto → {"titulo", "url", "partes"} o None."""
    ps = ((d or {}).get("query") or {}).get("pages") or []
    if not ps or not ps[0].get("extract") or "disambiguation" in (ps[0].get("pageprops") or {}):
        return None
    p = partes(ps[0]["extract"])
    return {"titulo": ps[0]["title"], "url": ps[0].get("fullurl") or "", "partes": p, "fotos": []} if p else None


def pasos(g):
    return [(i, j) for i, p in enumerate(g["partes"]) for j in range(len(p["tarjetas"]))]


def decir(g, i, j):
    """Lo que se dice en cada parada."""
    p, c = g["partes"][i], g["partes"][i]["tarjetas"][j]
    pre = (p["nombre"] + ". " if j == 0 and i else "") + (c["titulo"] + ". " if c["titulo"] else "")
    return pre + c["texto"]
