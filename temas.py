"""12.137 (lógica pura): seguir un tema en las noticias («avísame cuando haya novedades sobre el concurso docente») y abrir una búsqueda de vuelos.

La idea de vigilar temas está en ULTRON (github.com/ProjectJarvisTech/ULTRON-main, CC BY-NC); este código es propio.
"""
import datetime
import os
import re
import threading
import urllib.parse

from agenteweb import norm

import datos

MAX_TEMAS = 8
CADA_HORAS = 20
data = {"temas": []}
_est = {"ruta": "", "roto": False}
_lock = threading.RLock()


def configure(carpeta):
    with _lock:
        _est.update(ruta=os.path.join(carpeta, "temas_seguidos.json"), roto=False)
        data["temas"] = []
        if os.path.exists(_est["ruta"]):
            try:
                d = datos.read_json(_est["ruta"])
                data["temas"] = [x for x in d["temas"] if isinstance(x, dict) and x.get("q")][:MAX_TEMAS]
            except Exception:                              # noqa: BLE001  (dañado: no se pisa)
                _est["roto"] = True


def save():
    if _est["ruta"] and not _est["roto"]:
        datos.write_json(_est["ruta"], data)


_FIN = r"(?: (?:al|en el) (?:celular|telefono))?$"
_SIGUE = re.compile(r"^(?:jarvis )?(?:avisame|cuentame|notificame|dime) (?:cuando|si|apenas) (?:haya|hay|salga|salgan|aparezca|aparezcan|publiquen) (?:algo nuevo|novedades|noticias(?: nuevas)?|una noticia(?: nueva)?) "
                    r"(?:sobre|de|del|acerca de)(?: la| el| los| las)? (.{3,80}?)" + _FIN +
                    r"|^(?:jarvis )?(?:sigue|siguele la pista a|vigila)(?: el tema| las noticias| las novedades)(?: de| del| sobre)?(?: la| el| los| las)? (.{3,80}?)" + _FIN)
_DEJA = re.compile(r"^(?:jarvis )?(?:deja de|ya no) (?:seguir|sigas|avisarme|me avises|vigilar|vigiles)(?: el tema| las noticias| las novedades| mas)?(?: de| del| sobre)?(?: la| el| los| las)? (.{2,80})$")
_LISTA = re.compile(r"^(?:jarvis )?(?:que|cuales) temas (?:sigues|estas siguiendo|vigilas|sigo)$|^(?:jarvis )?(?:mis temas|los temas que sigues)$")
_MIRA = re.compile(r"^(?:jarvis )?(?:hay (?:novedades|algo nuevo|noticias) (?:de|en|sobre) (?:mis temas|los temas que sigo)|revisa mis temas)$")


def tal_cual(crudo, q):
    """Las mismas palabras como tú las escribiste (con tildes y mayúsculas)."""
    ws, k = str(crudo).split(), len(q.split())
    return next((" ".join(ws[i:i + k]).strip(" .,;:¿?¡!«»\"") for i in range(len(ws) - k + 1) if norm(" ".join(ws[i:i + k])) == q), q)


def orden(t):
    n = norm(t)
    m = _SIGUE.match(n)
    if m:
        return "sigue", tal_cual(t, (m.group(1) or m.group(2)).strip())
    if _LISTA.match(n):
        return "lista", ""
    if _MIRA.match(n):
        return "mira", ""
    m = _DEJA.match(n)
    return ("deja", m.group(1).strip()) if m else None


def busca(q):
    ws = set(norm(q).split())
    return next((x for x in data["temas"] if norm(x["q"]) == norm(q)), None) or next((x for x in data["temas"] if ws and ws <= set(norm(x["q"]).split())), None)


def agrega(q):
    """→ (el tema, "nuevo" | "ya" | "lleno")"""
    with _lock:
        x = busca(q)
        if x:
            return x, "ya"
        if len(data["temas"]) >= MAX_TEMAS:
            return None, "lleno"
        x = {"q": q, "vistos": [], "t": ""}
        data["temas"].append(x)
        save()
        return x, "nuevo"


def quita(q):
    with _lock:
        x = busca(q)
        if x:
            data["temas"].remove(x)
            save()
        return x


def _huella(titulo):
    return sorted({w for w in norm(titulo).split() if len(w) > 3})


def _igual(a, b):
    a, b = set(a), set(b)
    return bool(a and b) and len(a & b) / len(a | b) >= 0.5


