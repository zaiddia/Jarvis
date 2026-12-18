"""12.105 (lógica pura): cine y planes en la ciudad, de una foto a la lista del mercado, y fuentes a la vista.

  · «¿Qué hay en cine hoy?», «¿qué planes hay este fin de semana en Cali?»: se busca en internet, la IA saca SOLO lo que
    dicen los resultados (con fecha, hora y lugar) y Jarvis lo dice y lo muestra en una página con un botón «Agendar».
    No compra boletas.
  · «Mira esta foto de la nevera y agrega lo que falta a la lista del mercado», «pasa los ingredientes de esta receta al
    mercado»: con la foto que la persona subió. Solo arma la lista; no compra nada.
  · Debajo de cada respuesta que usó internet o una cuenta con código, una línea en el chat con las fuentes.
"""
import datetime
import re
import unicodedata

MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre")
DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")


def norm(text):
    t = unicodedata.normalize("NFD", str(text or "").lower())
    return re.sub(r"\s+", " ", "".join(c for c in t if unicodedata.category(c) != "Mn")).strip()


# ──────────────────────────────────────────────── cine y planes
_CINE = re.compile(r"\b(?:(?:que|cuales) (?:peliculas|pelis|estrenos)\b.*\b(?:hay|estan|dan|presentan|pasan|dando|tienen)\b|"
                   r"cartelera(?: de(?:l)? cine)?\b|que (?:hay|dan|pasan|estan dando|presentan) en (?:el |los )?cines?\b|"
                   r"(?:estrenos|peliculas) (?:en|de) (?:cine|cartelera)\b|funciones de cine\b)")
_PLANES = re.compile(r"\b(?:que (?:planes|eventos|conciertos|actividades|cosas) (?:hay|habra|tienen|para hacer)|"
                     r"(?:que|donde) (?:puedo |podemos )?hacer (?:este|el) fin de semana|que hacer (?:hoy|manana|esta noche|"
                     r"este fin de semana|el fin de semana)(?: en [a-z ]+)?$|(?:eventos|conciertos|obras de teatro|ferias|planes) "
                     r"(?:en|de|para) (?:cali|bogota|medellin|barranquilla|cartagena|pereira|palmira|jamundi|la ciudad|"
                     r"(?:este|el) fin de semana|hoy|manana|esta noche)\b|(?:agenda|programacion) cultural (?:de|en) )")
_NOT = re.compile(r"\b(?:mis|mi agenda|calendario|pendientes|tengo|anotado|agendado|modo cine)\b")


def plans_request(t):
    """Texto normalizado → "cine" | "planes" | None."""
    if _NOT.search(t):
        return None
    if _CINE.search(t):
        return "cine"
    if _PLANES.search(t):
        return "planes"
    return None


def short_city(name):
    """«Santiago de Cali, Valle» → «Cali» (las carteleras y los buscadores usan el nombre corto)."""
    c = re.split(r"[,(]", str(name or ""))[0].strip()
    c = re.sub(r"^(?:santiago de|san sebastian de|san jose de|santa fe de)\s+", "", c, flags=re.I).strip()
    c = re.sub(r"\s+(?:d\.?\s*c\.?|distrito capital)$", "", c, flags=re.I).strip()
    return c[:1].upper() + c[1:] if c else "Cali"


def city_in(t, default="Cali"):
    m = re.search(r"\ben (cali|bogota|medellin|barranquilla|cartagena|bucaramanga|pereira|manizales|popayan|pasto|palmira|jamundi|"
                  r"tulua|buga|armenia|ibague|cucuta|santa marta|villavicencio|neiva)\b", t)
    if not m:
        return short_city(default or "Cali")
    c = m.group(1)
    return {"bogota": "Bogotá", "medellin": "Medellín", "popayan": "Popayán", "jamundi": "Jamundí", "tulua": "Tuluá",
            "ibague": "Ibagué", "cucuta": "Cúcuta"}.get(c, c.title())


def date_range(t, today):
    """→ (desde, hasta, cómo se dice)."""
    wd = today.weekday()
    if "manana" in t.split() or re.search(r"\bpara manana\b", t):
        d = today + datetime.timedelta(days=1)
        return d, d, "mañana"
    if re.search(r"\b(?:fin de semana|finde|sabado y domingo)\b", t):
        start = today + datetime.timedelta(days=(4 - wd) % 7) if wd < 4 else today
        end = start + datetime.timedelta(days=(6 - start.weekday()))
        return start, end, "este fin de semana"
    if re.search(r"\b(?:esta semana|en la semana|estos dias)\b", t):
        return today, today + datetime.timedelta(days=6 - wd), "esta semana"
    if re.search(r"\b(?:este mes|en diciembre|en enero|para navidad|en navidad|en la feria)\b", t):
        return today, today + datetime.timedelta(days=21), "en estas semanas"
    return today, today, "hoy"


def spoken_date(d):
    return f"{DIAS[d.weekday()]} {d.day} de {MESES[d.month - 1]}"


