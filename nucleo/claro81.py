"""12.81: respuestas con dibujo y dictado limpio.

  · Respuestas con dibujo: si la respuesta compara cantidades, recorre fechas o explica pasos, el HUD y el proyector
    muestran barras, una línea de tiempo o tarjetas numeradas. La IA solo manda los datos; Jarvis dibuja.
    «Respuestas sin dibujos» · «respuestas con dibujos».
  · Dictado limpio: quita «eh», «em», «este…» y las palabras repetidas; entiende «coma», «punto», «punto y seguido»,
    «punto y aparte», «punto y coma» y «signo de pregunta», y pone mayúscula al empezar cada frase.
    «Dictado tal cual» · «dictado limpio» (también mientras dictas).
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import re

import dictadolimpio as DL
from nucleo import J

dl81 = {"start": True}


def dl_text(text):
    """Lo que se escribe al dictar (texto normal): limpio si está activado."""
    if not J.settings.get("dictation_clean", True):
        return text
    out, dl81["start"] = DL.clean(text, dl81["start"])
    return out


def dl_new_paragraph():
    dl81["start"] = True


def _save():
    try:
        J.save_settings_file()
    except OSError:
        pass


_DL_RAW = re.compile(r"^(?:jarvis\s+)?(?:dictado|dicta|escribe)\s+(?:tal cual|literal|sin limpiar|exacto)$|"
                     r"^(?:jarvis\s+)?(?:desactiva|apaga|quita)\s+(?:el\s+)?dictado limpio$")
_DL_CLEAN = re.compile(r"^(?:jarvis\s+)?(?:(?:activa|pon|prende)\s+(?:el\s+)?)?dictado limpio$")
_VIS_OFF = re.compile(r"^(?:jarvis\s+)?(?:respuestas|responde|contesta)\s+sin\s+(?:dibujos?|graficas?|graficos?)$|"
                      r"^(?:jarvis\s+)?(?:no (?:me )?(?:dibujes|pongas (?:dibujos|graficas)) en las respuestas)$|"
                      r"^(?:jarvis\s+)?(?:desactiva|apaga|quita)\s+(?:las\s+)?respuestas con (?:dibujo|dibujos|graficas)$")
_VIS_ON = re.compile(r"^(?:jarvis\s+)?(?:respuestas|responde|contesta)\s+con\s+(?:dibujos?|graficas?|graficos?)$|"
                     r"^(?:jarvis\s+)?(?:activa|prende|pon)\s+(?:las\s+)?respuestas con (?:dibujo|dibujos|graficas)$")


def dl_toggle(t):
    """«dictado tal cual» / «dictado limpio». → texto de la respuesta o None."""
    if _DL_RAW.match(t):
        J.settings["dictation_clean"] = False
        _save()
        return "Dictado tal cual: escribo exactamente lo que digo. Para volver: «dictado limpio»."
    if _DL_CLEAN.match(t):
        J.settings["dictation_clean"] = True
        dl81["start"] = True
        _save()
        return ("Dictado limpio: quito «eh», «em» y las palabras repetidas, y entiendo «coma», «punto», «punto y aparte» "
                "y «signo de pregunta».")
    return None


def claro81_voice(text, t):
    msg = dl_toggle(t)
    if msg:
        J.reply(msg, "DICTADO")
        return True
    if _VIS_OFF.match(t):
        J.settings["visual_answers"] = False
        _save()
        J.reply("Listo: respuestas solo con texto. Para volver: «respuestas con dibujos».", "IA")
        return True
    if _VIS_ON.match(t):
        J.settings["visual_answers"] = True
        _save()
        J.reply("Listo: cuando compare cantidades, fechas o pasos, te lo muestro también con barras, línea de tiempo o tarjetas.", "IA")
        return True
    return False


__all__ = ["dl81", "dl_text", "dl_new_paragraph", "dl_toggle", "claro81_voice", "_DL_RAW", "_DL_CLEAN", "_VIS_OFF", "_VIS_ON"]
