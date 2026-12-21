"""Búsqueda web hablada: Jarvis busca en internet, lee los primeros resultados y los resume
en voz, con la fuente. Usa DuckDuckGo (HTML, sin clave) y, si falla, Google Noticias.

jarvis.py hace las peticiones; aquí solo se arman direcciones y se interpreta el resultado.
"""
import html
import re
import urllib.parse

DDG = "https://duckduckgo.com/html/"
DDG_LITE = "https://lite.duckduckgo.com/lite/"


def search_url(query, lite=False):
    q = urllib.parse.urlencode({"q": query, "kl": "co-es"})
    return (DDG_LITE if lite else DDG) + "?" + q


_RESULT = re.compile(r'result__a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', re.I | re.S)
_SNIPPET = re.compile(r'result__snippet[^>]*>(.*?)</a>', re.I | re.S)
_LITE_LINK = re.compile(r'<a[^>]*class="result-link"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', re.I | re.S)


def _clean(h):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", h or ""))).strip()


def _real_url(href):
    """DuckDuckGo envuelve los enlaces: //duckduckgo.com/l/?uddg=<url real>."""
    m = re.search(r"[?&]uddg=([^&]+)", href or "")
    if m:
        return urllib.parse.unquote(m.group(1))
    if href and href.startswith("//"):
        return "https:" + href
    return href or ""


def parse_results(html_text, limit=6):
    """[{titulo, url, resumen, fuente}] a partir del HTML de DuckDuckGo."""
    out, seen = [], set()
    links = _RESULT.findall(html_text or "")
    snips = _SNIPPET.findall(html_text or "")
    if not links:                                      # versión «lite»
        links = _LITE_LINK.findall(html_text or "")
        snips = []
    for i, (href, title) in enumerate(links):
        url = _real_url(href)
        title = _clean(title)
        if not title or not url.startswith("http"):
            continue
        host = urllib.parse.urlsplit(url).netloc.replace("www.", "")
        if host in seen:
            continue
        seen.add(host)
        out.append({"titulo": title, "url": url, "fuente": host,
                    "resumen": _clean(snips[i]) if i < len(snips) else ""})
        if len(out) >= limit:
            break
    return out


# ── 12.118: más de un buscador. DuckDuckGo a veces responde a los programas con una página de «¿eres un robot?» (sin
# resultados): entonces se prueba Bing y, para temas de saber (historia, ciencia, geografía…), Wikipedia en español.
BING = "https://www.bing.com/search"
WIKI = "https://es.wikipedia.org/w/api.php"
ENGINES = ("ddg", "ddg_lite", "bing", "wiki")
_BLOCKED = re.compile(r"anomaly-modal|challenge-form|detected unusual|unusual traffic|captcha|are you a robot|eres un robot", re.I)


def engine_url(engine, query):
    if engine == "ddg":
        return "https://html.duckduckgo.com/html/?" + urllib.parse.urlencode({"q": query, "kl": "co-es"})
    if engine == "ddg_lite":
        return DDG_LITE + "?" + urllib.parse.urlencode({"q": query, "kl": "co-es"})
    if engine == "bing":
        return BING + "?" + urllib.parse.urlencode({"q": query, "setlang": "es", "cc": "CO", "count": 10})
    return WIKI + "?" + urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": query, "format": "json",
                                                "srlimit": 6, "utf8": 1})


def blocked(html_text):
    """¿El buscador respondió con una página de verificación en vez de resultados?"""
    return bool(_BLOCKED.search((html_text or "")[:20000]))


_BING_ITEM = re.compile(r'<li class="b_algo"(.*?)</li>', re.I | re.S)
_BING_A = re.compile(r'<h2[^>]*>\s*<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', re.I | re.S)
_BING_P = re.compile(r'<p[^>]*>(.*?)</p>', re.I | re.S)


def _bing_real(href):
    """Bing a veces envuelve el enlace: bing.com/ck/a?…&u=a1<url en base64>."""
    href = html.unescape(href or "")
    if "bing.com/ck/a" in href:
        m = re.search(r"[?&]u=a1([^&]+)", href)
        if m:
            import base64
            raw = m.group(1)
            try:
                return base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4)).decode("utf-8", "replace")
            except (ValueError, UnicodeError):
                return ""
    return href