def nuevas(tema, items, ahora=None):
    """Los titulares que no se habían visto. La primera vez solo aprende lo que ya estaba. Un mismo hecho contado por dos medios cuenta una vez."""
    primera, out = not tema["t"], []
    for it in items:
        h = _huella(it["titulo"])
        if not h or any(_igual(h, v) for v in tema["vistos"]):
            continue
        tema["vistos"].append(h)
        if not primera:
            out.append(it)
    del tema["vistos"][:-120]
    tema["t"] = (ahora or datetime.datetime.now()).isoformat(timespec="minutes")
    return out


def toca(tema, ahora):
    if not tema["t"]:                                      # recién agregado: aprende ya lo que está publicado, sea la hora que sea
        return True
    if not 7 <= ahora.hour < 20:
        return False
    try:
        return ahora - datetime.datetime.fromisoformat(tema["t"]) >= datetime.timedelta(hours=CADA_HORAS)
    except ValueError:
        return True


def frase(tema, items):
    n = len(items)
    return (f"Hay {n} novedad{'es' if n != 1 else ''} sobre {tema['q']}: " + "; ".join(f"{x['titulo'].rstrip('.')}" + (f" ({x['fuente']})" if x.get("fuente") else "") for x in items[:3]) +
            (f"; y {n - 3} más" if n > 3 else "") + f". Di «noticias de {tema['q']}» para verlas.")


# ---------------------------------------------------------------- vuelos
_MES = {m: i for i, m in enumerate("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), 1)}
_FECHA = r"(?:el |para el |del )?(\d{1,2}|primero) de (" + "|".join(_MES) + r")(?: de(?:l)? (\d{4}))?"
_VUELO = re.compile(r"^(?:jarvis )?(?:busca|buscame|muestrame|encuentra|encuentrame|averigua|quiero|cuanto (?:vale|cuesta)) (?:los |un |el )?(?:vuelos?|tiquetes?|pasajes?)(?: aereos?| de avion| baratos?| economicos?)*(?: (.+))?$")


def _dia(d, mes, anio, hoy):
    try:
        y = int(anio) if anio else hoy.year
        f = datetime.date(y, _MES[mes], 1 if d == "primero" else int(d))
        return f if anio or f >= hoy else f.replace(year=y + 1)
    except ValueError:
        return None


def _titulo(s):
    return " ".join(w if w in ("de", "del", "la", "las", "los", "el", "y") and i else w[:1].upper() + w[1:] for i, w in enumerate(s.split()))


def vuelo(t, hoy=None):
    """«busca vuelos de Cali a Cartagena el 15 de enero con regreso el 20 de enero» → {"de", "a", "ida", "vuelta", "url"} o None."""
    hoy = hoy or datetime.date.today()
    m = _VUELO.match(norm(t))
    if not m or not m.group(1):
        return None
    resto = m.group(1)
    if re.search(r"\by (?:luego|despues|hazme|dime)\b", resto):        # son dos pedidos: Jarvis los separa y llega uno por uno
        return None
    fs = [_dia(x.group(1), x.group(2), x.group(3), hoy) for x in re.finditer(_FECHA, resto)]
    if None in fs or len(fs) > 2 or (len(fs) == 2 and fs[1] < fs[0]):
        return None
    lugar = re.split(r"\s+(?:" + _FECHA + r"|con regreso|ida y vuelta|solo ida|y regres\w+|volviendo|para (?:el|manana)|manana|el \w+$|y (?:luego|despues)\b)", " " + resto)[0].strip()
    m = re.match(r"^(?:(?:de|desde) (.{3,40}?) )?(?:a|para|hasta|hacia) (.{3,40})$", lugar)
    if not m:
        return None
    de, a = (_titulo(tal_cual(t, x.strip())) if x else "" for x in m.groups())
    q = "Vuelos" + (f" desde {de}" if de else "") + f" a {a}" + (f" el {fs[0].isoformat()}" if fs else "") + (f" regreso {fs[1].isoformat()}" if len(fs) == 2 else "")
    return {"de": de, "a": a, "ida": fs[0] if fs else None, "vuelta": fs[1] if len(fs) == 2 else None,
            "url": "https://www.google.com/travel/flights?" + urllib.parse.urlencode({"q": q, "hl": "es-419", "curr": "COP"})}


__all__ = ["MAX_TEMAS", "data", "configure", "save", "orden", "busca", "agrega", "quita", "nuevas", "toca", "frase", "tal_cual", "vuelo"]
