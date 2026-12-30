"""12.156 (lógica pura): las automatizaciones y tareas programadas se revisan solas.

Se anota cómo le fue a cada una y qué hiciste tú (la callaste, «eso no me sirve», no estabas). Con cinco veces o más, si algo
se puede mejorar, se propone UN cambio con su razón. Nada cambia sin tu «sí», y lo que rechazas no se vuelve a proponer en un mes.
"""
import datetime
import json
import os
import re
import threading
import unicodedata

MINIMO = 5
data = {"veces": {}, "no": {}, "antes": {}}
_lock = threading.RLock()
_path = None
URGE = re.compile(r"\b(?:urgente|urge|hoy|manana|lo antes posible|cuanto antes|ya mismo|inmediat\w+|plazo|vence|ultimo dia|a mas tardar|citacion|"
                  r"emergencia|accidente|hospital|rectoria|antes de(?:l| las?)?)\b")


def norm(t):
    t = "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", t)).strip()


def configure(path):
    global _path
    _path = path
    data.update(veces={}, no={}, antes={})
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        for k in data:
            if isinstance(d.get(k), dict):
                data[k] = d[k]
    except (OSError, ValueError, AttributeError):
        pass


def save():
    if not _path:
        return
    try:
        with _lock, open(_path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(_path + ".tmp", _path)
    except OSError:
        pass


def corrio(k, ok, texto, ausente=False, ahora=None):
    """Una vez más: k = «f:id» (automatización) o «t:id» (tarea programada)."""
    with _lock:
        v = data["veces"].setdefault(k, [])
        v.append({"t": (ahora or datetime.datetime.now()).isoformat(timespec="minutes"), "ok": bool(ok), "txt": str(texto or "")[:200], "aus": bool(ausente), "op": 0})
        del v[:-12]
        save()


def opina(k, sirve):
    """Lo que hiciste con la última: −1 la callaste o no te sirve, 1 te sirve."""
    with _lock:
        v = data["veces"].get(k)
        if not v:
            return False
        v[-1]["op"] = 1 if sirve else -1
        save()
    return True


def urgente(texto):
    return bool(URGE.search(norm(texto)))


def repetido(k, texto):
    """¿Dice lo mismo que la vez anterior?"""
    v = data["veces"].get(k) or []
    return bool(v) and norm(v[-1]["txt"]) == norm(str(texto or "")[:200])


def propone(k, puede, ahora=None):
    """puede: los cambios que admite ("urgente", "cambia", "celular", "pausar"). → {"que", "porque"} o None."""
    ahora = ahora or datetime.datetime.now()
    v = data["veces"].get(k) or []
    if len(v) < MINIMO:
        return None

    def si(que, porque):
        hasta = (data["no"].get(f"{k}|{que}") or "")
        return {"k": k, "que": que, "porque": porque} if que in puede and hasta < ahora.date().isoformat() else None
    u5, u6 = v[-5:], v[-6:]
    mal = [x for x in u5 if not x["ok"]]
    if len(mal) >= 3 and not v[-1]["ok"]:
        r = si("pausar", f"falló {len(mal)} de las últimas 5 veces")
        if r:
            return r
    no = sum(1 for x in u6 if x["op"] < 0)
    if no >= 3 and no * 2 >= len(u6) and not any(x["op"] > 0 for x in u6):
        r = si("urgente", f"la callaste {no} de las últimas {len(u6)} veces") or si("pausar", f"la callaste {no} de las últimas {len(u6)} veces")
        if r:
            return r
    ts = {norm(x["txt"]) for x in v[-4:]}
    if len(ts) == 1 and "" not in ts and all(x["ok"] for x in v[-4:]):
        r = si("cambia", "las últimas 4 veces dijo exactamente lo mismo")
        if r:
            return r
    if sum(1 for x in u5 if x["aus"]) >= 4:
        return si("celular", "casi siempre llega cuando no estás en el computador")
    return None


DICE = {"pausar": "pausarla", "urgente": "que solo te avise cuando sea urgente o tenga fecha cercana", "cambia": "que solo te avise si dice algo distinto a la vez anterior",
        "celular": "mandártela al celular"}


def rechaza(p, ahora=None):
    data["no"][f"{p['k']}|{p['que']}"] = ((ahora or datetime.datetime.now()).date() + datetime.timedelta(days=30)).isoformat()
    save()


def limpia(vivas):
    """Olvida lo de las que ya no existen."""
    for c in ("veces", "antes"):
        for k in [k for k in data[c] if k not in vivas]:
            data[c].pop(k)


_REV = re.compile(r"^(?:jarvis )?(?:revisa|mejora|optimiza|analiza) (?:mis |las )?(?:automatizaciones|tareas programadas|avisos programados)$|"
                  r"^(?:jarvis )?(?:que|cuales) (?:automatizaciones|tareas programadas) (?:sobran|puedo quitar|no (?:sirven|uso)|puedo mejorar|se pueden mejorar)$|"
                  r"^(?:jarvis )?como (?:van|estan funcionando) (?:mis|las) automatizaciones$")
_VUELVE = re.compile(r"^(?:jarvis )?(?:deja|pon|devuelve|vuelve a dejar) (?:la |esa )?(?:automatizacion|tarea)(?: programada)? como (?:estaba|antes)$|^(?:jarvis )?deshaz el cambio de la (?:automatizacion|tarea)$")
_MAL = re.compile(r"^(?:jarvis )?(?:eso|ese aviso) no me (?:sirve|interesa)$")
_BIEN = re.compile(r"^(?:jarvis )?(?:eso|ese aviso) (?:si )?me sirve$")


def pide(t):
    n = norm(t)
    return "revisa" if _REV.match(n) else "vuelve" if _VUELVE.match(n) else "mal" if _MAL.match(n) else "bien" if _BIEN.match(n) else ""


__all__ = ["MINIMO", "DICE", "data", "configure", "corrio", "opina", "urgente", "repetido", "propone", "rechaza", "limpia", "pide", "save"]
