"""12.156 (lógica pura): investigar dentro de YouTube: qué se pide, leer los resultados, escoger los pedazos que sirven y ordenar la respuesta."""
import html
import json
import re
import unicodedata

import confianza
import videos

MAX_VIDEOS = 4


def norm(t):
    t = "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[¿?¡!«»\"“”.,;:]", " ", t)).strip()


_J = r"^(?:jarvis )?(?:por favor )?"
_YT = r"(?:youtube|you tube)"
# 12.157: solo si pide lo que DICEN los videos; «busca en youtube cómo hacer arepas» es para verlo, no para investigarlo
_PREG = r"(?:como (?:lo |la |los |las |se )?(?:explican?|ensenan?|definen|trabajan)|que dicen|que opinan|que recomiendan|en que minuto|donde explican)"
_PIDE = [re.compile(_J + x) for x in (
    rf"(?:busca|mira|revisa|consulta|encuentra)(?:me)? (?:en|dentro de|entre) (?:los videos de )?{_YT} (?:a ver )?({_PREG}\b.+)$",
    rf"(?:investiga|averigua|compara|analiza)(?:me)? (?:en|dentro de) (?:los videos de )?{_YT} (?:sobre |acerca de |los videos (?:de|sobre) )?(.+)$",
    rf"(?:investiga|averigua|consulta)(?:me)? (.+?) (?:en|dentro de) (?:los videos de )?{_YT}$",
    rf"(?:compara|analiza|revisa)(?:me)? (?:varios |unos |los )?videos (?:de {_YT} )?(?:sobre|acerca de|de|que expliquen|que explican) (?!mi\b|mis\b)(.+?)(?: en {_YT})?$",
    rf"que dicen (?:los videos de |en )?{_YT} (?:sobre|de|acerca de) (.+)$",
    rf"(?:busca|encuentra|dime|recomiendame)(?:me)? (?:cual es )?(?:en {_YT} )?(?:el|un) video (?:de {_YT} )?que (?:mejor )?expli(?:ca|que)(?: mejor| bien)? (.+?)(?: en {_YT})?$",
    rf"(?:busca|encuentra)(?:me)? (?:en {_YT} )?el minuto (?:exacto )?(?:donde|en que|en el que) (?:explican|hablan de|dicen|ensenan) (.+?)(?: en {_YT})?$")]
_ORD = {"primero": 1, "primer": 1, "segundo": 2, "tercero": 3, "tercer": 3, "cuarto": 4, "mejor": 0, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4}
_ABRE = re.compile(_J + r"(?:abre|pon|muestra|muestrame|reproduce|llevame a|llevame al|ve al)(?:me)? (?:el |al |a )?(?:video |minuto del |minuto del video )?(?:numero )?"
                   r"(\d|primero|primer|segundo|tercero|tercer|cuarto|mejor|uno|dos|tres|cuatro)(?: video)?$|" + _J[1:] + r"(?:llevame al minuto|abre el video en ese minuto|abre ese video|pon ese video)$")


def pide(texto):
    """→ el tema a investigar, con sus tildes, o ""."""
    n = norm(texto)
    for rx in _PIDE:
        m = rx.match(n)
        if m and len(m.group(1)) > 3:
            q = m.group(1).strip()
            ws = str(texto).split()
            for i in range(len(ws)):                    # como lo escribiste
                for j in range(len(ws), i, -1):
                    if norm(" ".join(ws[i:j])) == q:
                        return " ".join(ws[i:j]).strip(" .,;:¿?¡!\"«»")
            return q
    return ""


def abre(texto):
    """→ 0 (el mejor), 1, 2… o None"""
    m = _ABRE.match(norm(texto))
    if not m:
        return None
    v = m.group(1)
    return 0 if v is None else int(v) if v.isdigit() else _ORD[v]


