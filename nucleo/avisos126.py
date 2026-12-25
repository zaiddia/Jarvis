"""12.126: Jarvis aprende cuándo interrumpirte. Lo que cuenta por su cuenta se dice ya, se deja para el resumen o solo va a
la campana, según lo que haces cuando te avisa. Reglas en interrumpir.py.

«No me avises de las pausas» · «avísame siempre del pico y placa» · «deja la lluvia para el resumen» · «eso no me sirve» ·
«¿qué avisos guardaste?» · «¿por qué me avisaste?» · «¿qué aprendiste de mis avisos?».
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import os
import re
import threading
import time

import interrumpir as IN
from nucleo import J

av126 = {"tema": "", "t": 0.0, "hasta": 0.0, "porque": "", "resumen": ""}


def av126_ok(text, tema):
    """¿Se dice ahora? Si no, ya quedó guardado (en el resumen o en la campana)."""
    if not J.settings.get("notice_learn", True):
        return True
    que, porque = IN.decidir(tema, text)
    if que == "ya":
        IN.dicho(tema, text)
        av126.update(tema=tema, t=time.time(), hasta=time.time() + 6 + len(str(text)) / 13, porque=porque)
        _campana126(text, tema)
        return True
    J.log_terminal(f"Aviso sin interrumpir ({porque}): {text}", "AVISOS")
    if porque != "ya te lo había dicho hoy":
        _campana126(text, tema)
        if que == "resumen":
            IN.guardar(tema, text)
    return False


def _campana126(text, tema):
    it = J.notice_add(text, "aviso", tema)
    if it:
        it["tema"] = tema                               # en la campana sale «Me sirve / No me sirve»


def av126_notify(tema, text, origin="AVISOS"):
    """Como notify, para lo que Jarvis cuenta por su cuenta."""
    if av126_ok(text, tema):
        J.notify(text, origin)


def av126_cut():
    """Lo callaste mientras te contaba algo por su cuenta: ese tema interesa menos."""
    if av126["tema"] and time.time() < av126["hasta"]:
        tema, av126["tema"], av126["hasta"] = av126["tema"], "", 0.0
        msg = IN.opinar(tema, False)
        if msg:
            J.notice_add(msg + f" Si no estás de acuerdo, di «avísame siempre de {IN.nombre(tema)}».", "aviso", "AVISOS")


def av126_rate(tema, sirve):
    if tema not in IN.TEMAS:
        return ""
    return IN.opinar(tema, bool(sirve), 1.5) or ("Anotado: te sirve." if sirve else "Anotado: no te sirve.")


@J.socketio.on("notice_rate")
def handle_notice_rate(data=None):
    d = data or {}
    return {"ok": True, "msg": av126_rate(str(d.get("tema") or ""), d.get("sirve"))}


def av126_digest(auto=False):
    msg = IN.resumen()
    if msg:
        (J.notify if auto else J.reply)(msg, "AVISOS")
    return bool(msg)


def av126_tick(now=None):
    now = now or datetime.datetime.now()
    mark = IN.toca_resumen(now, J.settings.get("notice_digest", ""), av126["resumen"])
    if not mark or not IN.data["cola"] or J.dnd_reason() or J.in_quiet_hours():
        return False
    av126["resumen"] = mark
    return av126_digest(auto=True)


def _av126_worker():
    while True:
        time.sleep(60)
        try:
            av126_tick()
        except Exception as e:                          # noqa: BLE001
            J.note_error("AVISOS", e)


_AV_SET126 = re.compile(r"^(?:jarvis\s+)?(?:(no me (?:avises|hables|digas nada)|deja de avisarme|no quiero avisos)|(avisame|dime) siempre|(?:deja|pon|manda|guarda) (?:los avisos de )?(?=.+ (?:para|en) el resumen))\s*(?:mas )?(?:de |del |sobre )?(.+?)(?: (?:para|en) el resumen)?$")
_AV_BAD126 = re.compile(r"^(?:jarvis\s+)?(?:eso no me (?:sirve|interesa)|no me (?:avises|digas) (?:mas )?(?:de )?eso|ese aviso no me sirve)$")
_AV_GOOD126 = re.compile(r"^(?:jarvis\s+)?(?:(?:eso|ese aviso) (?:si )?me sirve|buen aviso|gracias por avisar(?:me)?)$")
_AV_Q126 = re.compile(r"^(?:jarvis\s+)?(?:(?:que|cuales) avisos (?:guardaste|me guardaste|tienes guardados)|(?:dame|dime) el resumen de avisos|resumen de avisos)$")
_AV_WHY126 = re.compile(r"^(?:jarvis\s+)?por que me (?:avisaste|interrumpiste|dijiste eso)$")
_AV_LEARN126 = re.compile(r"^(?:jarvis\s+)?que (?:aprendiste|has aprendido) (?:de|sobre) mis avisos$")


def avisos126_voice(text, t):
    if _AV_Q126.match(t):
        if not av126_digest():
            J.reply("No tengo avisos guardados.", "AVISOS")
        return True
    if _AV_WHY126.match(t):
        J.reply(f"Porque {av126['porque']}. Es sobre {IN.nombre(av126['tema'] or IN.data['dichos'][-1]['tema'])}." if IN.data["dichos"] and av126["porque"] else
                "No te he avisado de nada por mi cuenta en este rato.", "AVISOS")
        return True
    if _AV_LEARN126.match(t):
        ch = [f"{IN.nombre(k)}: {IN.MODOS[v['modo']]}, porque lo pediste" if v.get("modo") else f"{IN.nombre(k)}: " + {"resumen": "va al resumen", "callado": "solo va a la campana"}[IN.aprendido(k)]
              for k, v in IN.data["temas"].items() if v.get("modo") or IN.aprendido(k) != "ya"]
        J.reply("; ".join(ch).capitalize() + "." if ch else "Todavía nada: por ahora te aviso de todo en el momento.", "AVISOS")
        return True
    bad = _AV_BAD126.match(t)
    if (bad or _AV_GOOD126.match(t)) and av126["tema"] and time.time() - av126["t"] < 600:
        J.reply(av126_rate(av126["tema"], not bad), "AVISOS")
        return True
    m = _AV_SET126.match(t)
    if m:
        tema = IN.reconocer(m.group(3))
        if not tema:
            return False
        modo = "nunca" if m.group(1) else "siempre" if m.group(2) else "resumen"
        IN.elegir(tema, modo)
        J.reply(f"Listo, {IN.nombre(tema)}: " + {"nunca": "ya no te lo digo; queda en la campana.", "siempre": "te aviso siempre en el momento.", "resumen": "va al resumen de avisos."}[modo], "AVISOS")
        return True
    return False


def avisos126_start():
    IN.configure(os.path.join(J.CONFIG_DIR, "interrupciones.json"))
    threading.Thread(target=_av126_worker, daemon=True, name="avisos-resumen").start()


__all__ = ["av126", "av126_ok", "av126_notify", "av126_cut", "av126_rate", "handle_notice_rate", "av126_digest", "av126_tick", "avisos126_voice", "avisos126_start"]
