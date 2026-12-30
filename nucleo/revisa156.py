"""12.156: las automatizaciones y tareas programadas se revisan solas, y el «shhh» que calla a Jarvis.

«Revisa mis automatizaciones» · «eso no me sirve» · «deja la automatización como estaba». Una propuesta al día como mucho, y nada
cambia sin tu «sí». La lógica está en autorevisa.py y chist.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import os
import threading
import time

import autorevisa as AR
import flujos as FL
import tareas
from nucleo import J

rv156 = {"k": "", "t": 0.0, "hasta": 0.0, "dia": "", "ult": ""}
ch156 = {"oido": None, "roto": False}


# ============================================================================ CÓMO LE VA A CADA UNA
def rv156_corrio(k, ok, texto, dicho=""):
    """La llaman las automatizaciones y las tareas al terminar. dicho: lo que se oyó (para saber si lo callas)."""
    try:
        aus = J._idle_seconds() > 1200
    except Exception:                                   # noqa: BLE001
        aus = False
    AR.corrio(k, ok, texto, aus)
    if dicho:
        rv156.update(k=k, t=time.time(), hasta=time.time() + 6 + len(dicho) / 13)


def rv156_corte():
    """Lo callaste mientras contaba el resultado de una automatización."""
    if rv156["k"] and time.time() < rv156["hasta"]:
        AR.opina(rv156["k"], False)
        rv156["hasta"] = 0.0


def rv156_filtra(k, filtro, texto):
    """¿Se avisa? filtro: "" siempre · "urgente" · "cambia" (si dice algo distinto)."""
    return not (filtro == "urgente" and not AR.urgente(texto) or filtro == "cambia" and AR.repetido(k, texto))


def _vivas156():
    out = {}
    cel = J.telegram_ready() or J.whatsapp_ready()
    for x in FL.data["flujos"]:
        if not x["on"]:
            continue
        av = [a for a in x["haz"] if a["tipo"] == "avisar"]
        p = {"pausar"}
        if av and not any(a.get("filtro") for a in av):
            p |= {"cambia"} | ({"urgente"} if x["si"]["tipo"] in ("correo", "archivo") else set())
        if cel and av and all(a["donde"] == "pc" for a in av):
            p.add("celular")
        out["f:" + x["id"]] = (x["nombre"], p)
    for x in tareas.tasks:
        if x.get("activa", True):
            out["t:" + x["id"]] = (x["orden"], {"pausar"} | (set() if x.get("filtro") else {"cambia"}) | ({"celular"} if cel and x.get("entrega") == "voz" else set()))
    return out


def rv156_mira(ahora=None):
    """→ [(nombre, propuesta)]"""
    v = _vivas156()
    out = [(n, AR.propone(k, p, ahora)) for k, (n, p) in v.items()]
    return [(n, p) for n, p in out if p]


def rv156_aplica(p):
    """Hace el cambio que aprobaste y guarda cómo estaba."""
    tipo, _, i = p["k"].partition(":")
    if tipo == "f":
        x = FL.busca(i)
        if not x:
            return False
        AR.data["antes"][p["k"]] = {k: x[k] for k in ("on", "haz")}
        y = dict(x, haz=[dict(a) for a in x["haz"]])
        for a in y["haz"]:
            if a["tipo"] == "avisar":
                if p["que"] in ("urgente", "cambia"):
                    a["filtro"] = p["que"]
                elif p["que"] == "celular":
                    a["donde"] = "celular"
        if p["que"] == "pausar":
            y["on"] = False
        FL.pon(y)
        J.socketio.emit("flujos154_cambio", {})
    else:
        x = next((t for t in tareas.tasks if t["id"] == i), None)
        if not x:
            return False
        AR.data["antes"][p["k"]] = {k: x.get(k, "") for k in ("activa", "entrega", "filtro")}
        if p["que"] == "pausar":
            x["activa"] = False
        elif p["que"] == "celular":
            x["entrega"] = "celular"
        else:
            x["filtro"] = p["que"]
        tareas.save()
    AR.data["veces"].pop(p["k"], None)                  # con el cambio se empieza a contar de nuevo
    rv156["ult"] = p["k"]
    AR.save()
    return True


def rv156_vuelve():
    k = rv156["ult"] or next(reversed(AR.data["antes"]), "")
    a = AR.data["antes"].pop(k, None)
    if not a:
        return ""
    i, rv156["ult"] = k[2:], ""
    AR.save()
    if k.startswith("f:"):
        x = FL.busca(i)
        if not x:
            return ""
        FL.pon(dict(x, **a))
        J.socketio.emit("flujos154_cambio", {})
        return x["nombre"]
    x = next((t for t in tareas.tasks if t["id"] == i), None)
    if not x:
        return ""
    x.update(a)
    tareas.save()
    return x["orden"]


def _propone156(nombre, p, callado=False):
    msg = f"«{nombre}» {p['porque']}. Propongo {AR.DICE[p['que']]}."

    def ok():
        J.reply("Listo, cambiada. Si no te gusta, di «deja la automatización como estaba»." if rv156_aplica(p) else "Esa ya no existe.", "AUTOMATIZACIÓN")

    def no():
        AR.rechaza(p)
        J.reply("Vale, la dejo igual.", "AUTOMATIZACIÓN")
    J.request_approval("automatizacion", f"Mejorar «{nombre[:60]}»", msg, on_ok=ok, on_no=no, ttl=16 * 3600 if callado else 1800, quiet=callado, say=msg + " ¿Lo hago? Di «sí» o «no».")
    return msg


def rv156_tick(ahora=None):
    """Una propuesta al día como mucho, sin interrumpir: queda en la bandeja de aprobaciones."""
    ahora = ahora or datetime.datetime.now()
    hoy = ahora.date().isoformat()
    if rv156["dia"] == hoy or not 8 <= ahora.hour < 20 or not J.settings.get("auto_review", True):
        return ""
    AR.limpia(set("f:" + x["id"] for x in FL.data["flujos"]) | set("t:" + x["id"] for x in tareas.tasks))
    ps = rv156_mira(ahora)
    if not ps:
        return ""
    rv156["dia"] = hoy
    return _propone156(*ps[0], callado=True)


def _rv_ciclo156():
    time.sleep(300)
    while True:
        try:
            m = rv156_tick()
            if m:
                J.notice_add(m + " Está en tu bandeja para que lo apruebes.", "aviso", "AUTOMATIZACIÓN")
        except Exception as e:                          # noqa: BLE001
            J.note_error("AUTOMATIZACIÓN", e)
        time.sleep(1800)


# ============================================================================ «SHHH»
def ch156_oye(data):
    """¿Acabas de hacer «shhh»? Se llama con cada pedazo de audio mientras Jarvis habla."""
    if ch156["roto"] or not J.settings.get("shh_stop", True):
        return False
    try:
        if ch156["oido"] is None:
            import chist
            ch156["oido"] = chist.Oido()
        return ch156["oido"].feed(data)
    except Exception as e:                              # noqa: BLE001  (sin numpy: no se usa)
        ch156["roto"] = True
        J.log_terminal(f"No puedo reconocer el «shhh» en este equipo: {e}", "AVISO")
        return False


def ch156_calla(data):
    """→ True si se calló por un «shhh»."""
    if not ch156_oye(data):
        return False
    J.log_terminal("Me callé: oí un «shhh».", "VOZ")
    J.stop_speech(log=False)
    J.av126_cut()
    rv156_corte()
    return True


def ch156_reset():
    if ch156["oido"] is not None:
        ch156["oido"].reset()


# ============================================================================ VOZ
def revisa156_voice(text, t):
    p = AR.pide(t)
    if not p:
        return False
    if p in ("mal", "bien"):
        if not rv156["k"] or time.time() - rv156["t"] > 600 or J.av126["t"] > rv156["t"]:
            return False                                # habla de otro aviso
        AR.opina(rv156["k"], p == "bien")
        J.reply("Anotado: te sirve." if p == "bien" else "Anotado. Si se repite, te propongo cambiarla.", "AUTOMATIZACIÓN")
        return True
    if p == "vuelve":
        n = rv156_vuelve()
        J.reply(f"Dejé «{n}» como estaba." if n else "No le he cambiado nada a tus automatizaciones.", "AUTOMATIZACIÓN")
        return True
    v = _vivas156()
    ps = rv156_mira()
    if ps:
        _propone156(*ps[0])
        return True
    if not v:
        J.reply("No tienes automatizaciones ni tareas programadas encendidas. Prueba con «cuando llegue un correo de la coordinadora, resúmelo y avísame».", "AUTOMATIZACIÓN")
        return True
    n = sum(1 for k in v if len(AR.data["veces"].get(k) or []) < AR.MINIMO)
    J.reply(f"Revisé {len(v)} y no hay nada que cambiar." + (f" De {n} todavía tengo pocas veces para opinar: necesito al menos {AR.MINIMO}." if n else ""), "AUTOMATIZACIÓN")
    return True


def revisa156_start():
    AR.configure(os.path.join(J.CONFIG_DIR, "revision_automatizaciones.json"))
    threading.Thread(target=_rv_ciclo156, daemon=True, name="revisar-automatizaciones").start()


__all__ = ["rv156", "rv156_corrio", "rv156_corte", "rv156_filtra", "rv156_mira", "rv156_aplica", "rv156_vuelve", "rv156_tick", "ch156", "ch156_oye", "ch156_calla", "ch156_reset",
           "revisa156_voice", "revisa156_start"]