def parse_bing(html_text, limit=6):
    out, seen = [], set()
    for block in _BING_ITEM.findall(html_text or ""):
        a = _BING_A.search(block)
        if not a:
            continue
        url, title = _bing_real(a.group(1)), _clean(a.group(2))
        if not title or not url.startswith("http"):
            continue
        host = urllib.parse.urlsplit(url).netloc.replace("www.", "")
        if host in seen:
            continue
        seen.add(host)
        p = _BING_P.search(block)
        out.append({"titulo": title, "url": url, "fuente": host, "resumen": _clean(p.group(1)) if p else ""})
        if len(out) >= limit:
            break
    return out


def parse_wiki(json_text, limit=6):
    import json as _json
    try:
        items = ((_json.loads(json_text or "{}").get("query") or {}).get("search")) or []
    except ValueError:
        return []
    out = []
    for it in items[:limit]:
        title = str(it.get("title") or "")
        if not title:
            continue
        out.append({"titulo": title + " — Wikipedia", "url": "https://es.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_")),
                    "fuente": "es.wikipedia.org", "resumen": _clean(it.get("snippet") or "")})
    return out


def parse_engine(engine, text, limit=6):
    if engine in ("ddg", "ddg_lite"):
        return [] if blocked(text) else parse_results(text, limit)
    if engine == "bing":
        return [] if blocked(text) else parse_bing(text, limit)
    return parse_wiki(text, limit)


def persona():
    """Quién es Jarvis en este texto. modos.py lo cambia según el modo (12.26: no todo es del colegio)."""
    return "el asistente personal de una persona en Colombia"


def prompt(query, results):
    bloques = []
    for r in results:
        linea = f"- {r['titulo']} ({r['fuente']})"
        if r["resumen"]:
            linea += f": {r['resumen']}"
        bloques.append(linea)
    return (f"Eres Jarvis, {persona()}. El usuario preguntó: "
            f"«{query}».\nEstos son resultados de una búsqueda en internet de hoy:\n"
            + "\n".join(bloques) +
            "\n\nResponde a su pregunta en voz alta, en español, de forma clara y breve (2 a 5 frases), "
            "usando solo lo que aparezca en los resultados. Si hay fechas o cifras, menciónalas. Nombra la "
            "fuente principal cuando ayude. Si los resultados no responden la pregunta, dilo con sinceridad. "
            "Sin listas ni markdown: es para escucharse. Termina sin preguntas.")


def spoken_fallback(query, results, n=3):
    if not results:
        return f"No encontré resultados claros sobre {query}."
    tops = [f"{r['titulo']}, de {r['fuente']}" for r in results[:n]]
    return f"Esto encontré sobre {query}: " + ". ".join(tops) + "."


def sources(results, n=3):
    return [{"titulo": r["titulo"], "url": r["url"], "fuente": r["fuente"]} for r in results[:n]]


# ----------------------------------------------------------------------------- 12.22: búsqueda por modos
def _blocks(results):
    return "\n".join(f"- {r['titulo']} ({r['fuente']})" + (f": {r['resumen']}" if r["resumen"] else "") for r in results)


def price_query(item):
    return f"precio {item} Colombia"


def price_prompt(item, results):
    return (f"Eres Jarvis, {persona()}. El usuario quiere saber cuánto cuesta: "
            f"«{item}».\nResultados de una búsqueda en internet de hoy:\n" + _blocks(results) +
            "\n\nResponde en voz alta, en español, en 2 a 4 frases: el rango de precios que aparece (del más bajo al más alto, "
            "en pesos colombianos si los hay; si están en otra moneda, dilo) y en qué tienda o página sale cada extremo. "
            "Usa SOLO cifras que estén en los resultados; no inventes ni calcules precios. Si no aparece ningún precio, "
            "dilo con sinceridad y nombra las páginas donde se puede consultar. Aclara que los precios cambian. "
            "Sin listas ni markdown. Termina sin preguntas.")


def compare_query(a, b):
    return f"{a} vs {b} comparación diferencias"


def compare_prompt(a, b, results):
    return (f"Eres Jarvis, {persona()}. El usuario pidió comparar «{a}» con «{b}».\n"
            "Resultados de una búsqueda en internet de hoy:\n" + _blocks(results) +
            "\n\nResponde en español con este orden y sin markdown: primero una frase con la diferencia principal; luego "
            f"«{a}:» con sus 2 o 3 puntos fuertes en una frase; luego «{b}:» igual; y al final «Conviene…» diciendo cuál "
            "sirve más según para qué. Usa lo que digan los resultados y, donde no alcance, dilo en vez de inventar cifras. "
            "Máximo 6 frases. Termina sin preguntas.")