# ---------------------------------------------------------------- 12.157: «abre en youtube…», dicho de cualquier forma
_VER = r"(?:abre|abreme|abrir|abras|pon|ponme|poner|pongas|reproduce|reproduceme|reproducir|muestra|muestrame|mostrar|busca|buscame|buscar|busques|ver|mira|oir|escuchar)"
_PIDE_V = _J + r"(?:ahora |mejor |entonces |y )?(?:(?:me )?(?:puedes|podrias) |quiero (?:que (?:me )?)?|necesito (?:que (?:me )?)?)?" + rf"(?P<v>{_VER}) "
_EN = [re.compile(_PIDE_V + x) for x in (
    rf"(?:en|desde) {_YT}(?: (?P<x>.+))?$",
    rf"{_YT} y (?:pon|ponme|busca|buscame|reproduce|abre|muestrame)(?:me)? (?P<x>.+)$",
    rf"(?P<x>.+?) en {_YT}(?: (?:de |sobre |con )?(?P<y>.+))?$",
    rf"(?:un |otro |el |los |unos |otros )?videos? (?:de|en) {_YT} (?:de|sobre|acerca de|que hable de|que hablen de) (?P<x>.+)$")]
_OTRO = re.compile(r"^(?:otra cosa|algo mas|algo|otro video|otro|otra|un video|videos?|otra cancion)(?: (?:diferente|distint[oa]))?(?: (?:de|sobre|acerca de|como|que hable de) (?P<x>.+)| (?P<z>.+))?$")
_NO_ES = re.compile(r"^(?:mis?|tus?|el video que|la pagina|el canal|canal|lo que)\b|\b(?:brave|chrome|edge|firefox|opera|antigravity|celular|telefono|televisor|tele)\b")


def _como_escribio(texto, q):
    ws = str(texto).split()
    for i in range(len(ws)):
        for j in range(len(ws), i, -1):
            if norm(" ".join(ws[i:j])) == q:
                return " ".join(ws[i:j]).strip(" .,;:¿?¡!\"«»")
    return q


def pide_ver(texto):
    """→ ("pon" | "busca", tema con sus tildes) · ("que", "") si no dijo qué · None si no es para esto."""
    n = norm(texto)
    for k, rx in enumerate(_EN):
        m = rx.match(n)
        if not m:
            continue
        x = (m.group("x") or "").strip()
        if k == 2 and not m.group("y") and re.match(r"(?:jarvis )?(?:pon|ponme|reproduce|busca) ", n) and not _OTRO.match(x):
            return None                                # «pon Despacito en YouTube»: ya lo hace la habilidad de siempre
        if k == 2 and m.group("y"):
            o = _OTRO.match(x)
            if not o or o.group("x") or o.group("z"):
                continue
            x = m.group("y").strip()
        o = _OTRO.match(x)
        muchos = bool(re.match(r"(?:unos |los |otros )?videos\b", x)) or m.group("v").startswith("busc")
        if o:
            x = o.group("x") or o.group("z") or ""
        x = re.sub(r"^(?:a|unos? videos? (?:de|sobre)|los videos (?:de|sobre)|videos (?:de|sobre)) (?=\S)", "", x)
        if _NO_ES.search(x):
            return None
        if len(x) < 2:
            return "que", ""
        return ("busca" if muchos else "pon"), _como_escribio(texto, x)
    return None


_ORDEN = re.compile(r"^(?:jarvis )?(?:abre|cierra|pon|busca|quita|apaga|prende|enciende|sube|baja|dime|haz|crea|manda|envia|lee|que|cual|como|cuando|donde|quien|cuanto|por que|si|no|nada|gracias|calla\w*|para|detente|cancela)\b")


def completa(texto):
    """La respuesta a «¿Qué abro en YouTube?»: el tema, o "" si dijo otra cosa."""
    n = norm(texto)
    if not n or len(n.split()) > 9 or _ORDEN.match(n):
        return ""
    return re.sub(r"^(?i:un video |videos |uno |algo )?(?i:de|sobre|del) (?=\S)", "", str(texto).strip(" .,;:¿?¡!\"«»")).strip()


