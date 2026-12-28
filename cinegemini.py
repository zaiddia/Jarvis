"""12.145 (lógica pura): las escenas de la película hechas por la API de Gemini (Omni Flash) o, desde la 12.147, por la de Grok (Imagine Video 1.5).
Las dos son de pago y comparten el tope del mes. La de Agnes (12.148) no cobra mientras dure su promoción.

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
# 12.147: Grok, precios de su documentación (diciembre de 2026). «alta» es el modelo completo, el único que admite imágenes de referencia
GROK = {"720p": ("grok-imagine-video-1.5-lite", "720p", .03), "480p": ("grok-imagine-video-1.5-lite", "480p", .02), "alta": ("grok-imagine-video-1.5", "720p", .14)}
REF_GROK = .01                                               # cada imagen de referencia
NOMBRE = {"gemini": "Gemini", "grok": "Grok", "agnes": "Agnes"}
CUENTA = {"gemini": "Google", "grok": "xAI", "agnes": "Agnes"}
AGNES = "agnes-video-2.5-flash"
LISTA_AGNES = .025                                           # por segundo, cuando se acabe la promoción
TOPE = 5.0
_CON = r"(?:con|en|usando) (?:la (?:api|ia) de )?(?P<ia>gemini|grok|agnes)(?: ai| ia)?(?: imagine)?(?: video)?(?: 1[. ]5)?"
_CON2 = _CON.replace("?P<ia>", "?P<ia2>")
_CAL = r"(?: (?:en|a) (?:calidad )?(?P<cal>360p?|480p?|720p?|baja|alta|borrador|la barata))?"
_R = [(k, re.compile(r"^(?:jarvis )?" + p + "$")) for k, p in (
    ("hace", rf"(?:haz|hazme|genera|crea|graba|anima|sigue|continua|termina|retoma)(?: con)? {_PELI} {_CON}{_CAL}"),
    ("repite", rf"(?:repite|rehaz|cambia|vuelve a hacer) la escena (?P<n>{_N}) {_CON}{_CAL}"),
    ("clip", rf"(?:haz|hazme|genera|generame|crea|creame) (?:un )?(?:video|clip) (?P<v>vertical )?(?:de (?P<s>\d{{1,2}}) segundos )?{_CON}{_CAL} (?:de|sobre|donde|en el que) (?P<x>.+)"),
    ("costo", rf"cuanto (?:cuesta|vale|costaria) {_PELI} {_CON}"),
    ("gasto", rf"cuanto (?:llevo gastado|he gastado|llevo|gaste) en videos?(?: {_CON})?(?: este mes)?"),
    ("tope", r"(?:pon|cambia|sube|baja) (?:el |un |mi )?tope de videos?(?: con (?:gemini|grok|agnes))? (?:en|a|de) (?P<d>\d{1,3})(?: dolares)?"),
    ("para", rf"(?:cancela|para|deten) {_PELI} {_CON}|(?:cancela|para|deten) (?:el|los) videos? {_CON2}"))]


def _gratis(s):
    """«haz la película gratis» es con Agnes, si no nombró otro sitio. También como la puede escribir el micrófono."""
    s = re.sub(r"\b(con|en|usando) (?:agnis|acnes|agnez)\b", r"\1 agnes", s)
    return s if re.search(r"\b(?:con|en|usando) (?:la |el )?(?:gemini|grok|agnes|google|flow|meta|vibes|qwen)\b", s) else re.sub(r" gratis$", " con agnes", s)


def calidad(ia, c):
    """Lo que dijo la persona, en una calidad que ese servicio tenga."""
    if ia == "agnes":
        return "720p"
    baja = c.startswith(("36", "48", "baja", "borr", "la b"))
    if ia == "grok":
        return "480p" if baja else "alta" if c == "alta" else "720p"
    return "360p" if baja else "720p"


def orden(t):
    """→ {"q", "ia", "n", "cal", "seg", "tema", "vertical", "usd"} o None."""
    s = _gratis(norm(t))
    for k, r in _R:
        m = r.match(s)
        if m:
            g = m.groupdict()
            n, c = g.get("n") or "", g.get("cal") or ""
            ia = g.get("ia") or g.get("ia2") or "gemini"
            return {"q": k, "ia": ia, "n": (_NUM.get(n) or int(n)) if n else 0, "cal": calidad(ia, c), "seg": max(3, min(10, int(g.get("s") or 6))),
                    "tema": (g.get("x") or "").strip(), "vertical": bool(g.get("v")), "usd": int(g.get("d") or 0)}
    return None


_SOLA = re.compile(rf"^(?:jarvis )?(?:haz|hazme|genera|graba|anima|sigue|continua|retoma)(?: con)? {_PELI}$")


def sin_servicio(t):
    """«haz la película», sin decir con quién: se usa el servicio de Ajustes."""
    return bool(_SOLA.match(norm(t)))


def dijo_calidad(t):
    return bool(re.search(r" (?:en|a) (?:calidad )?(?:360p?|480p?|720p?|baja|alta|borrador|la barata)\b", " " + norm(t)))


def con_ia(t):
    """«… con Gemini» o «… con Grok» al final de «crea una película…». → (orden sin eso, servicio o "", calidad)."""
    t = _gratis(t)
    m = re.search(rf"\s+{_CON}{_CAL}$", t)
    if not m:
        return t, "", ""
    return t[:m.start()], m.group("ia"), calidad(m.group("ia"), m.group("cal") or "")


def costo(segs, cal, ia="gemini", escenas=1):
    """Lo máximo que puede costar."""
    if ia == "agnes":
        return 0.0
    if ia == "grok":
        return round(segs * GROK[cal][2] + (REF_GROK * escenas if cal == "alta" else 0), 2)
    return round(segs * PRECIO[cal], 2)


def modelo(ia, cal):
    return GROK[cal][0] if ia == "grok" else AGNES if ia == "agnes" else MODELO


def dice_cal(ia, cal):
    return "calidad alta, 720p" if cal == "alta" else cal


def dolares(x):
    return f"{x:.2f}".replace(".", ",") + " dólares"


def cuerpo(txt, seg, vertical=False, cal="720p", ref=None, modelo=MODELO):
    """La petición. ref: un cuadro JPEG de una escena ya hecha, para que los personajes no cambien."""
    if ref:
        txt += (" La imagen adjunta es solo una referencia: conserva la cara, el pelo, la ropa y el estilo de los personajes y lugares que se repitan, "
                "pero no empieces con esa imagen ni copies su encuadre.")
    ent = [{"type": "text", "text": txt}, {"type": "image", "data": base64.b64encode(ref).decode(), "mime_type": "image/jpeg"}] if ref else txt
    return {"model": modelo, "input": ent, "response_format": {"type": "video", "resolution": cal, "duration": f"{max(3, min(10, int(seg)))}s", "aspect_ratio": "9:16" if vertical else "16:9", "delivery": "uri"}}


def cuerpo_grok(txt, seg, vertical=False, cal="720p", ref=None):
    mod, res, _ = GROK[cal]
    d = {"model": mod, "prompt": txt, "duration": max(1, min(15, int(seg))), "aspect_ratio": "9:16" if vertical else "16:9", "resolution": res}
    if ref and cal == "alta":
        d["prompt"] += (" <IMAGE_0> es solo una referencia: conserva la cara, el pelo, la ropa y el estilo de los personajes y lugares que se repitan, "
                        "pero no empieces con esa imagen ni copies su encuadre.")
        d["reference_images"] = [{"url": "data:image/jpeg;base64," + base64.b64encode(ref).decode()}]
    return d


def cuerpo_agnes(txt, seg, vertical=False):
    """Vertical va en 3:4: su 9:16 sale girado (falla conocida de ellos en diciembre de 2026)."""
    return {"model": AGNES, "prompt": txt, "mode": "text", "seconds": str(max(4, min(12, int(seg)))), "size": "720P", "aspect_ratio": "3:4" if vertical else "16:9"}


def costo_real(d):
    """Lo que cobró Grok según su propia respuesta, en dólares, o None."""
    u = d.get("usage") if isinstance(d, dict) else None
    v = u.get("cost_in_usd_ticks") if isinstance(u, dict) else None
    return v / 1e10 if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v < 1e13 else None


def saca_grok(d):
    """La dirección del video terminado. Solo se acepta de los servidores de xAI. ValueError si no hay."""
    v = d.get("video") if isinstance(d, dict) and isinstance(d.get("video"), dict) else {}
    if v.get("respect_moderation") is False:
        raise ValueError("el filtro de Grok rechazó la escena")
    u = str(v.get("url") or "")
    if not re.match(r"^https://(?:[a-z0-9-]+\.)*(?:x\.ai|grok\.com)/", u):
        raise ValueError("Grok no devolvió un video")
    return u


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


__all__ = ["orden", "con_ia", "sin_servicio", "dijo_calidad", "calidad", "modelo", "dice_cal", "cuerpo_grok", "cuerpo_agnes", "AGNES", "LISTA_AGNES", "costo_real", "saca_grok", "GROK", "NOMBRE", "CUENTA", "costo", "dolares", "cuerpo", "texto_escena", "saca", "modelo_nuevo", "gastado", "MODELO", "PRECIO", "TOPE"]