def queries(kind, city, start, end, today):
    mes = MESES[start.month - 1]
    if kind == "cine":
        return [f"cartelera cine {city} hoy", f"películas en cartelera {city} {mes} {start.year}"]
    when = "fin de semana" if (end - start).days >= 1 and start.weekday() >= 4 else ""
    return [f"eventos {city} {when} {start.day} de {mes} {start.year}".replace("  ", " "),
            f"conciertos y planes {city} {mes} {start.year}"]


def extract_prompt(kind, city, start, end, results_text):
    rango = (f"del {spoken_date(start)} al {spoken_date(end)}" if end != start else f"el {spoken_date(start)}") + f" de {start.year}"
    que = ("las películas que están en cartelera en los cines" if kind == "cine" else
           "los eventos y planes (conciertos, teatro, ferias, actividades familiares, deporte)")
    return (f"De estos resultados de internet, saca SOLO {que} de {city} para {rango}. No inventes nada que no esté en los "
            "resultados; si un dato no aparece, déjalo vacío. Máximo 12, los más interesantes primero.\n"
            "Responde SOLO un JSON: {\"items\": [{\"titulo\": \"...\", \"tipo\": \"película|concierto|teatro|feria|familiar|deporte|otro\", "
            "\"fecha\": \"AAAA-MM-DD o vacío\", \"hora\": \"HH:MM o vacío\", \"lugar\": \"...\", \"detalle\": \"una frase corta (para "
            "películas: género y clasificación si aparece)\", \"fuente\": \"el sitio de donde salió\"}]}\n\n"
            f"RESULTADOS:\n{results_text[:9000]}")


def parse_items(data, start, end, kind):
    """Valida y ordena lo que dio la IA; descarta lo que tiene fecha fuera del rango."""
    out, seen = [], set()
    for it in (data.get("items") if isinstance(data, dict) else None) or []:
        if not isinstance(it, dict):
            continue
        titulo = str(it.get("titulo") or "").strip()[:120]
        if not titulo or norm(titulo) in seen:
            continue
        fecha = str(it.get("fecha") or "").strip()
        d = None
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", fecha):
            try:
                d = datetime.date.fromisoformat(fecha)
            except ValueError:
                d = None
            if d and not (start <= d <= end + datetime.timedelta(days=0 if kind == "planes" else 30)):
                continue
        hora = str(it.get("hora") or "").strip()
        hora = hora if re.fullmatch(r"\d{1,2}:\d{2}", hora) else ""
        seen.add(norm(titulo))
        out.append({"titulo": titulo, "tipo": str(it.get("tipo") or "").strip()[:20], "fecha": d.isoformat() if d else "",
                    "hora": hora, "lugar": str(it.get("lugar") or "").strip()[:100],
                    "detalle": str(it.get("detalle") or "").strip()[:200], "fuente": str(it.get("fuente") or "").strip()[:60]})
    out.sort(key=lambda x: (x["fecha"] or "9999", x["hora"] or "99"))
    return out[:12]


def _hora_es(h):
    hh, mm = (int(x) for x in h.split(":"))
    part = "de la mañana" if hh < 12 else "de la tarde" if hh < 19 else "de la noche"
    h12 = hh % 12 or 12
    return f"{h12}{':%02d' % mm if mm else ''} {part}"


def say_items(items, kind, city, when):
    if not items:
        return (f"No encontré la cartelera de {city} en internet ahora." if kind == "cine" else
                f"No encontré planes en {city} para {when} en internet. Pruebe con otra fecha o en un rato.")
    if kind == "cine":
        names = [i["titulo"] for i in items[:6]]
        return f"En cartelera en {city}: " + ", ".join(names[:-1]) + (" y " if len(names) > 1 else "") + names[-1] + "."
    parts = []
    for i in items[:5]:
        s = i["titulo"]
        if i["fecha"]:
            s += f", el {spoken_date(datetime.date.fromisoformat(i['fecha']))}"
        if i["hora"]:
            s += f" a las {_hora_es(i['hora'])}"
        if i["lugar"]:
            s += f" en {i['lugar']}"
        parts.append(s)
    more = f" Y {len(items) - 5} más en la página." if len(items) > 5 else ""
    return f"Planes en {city} para {when}: " + "; ".join(parts) + "." + more


def agenda_text(it):
    """Lo que se anota en la agenda de Jarvis (lo entiende notas.parse_when)."""
    s = it["titulo"] + (f" en {it['lugar']}" if it["lugar"] else "")
    if it["fecha"]:
        d = datetime.date.fromisoformat(it["fecha"])
        s += f" el {d.day} de {MESES[d.month - 1]}"
        if it["hora"]:
            s += f" a las {it['hora']}"
    return s


# ──────────────────────────────────────────────── la cartelera, directo de la fuente
# Los buscadores devuelven artículos viejos de «cartelera»; colombia.com publica la de cada ciudad en una página que se
# lee sin navegador (películas en cartelera y las salas con sus horarios).
CINE_HOME = "https://www.colombia.com/cine/cartelera"
CINE_KNOWN = {"cali": "https://www.colombia.com/cine/cali-c5"}
_CITY_LINK = re.compile(r'href="((?:https://www\.colombia\.com)?/cine/([a-z0-9-]+)-c(\d+))"', re.I)
_SALA_LINK = re.compile(r'href="((?:https://www\.colombia\.com)?/cine/([a-z0-9-]+)-s(\d+))"', re.I)


