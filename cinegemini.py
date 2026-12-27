"""12.145 (lógica pura): las escenas de la película hechas por la API de Gemini (Omni Flash). Esa API es de pago.

Qué se manda, qué vuelve, cuánto cuesta como máximo y el tope del mes. Sin red ni claves.
"""
import base64
import re

import agenteweb as AW
import cine
from flowcine import _N, _NUM, _PELI

norm = AW.norm
MODELO = "gemini-omni-1.2-flash"
# Dólares por segundo, redondeado hacia arriba a propósito (precios vistos en diciembre de 2026: 0,07 a 720p y 0,023 a 360p; 0,10 en la versión anterior)
PRECIO = {"720p": .10, "360p": .035}
TOPE = 5.0
_CON = r"(?:con|en|usando) (?:la (?:api|ia) de )?gemini"
_CAL = r"(?: (?:en|a) (?:calidad )?(?P<cal>360p?|720p?|baja|alta|borrador|la barata))?"
_R = [(k, re.compile(r"^(?:jarvis )?" + p + "$")) for k, p in (
    ("hace", rf"(?:haz|hazme|genera|crea|graba|anima|sigue|continua|termina|retoma)(?: con)? {_PELI} {_CON}{_CAL}"),
    ("repite", rf"(?:repite|rehaz|cambia|vuelve a hacer) la escena (?P<n>{_N}) {_CON}{_CAL}"),
    ("clip", rf"(?:haz|hazme|genera|generame|crea|creame) (?:un )?(?:video|clip) (?P<v>vertical )?(?:de (?P<s>\d{{1,2}}) segundos )?{_CON}{_CAL} (?:de|sobre|donde|en el que) (?P<x>.+)"),
    ("costo", rf"cuanto (?:cuesta|vale|costaria) {_PELI} {_CON}"),
    ("gasto", rf"cuanto (?:llevo gastado|he gastado|llevo|gaste) en videos?(?: {_CON})?(?: este mes)?"),
    ("tope", r"(?:pon|cambia|sube|baja) (?:el |un |mi )?tope de videos?(?: con gemini)? (?:en|a|de) (?P<d>\d{1,3})(?: dolares)?"),
    ("para", rf"(?:cancela|para|deten) {_PELI} {_CON}|(?:cancela|para|deten) (?:el|los) videos? {_CON}"))]


def orden(t):
    """→ {"q", "n", "cal", "seg", "tema", "vertical", "usd"} o None."""
    s = norm(t)
    for k, r in _R:
        m = r.match(s)
        if m:
            g = m.groupdict()
            n, c = g.get("n") or "", g.get("cal") or ""
            return {"q": k, "n": (_NUM.get(n) or int(n)) if n else 0, "cal": "360p" if c.startswith(("36", "baja", "borr", "la b")) else "720p", "seg": max(3, min(10, int(g.get("s") or 6))),
                    "tema": (g.get("x") or "").strip(), "vertical": bool(g.get("v")), "usd": int(g.get("d") or 0)}
    return None


def con_gemini(t):
    """«… con Gemini» al final de «crea una película…». → (orden sin eso, calidad o "")."""
    m = re.search(rf"\s+{_CON}{_CAL}$", t)
    if not m:
        return t, ""
    c = m.group("cal") or ""
    return t[:m.start()], "360p" if c.startswith(("36", "baja", "borr", "la b")) else "720p"


def costo(segs, cal):
    return round(segs * PRECIO[cal], 2)


def dolares(x):
    return f"{x:.2f}".replace(".", ",") + " dólares"


def cuerpo(txt, seg, vertical=False, cal="720p", ref=None, modelo=MODELO):
    """La petición. ref: un cuadro JPEG de una escena ya hecha, para que los personajes no cambien."""
    if ref:
        txt += (" La imagen adjunta es solo una referencia: conserva la cara, el pelo, la ropa y el estilo de los personajes y lugares que se repitan, "
                "pero no empieces con esa imagen ni copies su encuadre.")
    ent = [{"type": "text", "text": txt}, {"type": "image", "data": base64.b64encode(ref).decode(), "mime_type": "image/jpeg"}] if ref else txt
    return {"model": modelo, "input": ent, "response_format": {"type": "video", "resolution": cal, "duration": f"{max(3, min(10, int(seg)))}s", "aspect_ratio": "9:16" if vertical else "16:9", "delivery": "uri"}}


def texto_escena(g, sc):
    """La instrucción de la escena: la narración la pone Jarvis después, así que el clip no debe traer otra."""
    return cine.anim_prompt(g, sc) + (" Sin voz en off ni música; solo ese diálogo y sonido ambiente." if sc["dialogo"] else " Sin voces, sin voz en off y sin música; solo sonido ambiente.")


_FILE = re.compile(r"^https://generativelanguage\.googleapis\.com/(?:download/)?v1(?:beta)?/files/([\w-]{3,80})(?::download)?(?:\?.*)?$")


def saca(d):
    """→ ("data", bytes) o ("file", id). ValueError si no vino un video. Solo se acepta un archivo de los servidores de Google."""
    for st in (d.get("steps") or []) if isinstance(d, dict) else []:
        for c in (st.get("content") or []) if isinstance(st, dict) and st.get("type") == "model_output" else []:
            if not isinstance(c, dict) or c.get("type") != "video":
                continue
            if c.get("data"):
                return "data", base64.b64decode(c["data"])
            u = str(c.get("uri") or "")
            m = _FILE.match(u) or re.match(r"^files/([\w-]{3,80})$", u)
            if m:
                return "file", m.group(1)
    raise ValueError("Gemini no devolvió un video. Suele pasar cuando su filtro rechaza la escena")


def modelo_nuevo(nombres):
    """El Omni Flash más reciente de la lista de la cuenta, por si retiran el de siempre."""
    v = [(tuple(map(int, m.group(1).split("."))), m.group(0)) for m in (re.search(r"gemini-omni-(\d+(?:\.\d+)?)-flash$", str(n)) for n in nombres) if m]
    return max(v)[1] if v else ""


def gastado(reg, mes):
    return float(reg.get("usd") or 0) if isinstance(reg, dict) and reg.get("mes") == mes else 0.0


__all__ = ["orden", "con_gemini", "costo", "dolares", "cuerpo", "texto_escena", "saca", "modelo_nuevo", "gastado", "MODELO", "PRECIO", "TOPE"]
