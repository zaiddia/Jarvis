"""12.161 (lógica pura): conversaciones separadas. Cada chat guarda lo suyo en su archivo: lo que se ve y lo que la IA recuerda de él.

Nada sale del equipo. Las claves y contraseñas se tapan antes de guardar, igual que en el historial (recuerdos.redact).
"""
import json
import os
import re
import threading
import time
import unicodedata
import uuid

import recuerdos

MAX_MSGS, MAX_HIST, MAX_CHATS, LARGO = 400, 40, 300, 12000
_lock = threading.RLock()
_dir = None
idx = {}                               # id → {"id", "titulo", "puesto", "fijado", "memoria", "t", "creado", "n"}


def norm(t):
    t = "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^\w ]+", " ", re.sub(r"\s+", " ", t)).strip()


def configure(config_dir):
    global _dir
    with _lock:
        _dir = os.path.join(config_dir, "chats")
        idx.clear()
        try:
            with open(os.path.join(_dir, "indice.json"), encoding="utf-8") as f:
                d = json.load(f)
            idx.update({k: v for k, v in d.items() if _id_ok(k) and isinstance(v, dict) and os.path.exists(_ruta(k))})
        except (OSError, ValueError, AttributeError):
            pass
        try:                                                 # el índice se perdió o quedó viejo: se rehace con los archivos
            for n in os.listdir(_dir):
                k = n[:-5]
                if n.endswith(".json") and _id_ok(k) and k not in idx and (c := lee(k)):
                    idx[k] = _ficha(c)
        except OSError:
            pass


def _id_ok(i):
    return bool(re.fullmatch(r"[0-9a-f]{12}", str(i or "")))


def _ruta(i):
    return os.path.join(_dir, i + ".json")


def _escribe(ruta, d):
    os.makedirs(_dir, exist_ok=True)
    tmp = ruta + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(tmp, ruta)


def _ficha(c):
    return {k: c.get(k) for k in ("id", "titulo", "puesto", "fijado", "memoria", "t", "creado")} | {"n": len(c.get("msgs") or [])}


def nuevo(titulo="", memoria=True):
    """Un chat vacío. No ocupa nada hasta que tenga un mensaje."""
    now = time.time()
    return {"id": uuid.uuid4().hex[:12], "titulo": str(titulo or "").strip()[:60], "puesto": bool(titulo), "fijado": False, "memoria": bool(memoria), "t": now, "creado": now, "msgs": [], "hist": []}


def titulo_de(texto):
    """Un nombre corto con lo primero que pidió la persona."""
    t = re.sub(r"\s+", " ", recuerdos.redact(str(texto or ""))).strip()
    t = re.sub(r"^(?:(?:hola|oye|hey|buen[oa]s (?:d[ií]as|tardes|noches)|jarvis|por favor)[\s,.:!]+)+", "", t, flags=re.I)
    t = re.sub(r"https?://\S+", "enlace", t).strip(" ¿?¡!.,:;")
    if len(t) > 46:
        t = t[:46].rsplit(" ", 1)[0].rstrip(" ,.;:") + "…"
    return t[:1].upper() + t[1:] if t else "Conversación"


def anota(c, item):
    """Agrega una línea al chat (sin guardarlo todavía)."""
    txt = recuerdos.redact(str(item.get("text") or ""))[:LARGO]
    if not txt.strip():
        return
    c["msgs"].append({k: str(item.get(k) or "") for k in ("role", "source", "time", "date")} | {"text": txt})
    del c["msgs"][:-MAX_MSGS]
    c["t"] = time.time()
    if not c["puesto"] and item.get("role") == "user" and not c.get("titulo"):
        c["titulo"] = titulo_de(txt)


def guarda(c):
    """Solo se guardan los chats donde la persona dijo algo."""
    if not _dir or not any(m["role"] == "user" for m in c["msgs"]):
        return False
    with _lock:
        d = dict(c, hist=[{"role": m["role"], "content": recuerdos.redact(str(m["content"]))[:LARGO]} for m in c["hist"][-MAX_HIST:] if isinstance(m, dict) and m.get("role") in ("user", "assistant")])
        _escribe(_ruta(c["id"]), d)
        idx[c["id"]] = _ficha(c)
        for i in [x["id"] for x in sorted((x for x in idx.values() if not x["fijado"]), key=lambda x: -x["t"])[MAX_CHATS:]]:
            borra(i)
        _escribe(os.path.join(_dir, "indice.json"), idx)
    return True


def lee(i):
    if not _dir or not _id_ok(i):
        return None
    try:
        with open(_ruta(i), encoding="utf-8") as f:
            c = json.load(f)
        if not isinstance(c, dict) or c.get("id") != i:
            return None
        base = nuevo()
        base.update({k: c[k] for k in base if k in c})
        base["msgs"] = [m for m in base["msgs"] if isinstance(m, dict) and "role" in m and "text" in m]
        base["hist"] = [m for m in base["hist"] if isinstance(m, dict) and "role" in m and "content" in m]
        return base
    except (OSError, ValueError, TypeError):
        return None


def borra(i):
    if not _id_ok(i):
        return False
    with _lock:
        habia = idx.pop(i, None) is not None
        try:
            os.remove(_ruta(i))
            habia = True
        except OSError:
            pass
        if habia:
            _escribe(os.path.join(_dir, "indice.json"), idx)
    return habia


def caduca(dias, ahora=None):
    """Los que llevan más de «dias» sin usarse se borran, menos los fijados. → cuántos."""
    lim = (ahora or time.time()) - dias * 86400
    viejos = [x["id"] for x in list(idx.values()) if not x["fijado"] and x["t"] < lim]
    for i in viejos:
        borra(i)
    return len(viejos)