def _seg(s):
    try:
        out = 0
        for p in str(s).split(":"):
            out = out * 60 + int(p)
        return out
    except ValueError:
        return 0


def _txt(x):
    if not isinstance(x, dict):
        return ""
    return x.get("simpleText") or "".join(r.get("text", "") for r in x.get("runs") or [] if isinstance(r, dict))


def resultados(pagina, limite=12):
    """La página de resultados de YouTube → [{id, titulo, canal, seg, vistas}]"""
    m = re.search(r"ytInitialData\s*=\s*(\{.*?\})\s*;\s*</script>", str(pagina or ""), re.S)
    if not m:
        return []
    try:
        d = json.loads(m.group(1))
    except ValueError:
        return []
    out, pila = [], [d]
    while pila and len(out) < limite:
        x = pila.pop()
        if isinstance(x, dict):
            v = x.get("videoRenderer")
            if isinstance(v, dict) and re.fullmatch(r"[\w-]{11}", str(v.get("videoId") or "")):
                if all(o["id"] != v["videoId"] for o in out):
                    out.append({"id": v["videoId"], "titulo": html.unescape(_txt(v.get("title")))[:140], "canal": _txt(v.get("ownerText"))[:60], "seg": _seg(_txt(v.get("lengthText"))),
                                "vistas": _txt(v.get("shortViewCountText"))[:40]})
                continue
            pila.extend(reversed(list(x.values())))
        elif isinstance(x, list):
            pila.extend(reversed(x))
    return out


def de_enlaces(items):
    """Lo mismo, desde un buscador normal (si YouTube no dejó leer sus resultados)."""
    out = []
    for r in items or []:
        v = videos.video_id(r.get("url", ""))
        if v and all(o["id"] != v for o in out):
            out.append({"id": v, "titulo": re.sub(r"\s*-\s*YouTube\s*$", "", r.get("titulo", ""))[:140], "canal": "", "seg": 0, "vistas": ""})
    return out


def ordena(vs):
    """Primero los de duración de clase (2 a 40 minutos), en el orden de YouTube."""
    return sorted(vs, key=lambda v: 0 if not v["seg"] or 120 <= v["seg"] <= 2400 else 1)


_VACIAS = set("como que para por con los las una uno del explican explicar ensenan ensenar sobre video videos hacer dicen mejor cual donde minuto youtube".split())


def trozos(segs, tema, limite=4500):
    """Los pedazos de la transcripción que hablan del tema (con su minuto), en orden."""
    lineas = videos.as_prompt_text(segs, 200000).split("\n")
    ws = {w[:6] for w in norm(tema).split() if len(w) > 3 and w not in _VACIAS}
    if sum(map(len, lineas)) <= limite:
        return "\n".join(lineas)
    pun = [sum(1 for w in ws if w in norm(x)) for x in lineas]
    suave = [pun[i] * 2 + (pun[i - 1] if i else 0) + (pun[i + 1] if i + 1 < len(pun) else 0) + (0.5 if i < 4 else 0) for i in range(len(lineas))]
    toma, largo = set(), 0
    for i in sorted(range(len(lineas)), key=lambda i: (-suave[i], i)):
        if largo + len(lineas[i]) > limite:
            break
        toma.add(i)
        largo += len(lineas[i]) + 1
    return "\n".join(lineas[i] for i in sorted(toma))


