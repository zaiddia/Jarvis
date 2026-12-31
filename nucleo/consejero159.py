"""12.159: una pista discreta de qué usar para lo que estás pidiendo, y la salud de cada IA en el menú de la IA.

La pista sale encima de donde escribes (o unos segundos después de decirlo en voz alta), una a la vez, sin sonido. Si la cierras tres veces en
el mismo tipo de trabajo, no vuelve a salir para eso. No manda nada a internet: decide aquí. La lógica está en consejero.py.
"""
import threading
import time

import consejero as CO
from nucleo import J
from nucleo import auto155 as A155

co159 = {"no": {}, "una": {}}
_O159 = "SUGERENCIA"


def _listas159(texto=""):
    """Las IA de internet que pueden contestar ahora mismo. Con nombres de estudiantes, ninguna de servidores en China."""
    if J.is_offline():
        return set()
    ls = {p for p in A155._con_cupo155() if not J.PROVIDERS[p].get("manual")}
    return ls - {"zai", "sensenova", "kimi", "deepseek"} if texto and J.privacy_names_in(texto) else ls


def _antigravity159():
    try:
        return bool(J.gy133_exe())
    except Exception:                                       # noqa: BLE001
        return False


def _calladas159():
    return [k for k in str(J.settings.get("guide_mute") or "").split(",") if k]


def co159_mira(texto):
    if not J.settings.get("guide_on", True) or J.lk_locked() or J.is_offline():
        return None
    ls = _listas159(texto)
    return CO.consejo(texto, J.settings.get("ai_provider", ""), ls, {p: J.PROVIDERS[p]["short"] for p in ls}, _antigravity159(), _calladas159())


@J.socketio.on("consejo159")
def handle_consejo159(data=None):
    return co159_mira(str((data or {}).get("texto") or "")[:600]) or {}


@J.socketio.on("consejo159_no")
def handle_consejo159_no(data=None):
    """Cerraste la pista. A la tercera, para ese trabajo no vuelve a salir."""
    k = str((data or {}).get("k") or "")
    if k not in [t[0] for t in CO.TRABAJOS] + ["varias", "recordar"]:
        return {}
    co159["no"][k] = co159["no"].get(k, 0) + 1
    if co159["no"][k] < 3 or k in _calladas159():
        return {}
    J.apply_settings({"guide_mute": ",".join([*_calladas159(), k])})
    return {"msg": ("No te vuelvo a ofrecer recordatorios." if k == "recordar" else "No te lo vuelvo a sugerir para eso.") + " Se enciende otra vez con «sugiéreme qué usar»."}


@J.socketio.on("consejo159_usa")
def handle_consejo159_usa(data=None):
    """«Usarla esta vez»: solo esta petición va con esa IA; la que tienes elegida no cambia."""
    d = data or {}
    txt, ia = str(d.get("texto") or "").strip()[:1000], str(d.get("ia") or "")
    if not txt or ia not in _listas159(txt):
        return {"ok": False, "msg": "Esa IA no está lista ahora."}
    co159["una"][txt] = (ia, time.time())
    J.log_terminal(txt, "USUARIO")
    J.submit_command(txt, "texto")
    return {"ok": True}


def co159_empieza(texto):
    """Al empezar una orden: ¿la pediste con una IA en particular?"""
    v = co159["una"].pop(str(texto).strip(), None)
    J._tl.ia159 = v[0] if v and time.time() - v[1] < 120 else ""


def co159_cfg():
    """La IA que pediste para esta orden, si sigue lista (si se llenó, sigue la de siempre)."""
    p = getattr(J._tl, "ia159", "")
    if not p or J.is_offline() or J.c73_is_down(p) or p == J.settings.get("ai_provider"):
        return None
    return dict(J._ai_cfg({"ai_provider": p}), auto="nube:" + p)


def co159_voz(texto):
    """Lo dijiste en voz alta: la pista sale un momento en el HUD, después de que Jarvis empiece."""
    try:
        c = co159_mira(texto)
        if c:
            threading.Timer(1.2, lambda: J.socketio.emit("consejo159", {**c, "texto": texto})).start()
    except Exception as e:                                  # noqa: BLE001
        J.note_error(_O159, e)


# ============================================================================ LA SALUD DE CADA IA
_POR = {"quota": "sin cupo", "server": "no respondía", "net": "sin conexión", "key": "clave rechazada", "perm": "sin permiso", "balance": "sin saldo", "region": "no disponible en tu país", "model": "sin ese modelo", "config": "mal configurada"}


def co159_salud():
    """{"nube:gemini": {"e": "lista" | "descansa", "t": "1,2 s", "para": …}}"""
    now, out = time.time(), {}
    for p in J.c73_keys():
        s = J.au155["seg"].get((p, "charla")) or J.au155["seg"].get((p, "orden"))
        t = J.c73["down"].get(p, 0)
        if t > now:
            m = int((t - now) / 60) + 1
            out["nube:" + p] = {"e": "descansa", "t": f"{_POR.get(J.c73['why'].get(p), 'descansa')} · vuelve en {m} min" if m < 60 else f"{_POR.get(J.c73['why'].get(p), 'descansa')} · vuelve en {round(m / 60)} h"}
        else:
            out["nube:" + p] = {"e": "lista", "t": (f"{s[0]:.1f} s".replace(".", ",") if s else ""), "para": CO.BUENA_PARA.get(p, "")}
    return out


def consejero159_voice(text, t):
    o = CO.orden(text)
    if not o:
        return False
    if o[0] == "no":
        J.apply_settings({"guide_on": False})
        J.reply("Listo, no te sugiero más qué usar. Para volver di «sugiéreme qué usar».", _O159)
        return True
    if o[0] == "si":
        co159["no"].clear()
        J.apply_settings({"guide_on": True, "guide_mute": ""})
        J.reply("Listo: cuando haya algo mejor para lo que pides, te lo muestro encima de donde escribes.", _O159)
        return True
    ls = _listas159()
    k = CO.trabajo("haz " + o[1])
    if not k:
        return False
    orden = next((ia for q, _n, _r, ia in CO.TRABAJOS if q == k), ())
    ia = next((p for p in orden if p in ls), "")
    h = CO.herramienta(k, "haz " + o[1], _antigravity159())
    m = [f"De las que tienes listas, para eso conviene {J.PROVIDERS[ia]['short']}." if ia else "", f"En Jarvis te sirve «{h[0]}»: di «{h[1][:90]}»." if h else ""]
    if not any(m):
        return False
    J.reply(" ".join(x for x in m if x), _O159)
    return True


__all__ = ["co159", "co159_mira", "co159_empieza", "co159_cfg", "co159_voz", "co159_salud", "handle_consejo159", "handle_consejo159_no", "handle_consejo159_usa", "consejero159_voice"]
