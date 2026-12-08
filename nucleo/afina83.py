"""12.83: Jarvis entiende mejor.

  1. Preguntas de concepto («¿qué es el clima organizacional?», «¿para qué sirve el correo electrónico?») se
     responden; ya no las toma el clima, el correo, los recordatorios ni el calendario.
  2. Activaciones por error: hablar DE Jarvis («le preguntaron a Jarvis…») o decir «el asistente de coordinación» ya
     no lo despierta. Si igual se activa: «no te hablaba a ti» lo calla; si una palabra lo despierta seguido por error,
     te propone quitarla.
  3. «¿Cuántos días faltan para vacaciones?», «¿cuándo volvemos a clases?»: con tu calendario escolar o, si no tiene
     recesos, con el oficial de Cali.
  4. «¿Qué hay en mi pantalla?» la mira (antes solo «la pantalla»).
La lógica pura está en afinar.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import json
import os
import re
import time

import afinar as AF
import calendario_cali as CC
import festivos
from nucleo import J

af83 = {"wake": "", "wake_t": 0.0}


# ---------------------------------------------------------------- 1. preguntas de concepto
def af_concept(text, t):
    """Una pregunta de concepto va directo a la respuesta (sin pasar por los módulos que se fijan en palabras sueltas)."""
    if not AF.is_concept(t) or any(getattr(J._tl, k, False) for k in ("remote", "live", "nl_pass")):
        return False
    try:
        if J.mcp_hub.catalog(1) and J.settings["ai_router"]:
            return False                                  # con conectores, el enrutador decide (puede ser «¿qué es X en Notion?»)
    except Exception:
        pass
    J.log_terminal(f"Pregunta de concepto: «{text.strip()}»", "COMPRENSIÓN")
    J.af_answer(text)
    return True


_TEXT_OP = re.compile(r"^(?:jarvis\s+)?(?:traduce(?:lo|la|me)?|traducelo|resume(?:lo|la|me)?|resumelo|sintetiza(?:lo)?|parafrasea(?:lo)?|"
                      r"explica(?:me)?)(?:\s+(?:esto|este texto|el texto|este parrafo|este mensaje|lo siguiente))?"
                      r"(?:\s+(?:al|en)\s+\w+)?$")


def af_text_op(text, t):
    """12.85: «traduce esto al inglés: …», «resume este texto: …»: lo pegado después de «:» no es una orden
    (antes «resume este texto: mañana no hay clase…» lo contestaba el calendario)."""
    head = J.normalize(text.split(":", 1)[0])
    if ":" not in text or "http" in text or not _TEXT_OP.match(head) or any(getattr(J._tl, k, False) for k in ("remote", "live", "nl_pass")):
        return False
    tr = J._tr_parse(text, t)
    if tr and len(tr[0]) <= 300:
        J._tr_job(*tr)                                 # el traductor rápido de siempre
        return True
    J.af_answer(text)
    return True


def af_answer(text):
    """Responder con la IA (el mismo camino que una pregunta)."""
    level = J.c71_prepare(text)
    J._tl.fast_model = "" if level == "dificil" else J.brain_for(text)
    try:
        topic = J.c71_review_topic(text)
        if topic:
            J.c71_answer_reviewed(text, topic)
        else:
            J.answer_question_streaming(text)
        J.c71_after_answer(text)
    finally:
        J._tl.fast_model = ""
        J.c71_clear()


# ---------------------------------------------------------------- 2. activaciones por error
def af_wake_hit(word):
    """escucha.py avisa con qué palabra se despertó."""
    af83.update(wake=J.normalize(word), wake_t=time.time())


def _hits_path():
    return os.path.join(J.CONFIG_DIR, "activaciones_error.json")


def _hits():
    try:
        with open(_hits_path(), encoding="utf-8") as f:
            return [tuple(x) for x in json.load(f)][-200:]
    except (OSError, ValueError, TypeError):
        return []


def af_false_alarm():
    J.stop_speech(log=False)
    word = af83["wake"] if time.time() - af83["wake_t"] < 300 else ""
    if word:
        hits = _hits() + [(word, time.time())]
        try:
            with open(_hits_path(), "w", encoding="utf-8") as f:
                json.dump(hits, f)
        except OSError:
            pass
        bad = AF.suggest_remove(hits, time.time())
        if bad and bad in [J.normalize(w) for w in J.get_wake_words()]:
            J.reply(f"Perdón. Ya van varias veces que me despierto por error con «{bad}». Si quieres, quítala de mis palabras "
                    "de activación en Ajustes › Micrófono, o di «quita la palabra " + bad + "».", "VOZ")
            return
    J.reply("Perdón.", "VOZ")


def af_remove_wake(word):
    words = [w for w in J.get_wake_words() if J.normalize(w) != J.normalize(word)]
    if len(words) == len(J.get_wake_words()):
        J.reply(f"«{word}» no está entre mis palabras de activación: " + ", ".join(J.get_wake_words()) + ".", "VOZ")
        return
    if not any(J.normalize(w) == "jarvis" for w in words):
        J.reply("No quito esa: necesito al menos «Jarvis» para saber cuándo me hablas.", "VOZ")
        return
    J.settings["wake_words"] = ", ".join(words)
    try:
        J.save_settings_file()
    except OSError:
        pass
    J.reply(f"Listo, ya no me despierto con «{word}». Me sigues llamando con: " + ", ".join(words) + ".", "VOZ")


# ---------------------------------------------------------------- 3. vacaciones
def af_vacation_text(today=None):
    today = today or datetime.date.today()
    items = AF.breaks(festivos.data.get("eventos", []),
                      CC.student_breaks(today.year - 1) + CC.student_breaks(today.year) + CC.student_breaks(today.year + 1))
    st = AF.vacation_state(today, items)
    if not st:
        return ("No tengo la fecha de las próximas vacaciones. Anótala en tu calendario escolar, por ejemplo «anota vacaciones "
                "del 26 de junio al 20 de julio».")
    kind, a, b, title, src = st
    note = "" if src == "tuyo" else " (calendario oficial de Cali; si tu colegio tiene otro, anótalo en tu calendario escolar)"
    if kind == "en":
        back = b + datetime.timedelta(days=1)
        while festivos.holiday(back) or back.weekday() >= 5:
            back += datetime.timedelta(days=1)
        days = (back - today).days
        msg = (f"Estamos en {title.lower()}. Las clases vuelven el {J.fecha_hablada(back)}: faltan {days} días.")
        if src == "oficial":
            doc = CC.return_date(today)
            if doc and doc < back:
                msg += f" Los docentes regresan antes, el {J.fecha_hablada(doc)}."
        return msg + note
    days = (a - today).days
    return (f"Faltan {days} días para {title.lower()}: empieza el {J.fecha_hablada(a)} y va hasta el {J.fecha_hablada(b)}."
            if days > 1 else f"{title} empieza {'mañana' if days == 1 else 'hoy'}, {J.fecha_hablada(a)}.") + note


def afina83_voice(text, t):
    if AF.is_false_alarm(t):
        J.af_false_alarm()
        return True
    if AF.VAC_Q.match(t):
        J.reply(J.af_vacation_text(), "CALENDARIO")
        return True
    m = re.match(r"^(?:jarvis\s+)?(?:quita|elimina|borra)\s+la\s+palabra\s+(?:de activacion\s+)?(\w+)$", t)
    if m and m.group(1) in [J.normalize(w) for w in J.get_wake_words()]:
        J.af_remove_wake(m.group(1))
        return True
    return False


__all__ = ["af83", "af_concept", "af_text_op", "af_answer", "_TEXT_OP", "af_wake_hit", "af_false_alarm", "af_remove_wake", "af_vacation_text", "afina83_voice"]