def _abs(url):
    return url if url.startswith("http") else "https://www.colombia.com" + url


def cine_city_links(html):
    """Página general de cartelera → {«cali»: url de la cartelera de Cali, …}."""
    out = {}
    for url, slug, _n in _CITY_LINK.findall(html or ""):
        out.setdefault(norm(slug.replace("-", " ")), _abs(url))
    return out


def cine_city_url(links, city):
    c = norm(short_city(city))
    return links.get(c) or next((u for k, u in links.items() if k.startswith(c + " ") or k == c), "") or CINE_KNOWN.get(c, "")


def sala_links(html, city=""):
    """Las salas con su página de horarios: [(«Cine Colombia Chipichape», url)], sin repetidas."""
    c = norm(short_city(city)).replace(" ", "-") if city else ""
    out, seen = [], set()
    for url, slug, _n in _SALA_LINK.findall(html or ""):
        if slug in seen:
            continue
        seen.add(slug)
        name = re.sub(rf"-{re.escape(c)}$", "", slug) if c else slug
        name = " ".join(w.capitalize() if w not in ("de", "del", "la", "el", "los", "las") else w for w in name.split("-"))
        out.append((name.replace("Cinepolis", "Cinépolis").replace("Vip", "VIP"), _abs(url)))
    return out[:30]


def html_text(raw_html, limit=14000):
    """Todo el texto visible, renglón por renglón (también los títulos cortos, que son los de las películas)."""
    import html as _h
    h = re.sub(r"<(script|style|noscript|svg|iframe|head)\b.*?</\1\s*>", " ", raw_html or "", flags=re.I | re.S)
    h = re.sub(r"<(?:br|/p|/div|/li|/h\d|/tr|/a|/span)\b[^>]*>", "\n", h, flags=re.I)
    lines = []
    for ln in _h.unescape(re.sub(r"<[^>]+>", " ", h)).splitlines():
        ln = re.sub(r"\s+", " ", ln).strip()
        if ln and (not lines or lines[-1] != ln):
            lines.append(ln)
    return "\n".join(lines)[:limit]


# ──────────────────────────────────────────────── de una foto a la lista del mercado
_PHOTO = r"(?:foto|fotico|imagen|receta|nevera|alacena|despensa|refri|refrigerador|lista escrita|papelito)"
_TO_LIST = r"(?:lista del mercado|lista de(?:l)? (?:mercado|compras)|al mercado|el mercado|lista de compras|mercado)"
PHOTO_LIST_RX = re.compile(rf"\b{_PHOTO}\b.*\b{_TO_LIST}\b|\b{_TO_LIST}\b.*\b(?:de|con|desde) (?:esta|esa|la) {_PHOTO}\b")


def photo_prompt():
    return ("Mira esta foto. Puede ser (a) una nevera, alacena o despensa, (b) una receta o lista de ingredientes, o (c) una lista "
            "de compras escrita a mano. Arma la lista del mercado:\n"
            "  (a) lo básico de una casa colombiana que se ve que FALTA o está casi vacío (no lo que hay de sobra); solo lo que se "
            "note claramente, máximo 12;\n  (b) todos los ingredientes de la receta, con cantidad si aparece;\n"
            "  (c) lo que dice la lista, tal cual.\n"
            "Nombres cortos en español de Colombia (por ejemplo «leche», «huevos», «arroz», «2 libras de papa»). "
            "Responde SOLO un JSON: {\"tipo\": \"despensa|receta|lista|otro\", \"que_es\": \"frase corta (p. ej. «receta de sancocho»)\", "
            "\"items\": [\"...\"]}")


def parse_photo(data):
    """→ (tipo, qué es, [cosas]) limpias, sin repetidas, máximo 25."""
    if not isinstance(data, dict):
        return "otro", "", []
    tipo = norm(data.get("tipo") or "otro")
    tipo = tipo if tipo in ("despensa", "receta", "lista") else "otro"
    out, seen = [], set()
    for x in data.get("items") or []:
        s = re.sub(r"\s+", " ", str(x or "")).strip(" .,;-•*").lower()
        if 1 < len(s) <= 60 and norm(s) not in seen:
            seen.add(norm(s))
            out.append(s)
    return tipo, str(data.get("que_es") or "").strip()[:80], out[:25]


# ──────────────────────────────────────────────── fuentes a la vista
def sources_line(sources):
    """[«El Tiempo», «calculado con un programa», …] → «Fuentes: El Tiempo · …» ("" si no hay)."""
    seen, out = set(), []
    for s in sources or []:
        s = str(s or "").strip()
        if s and norm(s) not in seen:
            seen.add(norm(s))
            out.append(s)
    return ("Fuentes: " + " · ".join(out[:5])) if out else ""