def prompt(tema, vs):
    cuerpo = "\n\n".join(f"VIDEO {i} «{v['titulo']}»" + (f", de {v['canal']}" if v["canal"] else "") + ":\n" + confianza.wrap(v["texto"], f"TRANSCRIPCIÓN {i}") for i, v in enumerate(vs, 1))
    return (f"Un docente quiere saber, a partir de estos videos de YouTube: «{tema[:300]}». Compara lo que dicen y contesta SOLO con lo que está en las transcripciones.\n{cuerpo}\n"
            + confianza.RULE + '\nResponde SOLO JSON: {"respuesta": "2 a 4 frases claras, para leer en voz alta", "coinciden": "en qué coinciden (una frase o vacío)", '
            '"difieren": "en qué se diferencian (una frase o vacío)", "mejor": número del video más útil, "videos": [{"n": número, "idea": "qué aporta, una frase", '
            '"minuto": "mm:ss exacto, copiado de la transcripción, donde lo explica"}]}. Si ninguno trata el tema, "respuesta" lo dice y "videos" va vacío.')


def limpia(d, vs):
    """Solo minutos que existen de verdad en cada transcripción."""
    d = d if isinstance(d, dict) else {}
    out = {"respuesta": str(d.get("respuesta") or "").strip()[:900], "coinciden": str(d.get("coinciden") or "").strip()[:300], "difieren": str(d.get("difieren") or "").strip()[:300], "videos": []}
    for x in d.get("videos") or []:
        try:
            n = int(x.get("n"))
        except (TypeError, ValueError, AttributeError):
            continue
        if not 1 <= n <= len(vs) or any(o["n"] == n for o in out["videos"]):
            continue
        v = vs[n - 1]
        s = _seg(x.get("minuto"))
        tiempos = [_seg(m) for m in re.findall(r"\[(\d{1,2}:\d{2}(?::\d{2})?)\]", v["texto"])]
        s = min(tiempos, key=lambda t: abs(t - s)) if tiempos else 0
        out["videos"].append({"n": n, "id": v["id"], "titulo": v["titulo"], "canal": v["canal"], "idea": str(x.get("idea") or "").strip()[:240], "seg": s})
    if not out["respuesta"]:
        raise ValueError("la IA no devolvió la respuesta")
    try:
        mejor = int(d.get("mejor"))
    except (TypeError, ValueError):
        mejor = 0
    out["videos"].sort(key=lambda o: (o["n"] != mejor, o["n"]))
    return out


def sin_leer(vs):
    """Los videos encontrados, cuando no se pudieron leer o comparar."""
    return {"respuesta": "", "coinciden": "", "difieren": "", "videos": [{"n": i, "id": v["id"], "titulo": v["titulo"], "canal": v["canal"], "idea": "", "seg": 0} for i, v in enumerate(vs[:4], 1)]}


def url(v):
    return f"https://www.youtube.com/watch?v={v['id']}" + (f"&t={v['seg']}s" if v.get("seg") else "")


def hablado(r):
    s = r["respuesta"]
    if r["videos"] and not s:                          # no se pudieron comparar: al menos, cuáles son
        return "; ".join(f"{i}, {v['titulo']}" for i, v in enumerate(r["videos"], 1)) + ". Di «abre el video 1» y te lo pongo."
    if r["videos"]:
        v = r["videos"][0]
        s += f" El que mejor lo explica es «{v['titulo']}», en el minuto {videos.mmss(v['seg'])}. Di «abre el mejor» y te llevo ahí."
    return s


def escrito(r):
    L = [f"{i}. [{v['titulo']}]({url(v)})" + (f", de {v['canal']}" if v["canal"] else "") + (f" · minuto {videos.mmss(v['seg'])}" if v["seg"] or v["idea"] else "") + (f": {v['idea']}" if v["idea"] else "") for i, v in enumerate(r["videos"], 1)]
    return "\n".join(([f"Coinciden: {r['coinciden']}"] if r["coinciden"] else []) + ([f"Se diferencian: {r['difieren']}"] if r["difieren"] else []) + L)


__all__ = ["MAX_VIDEOS", "pide_ver", "completa", "sin_leer", "pide", "abre", "resultados", "de_enlaces", "ordena", "trozos", "prompt", "limpia", "url", "hablado", "escrito", "norm"]
