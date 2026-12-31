"""12.160: «el viernes tengo que entregar el informe» → una tarjeta: «¿Te lo recuerdo?». No guarda nada hasta que lo aceptas, y no usa IA ni internet.
La lógica está en recordable.py; la tarjeta, en static/js/consejero.js. Los nombres globales se usan como J.<nombre>."""
import threading
import time

import recordable as RE
from nucleo import J

ra160 = {"p": None, "hasta": 0.0}


def ra160_oye(texto):
    """Después de que digas o escribas algo en el computador. Sale cuando Jarvis ya empezó a responder."""
    try:
        if not J.settings.get("remind_offer", True) or getattr(J._tl, "remote", False) or J.dictation_on.is_set() or J.ip87["on"] or \
                "recordar" in str(J.settings.get("guide_mute") or "").split(","):
            return
        p = RE.propone(texto)
        if not p:
            return
        ra160.update(p=p, hasta=time.time() + 180)
        threading.Timer(1.5, lambda: J.socketio.emit("recuerda160", p)).start()
    except Exception as e:                                  # noqa: BLE001
        J.note_error("RECORDATORIO", e)


def recuerda160_voice(text, t):
    i = RE.acepta(text)
    if i is None or not ra160["p"] or time.time() > ra160["hasta"]:
        return False
    op = ra160["p"]["opciones"]
    ra160.update(p=None)
    J.socketio.emit("recuerda160", {})
    return J.notes_voice(op[min(i, len(op) - 1)]["orden"], J.normalize(op[min(i, len(op) - 1)]["orden"]))


__all__ = ["ra160", "ra160_oye", "recuerda160_voice"]
