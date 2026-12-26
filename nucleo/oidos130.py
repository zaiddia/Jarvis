"""12.130: «no me escuchas» (escrito o dicho): Jarvis revisa todo lo que puede dejarlo sordo, arregla lo que pueda y dice qué encontró.

También vigila el micrófono: si queda totalmente mudo un minuto (se cambió de audífonos, se desconectó), lo vuelve a abrir solo.
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import re
import time

from nucleo import J

oi130 = {"t": 0.0, "pico": 0.0, "pico_t": 0.0, "cero": 0.0, "reabrio": 0.0, "oido": "", "oido_t": 0.0}
_OI130 = re.compile(r"^(?:jarvis )?(?:(?:por ?que )?no me (?:escuchas?|oyes?|oye|escucha)(?: jarvis| nada| bien)*|(?:por ?que )?(?:no|ya no) (?:me )?(?:estas )?(?:escuchando|oyendo)(?:me)?|me (?:escuchas|oyes|estas escuchando)|"
                    r"(?:revisa|prueba|arregla) (?:el |tu |mi )?(?:microfono|oido)|estas sord[oa])$")


def oi130_nivel(peak):
    """Lo llama la escucha con cada trozo del micrófono."""
    now = time.time()
    oi130["t"] = now
    if peak >= oi130["pico"] or now - oi130["pico_t"] > 20:
        oi130["pico"], oi130["pico_t"] = peak, now
    if peak > 0:
        oi130["cero"] = 0.0
        return
    oi130["cero"] = oi130["cero"] or now                 # ni un ruidito: ese micrófono no está entregando sonido
    if now - oi130["cero"] > 60 and now - oi130["reabrio"] > 300:
        oi130.update(cero=0.0, reabrio=now)
        J.log_terminal("El micrófono lleva un minuto totalmente mudo: lo vuelvo a abrir.", "AUDIO")
        J.mic_restart.set()


def oi130_revisar():
    """→ (lo que arregló, lo que tienes que hacer tú, cómo está)."""
    hice, tu, now = [], [], time.time()
    if J.alto124["on"]:
        tu.append("estoy en parada de emergencia: di o escribe «reanuda»")
    if not J.settings["mic_enabled"]:
        J.apply_settings({"mic_enabled": True})
        hice.append("encendí el micrófono, que estaba apagado")
    elif J.state.get("mic") == "error":
        J.mic_restart.set()
        tu.append("no pude abrir el micrófono: revisa que esté conectado y elígelo en Ajustes › Micrófono. Mira también Windows › Privacidad › Micrófono")
    elif oi130["t"] and now - oi130["t"] > 6 and not J.live.get("active"):
        J.mic_restart.set()
        tu.append("el micrófono dejó de responder: desconéctalo y vuelve a conectarlo, o reinicia Jarvis")
    elif oi130["t"] and oi130["pico"] < 0.004:
        J.mic_restart.set()
        tu.append("el micrófono casi no entrega sonido: mira que no esté silenciado (botón o tecla de silencio) y que en Ajustes › Micrófono esté el que usas")
    if J.dk129["on"]:
        J.dk129.update(on=False, raw=bytearray(), libre=False)
        J.dk129["listo"].set()
        J.socketio.emit("dictation", {"on": False})
        hice.append("cerré el dictado de Ctrl+Alt+D, que estaba abierto")
    if J.dictation_on.is_set():
        J._set_dictation(False)
        hice.append("cerré el modo dictado, que escribía lo que decías en vez de obedecerlo")
    if J.vz129["aprende"]:
        J.vz129["aprende"] = None
        hice.append("salí de «aprende mi voz», que había quedado a medias")
    if J.vz129_on() and any(now - x[0] < 900 for x in J.vz129["rechazos"]):
        J.apply_settings({"voice_only": False})
        hice.append("apagué «solo tu voz», porque no te estaba reconociendo. Para volver a usarlo di «aprende mi voz» con este micrófono")
    if J.settings["mic_sensitivity"] > 15:
        J.apply_settings({"mic_sensitivity": 0})
        hice.append("quité el filtro de sonidos flojos, que podía estar descartando tu voz")
    if J.video_mic_muted():
        tu.append("hay un video sonando en el HUD y mientras suena no escucho: ciérralo")
    if J.settings["require_hotkey"]:
        tu.append("tienes puesto que solo escuche después de Ctrl+Alt+Espacio (Ajustes › Micrófono)")
    est = []
    if oi130["oido_t"] and now - oi130["oido_t"] < 3600:
        m = int((now - oi130["oido_t"]) / 60)
        est.append(f"Lo último que oí fue «{oi130['oido'][:70]}», hace {'menos de un minuto' if m < 1 else f'{m} min'}")
    return hice, tu, est


def oidos130_voice(text, t):
    if not _OI130.match(t):
        return False
    if getattr(J._tl, "via", None) in ("enlace", "mcp", "tarea") or getattr(J._tl, "encargo", None) is not None:
        return False
    hice, tu, est = oi130_revisar()
    msg = ("Ya arreglé esto: " + "; ".join(hice) + ". " if hice else "") + ("Falta algo de tu lado: " + "; ".join(tu) + ". " if tu else "")
    if not hice and not tu:
        msg = "El micrófono funciona y no encuentro nada que me impida escucharte. "
    msg += (est[0] + ". " if est else "")
    if not tu:
        msg += "Prueba diciendo «Jarvis, ¿qué hora es?»."
    J.reply(msg.strip(), "MICRÓFONO")
    return True


__all__ = ["oi130", "oi130_nivel", "oi130_revisar", "oidos130_voice"]