def orden(x):
    return (not x["fijado"], -x["t"])


def lista(q="", limite=120):
    """Los chats, fijados primero y luego los más recientes. Con «q», los que lo tengan en el nombre o en lo que se habló."""
    xs = sorted(idx.values(), key=orden)
    pal = norm(q).split()
    if not pal:
        return [dict(x) for x in xs[:limite]]
    out = []
    for x in xs:
        n = norm(x["titulo"])
        if all(p in n for p in pal):
            out.append((0, dict(x)))
            continue
        c = lee(x["id"])
        m = next((m for m in reversed((c or {}).get("msgs") or []) if all(p in norm(m["text"]) for p in pal)), None)
        if m:
            out.append((1, dict(x, pista=_pista(m["text"], pal[0]))))
    return [x for _, x in sorted(out, key=lambda z: z[0])][:limite]


def _pista(texto, palabra):
    t = re.sub(r"\s+", " ", texto)
    plano = "".join(c if len(c) == 1 else c[0] for c in (unicodedata.normalize("NFD", ch.lower())[0] if ch.strip() else " " for ch in t))
    i = max(0, plano.find(palabra))
    a = max(0, i - 30)
    return ("…" if a else "") + t[a:a + 90].strip() + ("…" if a + 90 < len(t) else "")


_VACIAS = {"el", "la", "los", "las", "de", "del", "sobre", "chat", "conversacion", "charla", "un", "una", "mi", "que", "y", "en", "con"}


def busca(nombre):
    """El chat que mejor calza con lo que dijo la persona («el de los trámites»)."""
    pal = [w for w in norm(nombre).split() if w not in _VACIAS]
    if not pal:
        return None
    mejor = None
    for x in idx.values():
        n = norm(x["titulo"]).split()
        pts = sum(1 if p in n else .8 if any(w[:5] == p[:5] for w in n if len(p) > 4) else 0 for p in pal) / len(pal)
        if pts >= .6 and (not mejor or (pts, x["t"]) > mejor[:2]):
            mejor = (pts, x["t"], x["id"])
    return dict(idx[mejor[2]]) if mejor else None


# ------------------------------------------------------------------ lo que se dice
_J = r"^(?:jarvis )?(?:por favor )?"
_CH = r"(?:chat|conversacion|charla)"
_ORD = [
    ("nuevo", re.compile(_J + rf"(?:abre|abreme|crea|creame|inicia|empieza|empecemos|comienza|haz|quiero|dame)?(?: con)? ?(?:un |una |otro |otra )?(?:(?:nuev[oa] {_CH})|(?:{_CH} (?:nuev[oa]|aparte))|(?:otr[oa] {_CH}))(?: (?:sobre|para|de|del|llamad[oa]|que se llame) (.+))?$")),
    ("lista", re.compile(_J + rf"(?:(?:muestra|muestrame|abre|abreme|ver|cuales son|dime)(?: (?:todos|todas))? )?(?:mis|los|las) (?:chats|conversaciones|charlas)(?: guardad[oa]s| anteriores)?$")),
    ("nombra", re.compile(_J + rf"(?:renombra|nombra|llama|ponle nombre a|ponle|cambia el nombre (?:de|a|del)) ?(?:a )?(?:este |esta |el |la |al )?(?:{_CH} )?(?:nombre )?(?:actual )?(?:como |a |por )?(.+)$")),
    ("fija", re.compile(_J + rf"fija (?:este|esta|el|la) {_CH}(?: (?:de|del|sobre) (.+))?$")),
    ("suelta", re.compile(_J + rf"(?:desfija|suelta|quita de fijados) (?:este|esta|el|la) {_CH}(?: (?:de|del|sobre) (.+))?$")),
    ("borra", re.compile(_J + rf"(?:borra|elimina) (?:este|esta|el|la) {_CH}(?: (?:de|del|sobre) (.+))?$")),
    ("sin", re.compile(_J + rf"(?:no uses (?:mi|tu|la) memoria|sin (?:mi |tu |la )?memoria|apaga (?:mi |tu |la )?memoria|olvida quien soy)(?: en (?:este|esta) {_CH})?$")),
    ("con", re.compile(_J + rf"(?:usa (?:mi|tu|la) memoria|vuelve a usar (?:mi|tu|la) memoria|prende (?:mi |tu |la )?memoria)(?: en (?:este|esta) {_CH})?$")),
    ("abre", re.compile(_J + rf"(?:abre|abreme|ve|vuelve|volvamos|regresa|cambia|pasa|sigamos con|retoma|busca) ?(?:al?|con)? ?(?:el |la |al )?{_CH} (?:de |del |sobre |donde hablamos de |en que hablamos de |llamad[oa] )(.+)$")),
]


def orden_de(t):
    """→ (qué, dato) o None."""
    n = norm(t)
    for k, rx in _ORD:
        m = rx.match(n)
        if m:
            if k == "nombra" and not re.search(rf"\b{_CH}\b", n):
                return None                                  # «llama a Pedro» no es un chat
            return k, (m.group(1) or "").strip() if m.re.groups else ""
    return None


def tal_cual(texto, dato):
    """El dato como lo escribió la persona (con tildes y mayúsculas)."""
    n = len(dato.split())
    w = re.sub(r"[¿?¡!.,;:]+(?=\s|$)", "", str(texto)).split()
    return " ".join(w[-n:]) if n and norm(" ".join(w[-n:])) == dato else dato
