"""12.86: Jarvis entiende mejor (2). Frases del día a día que antes iban al lugar equivocado.

  · Sinónimos que van a la orden de siempre: «quita el sonido» → silencia; «para la música» → pausa; «raíz de 144»;
    «qué materias tengo mañana», «qué me toca el lunes» → tu horario; «con qué curso tengo después», «cuánto falta
    para mi próxima clase» → tu próxima clase; «qué tengo que comprar» → tu lista de mercado; «cuántos pendientes tengo».
  · «Lanza una moneda», «cara o sello».
  · Tus cursos con tus datos (sin la IA, sin enviar nada): «¿cuántos estudiantes tiene el 7B?», «¿quién falta hoy en el
    7B?», «¿cómo va el 7B?», «¿cuál es el promedio del 7B?».
  · «¿A qué hora es la reunión?», «¿cuándo es la entrega de notas?»: lo busca en tu agenda, tu calendario y el
    calendario escolar (antes decía la hora actual).
  · «¿A qué hora salgo hoy?», «¿a qué hora es mi última clase?», «¿cuánto dura la clase?»: con tu horario.
  · Alarmas: «apaga la alarma», «cancela la alarma de las 5», «¿qué alarmas tengo?».
  · Cronómetro: «inicia el cronómetro», «¿cuánto tiempo llevo?», «para el cronómetro».
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import random
import re
import time

import aula
import festivos
import horario
import notas
import seguimiento
from nucleo import J

af86 = {"chrono": None, "chrono_stop": None}

_AF86_WHEN = r"(hoy|manana|pasado manana|el lunes|el martes|el miercoles|el jueves|el viernes|el sabado|el domingo|este lunes|este martes|" \
        r"este miercoles|este jueves|este viernes)"
_ALIASES = (
    (re.compile(r"^(?:quita(?:le)?|apaga) (?:el )?(?:sonido|audio|volumen)(?: del? (?:computador|pc|equipo))?$|"
                r"^silencia (?:el )?(?:computador|pc|equipo|todo)$|^pon(?:lo|me)? en silencio$|^mutea(?:lo)?$"), lambda m: "silencia"),
    (re.compile(r"^(?:para|pare|deten|detener|detenga|frena|corta) (?:la |el )?(?:musica|cancion|reproduccion|tema|audio|video)$"),
     lambda m: "pausa la música"),
    (re.compile(r"^(?:cual es |calcula |dime )?(?:la )?raiz(?: cuadrada)? de (\d+(?:[.,]\d+)?)$"),
     lambda m: f"cuánto es la raíz cuadrada de {m.group(1)}"),
    (re.compile(rf"^(?:que|cuales) (?:materias|asignaturas|clases|cursos) (?:tengo|me tocan|dicto|doy)(?: {_AF86_WHEN})?$|^que me toca {_AF86_WHEN}$|"
                rf"^(?:cual es|como es|dime) mi horario (?:de )?{_AF86_WHEN}$"),
     lambda m: "qué clases tengo " + next((g for g in m.groups() if g), "hoy")),
    (re.compile(r"^(?:con )?(?:que|cual) (?:curso|clase|materia|grupo) (?:tengo|me toca|sigue|viene)(?: despues| luego| ahora| a continuacion| "
                r"en la siguiente hora| en la proxima hora)?$|^(?:cuanto|cuantos minutos) (?:falta|faltan|queda|quedan) para (?:mi|la) "
                r"(?:proxima|siguiente) clase$|^cual es (?:mi|la) (?:siguiente|proxima) clase$"),
     lambda m: "cuál es mi próxima clase"),
    (re.compile(r"^(?:que|cuales cosas) (?:tengo|necesito|debo|hay) que comprar$|^que (?:me )?falta (?:por )?comprar$|^lista de (?:compras|mercado)$"),
     lambda m: "lee mi lista de compras"),
    (re.compile(r"^cuantos (?:pendientes|recordatorios|asuntos pendientes) tengo$|^(?:tengo|hay) (?:algo|algun) pendiente$"),
     lambda m: "qué tengo pendiente"),
)
_COIN = re.compile(r"^(?:cara o sello|cara o cruz|(?:lanza|tira|echa|lanzame|tirame)(?: una)? moneda(?: al aire)?|una moneda al aire)$")

# ---------------------------------------------------------------- tus cursos
_C = r"((?:\d{1,2}|primero|segundo|tercero|cuarto|quinto|sexto|septimo|octavo|noveno|decimo|once|undecimo)\s*[a-z0-9]?(?:\s*-?\s*\d)?)"
_HOW_MANY = re.compile(rf"^cuantos (?:estudiantes|alumnos|ninos|chicos|muchachos) (?:tiene|hay en|son en|tengo en|hay) (?:el |en el |del )?(?:curso |grado )?{_C}$|"
                       rf"^cuantos son en (?:el )?{_C}$")
_HOW_MANY_ALL = re.compile(r"^cuantos (?:estudiantes|alumnos|ninos|chicos) tengo(?: en total)?$")
_WHO_MISSING = re.compile(rf"^(?:quien|quienes) (?:falta|faltan|falto|faltaron|no vino|no vinieron|no ha venido|no han venido)(?: hoy)? "
                          rf"(?:en|del|de) (?:el )?(?:curso |grado )?{_C}(?: hoy)?$")
_COURSE_HOW = re.compile(rf"^como (?:va|esta|van|anda) (?:el |mi )?(?:curso |grado )?{_C}$|^(?:cual es el |como va el )?promedio (?:del|de|en el) "
                         rf"(?:curso |grado )?{_C}$|^(?:resumen|estado) (?:del|de) (?:curso |grado )?{_C}$")


def _af86_course(frag):
    return aula.find_course(frag)


def af86_course_count(c):
    n = len(aula.students(c))
    return f"El {c} tiene {n} estudiante{'s' if n != 1 else ''}." if n else f"No tengo la lista del {c}. Agrégala en el tablero del aula."


def af86_course_missing(c):
    if not aula.students(c):
        return f"No tengo la lista del {c}."
    away = sorted(aula._ausentes(c))
    if not away:
        return f"Hoy no marqué faltas en el {c}. Si no tomaste asistencia, di «llama lista del {c}»."
    return f"Hoy faltaron en el {c}: " + ", ".join(away) + "."


def af86_course_status(c):
    names = aula.students(c)
    if not names:
        return f"No tengo la lista del {c}."
    avgs = [a for a in (seguimiento.average(c, n) for n in names) if a is not None]
    parts = [f"El {c} tiene {len(names)} estudiantes."]
    if avgs:
        prom = sum(avgs) / len(avgs)
        parts.append(f"Promedio del curso: {prom:.1f}".replace(".", ",") + f" (con notas de {len(avgs)} estudiante{'s' if len(avgs) != 1 else ''}).")
    else:
        parts.append("Aún no tengo notas de este curso.")
    try:
        risk = seguimiento.at_risk(c, names, J._absences(c), J.settings["risk_grade"], J.settings["risk_absences"])
    except Exception:
        risk = []
    if risk:
        parts.append(f"En riesgo: {len(risk)} — " + ", ".join(n for n, _ in risk[:6]) + ("…" if len(risk) > 6 else "") + ".")
    elif avgs:
        parts.append("Nadie en riesgo por ahora.")
    abs_total = sum(J._absences(c).values())
    if abs_total:
        parts.append(f"Faltas registradas: {abs_total}.")
    return " ".join(parts)


# ---------------------------------------------------------------- ¿cuándo es…? / ¿a qué hora es…?
_WHEN_IS = re.compile(r"^(?:a que hora|cuando|que dia|que fecha) (?:es|son|sera|seran|tengo|hay) (?:la |el |los |las |mi |mis )?(.{3,60})$")
_STOP = {"la", "el", "los", "las", "de", "del", "mi", "mis", "con", "para", "por", "en", "un", "una", "que", "hoy", "manana", "proxima", "proximo"}


def _af86_words(s):
    return [w for w in J.normalize(s).split() if w not in _STOP and len(w) > 2]


def af86_find_event(what, today=None):
    """→ (texto para decir) del próximo evento que coincide en tu agenda, tu calendario o el calendario escolar; o None."""
    today = today or datetime.date.today()
    ws = _af86_words(what)
    if not ws:
        return None

    def hit(title):
        tn = J.normalize(title)
        return all(w in tn or (len(w) > 5 and w[:-1] in tn) for w in ws)
    for n in sorted(notas.pending(), key=lambda n: (n.get("fecha") or "9999", n.get("hora") or "")):
        if hit(n["texto"]) and (n.get("fecha") or n.get("hora")):
            return f"Lo tienes anotado: {notas.spoken(n, today)}."
    try:
        if J.cal_configured():
            import calendario
            for ev in calendario.upcoming(limit=40):
                if hit(ev["titulo"]):
                    return f"En tu calendario: {J._event_line(ev)}."
    except Exception:
        pass
    for e in sorted(festivos.data.get("eventos", []), key=lambda e: e.get("desde", "")):
        try:
            end = datetime.date.fromisoformat(e.get("hasta") or e["desde"])
        except (KeyError, ValueError):
            continue
        if end >= today and hit(e.get("titulo", "")):
            return f"En el calendario escolar: {festivos.describe(e, today)}."
    return None


# ---------------------------------------------------------------- horario: salida, última clase, duración
_LEAVE = re.compile(r"^a que hora (?:salgo|termino|acabo|me voy|es mi ultima clase|termina mi ultima clase|termina mi jornada)(?: hoy)?$")
_LENGTH = re.compile(r"^cuanto (?:dura|duran) (?:la|una|cada|mi) clase$|^cuanto dura (?:esta|la) clase$")


def af86_leave_text(at=None):
    if not horario.items:
        return "Aún no tengo tu horario: escríbelo en Ajustes › Aula y colegio › Horario."
    lst = horario.today(at)
    if not lst:
        return "Hoy no tienes clases."
    last = lst[-1]
    return f"Tu última clase hoy es {horario.label(last)}, de {last['inicio']} a {last['fin']}: sales a las {last['fin']}."


def _mins(hm):
    h, m = map(int, hm.split(":"))
    return h * 60 + m


def af86_length_text(at=None):
    if not horario.items:
        return "Aún no tengo tu horario: escríbelo en Ajustes › Aula y colegio › Horario."
    x = horario.now_class(at) or (horario.today(at) or [None])[0]
    if not x:
        durs = sorted({_mins(i["fin"]) - _mins(i["inicio"]) for i in horario.items})
        return f"Tus clases duran {durs[0]} minutos." if len(durs) == 1 else f"Tus clases duran entre {durs[0]} y {durs[-1]} minutos."
    d = _mins(x["fin"]) - _mins(x["inicio"])
    now = at or datetime.datetime.now()
    left = _mins(x["fin"]) - (now.hour * 60 + now.minute)
    extra = f" Quedan {left} minutos." if horario.now_class(at) is x and left > 0 else ""
    return f"{horario.label(x)} dura {d} minutos, de {x['inicio']} a {x['fin']}.{extra}"


# ---------------------------------------------------------------- alarmas
_AL_STOP = re.compile(r"^(?:apaga|apague|deten|para|pare|quita|silencia|calla|cancela|borra|elimina) (?:la |el |esa |ese )?(?:alarma|recordatorio|sirena)"
                      r"(?: de las (\d{1,2})(?:[: ](\d{2}))?(?: y media)?(?: de la (?:manana|tarde|noche))?)?$")
_AL_LIST = re.compile(r"^(?:que|cuales) alarmas (?:tengo|hay|programaste)$|^mis alarmas$|^tengo alarmas$")


def af86_alarm_stop(t):
    m = _AL_STOP.match(t)
    pend = list(J.alarms)
    if not m.group(1):
        if time.time() - J.alarm_last["t"] < 180:
            J.stop_speech(log=False)
            return "Listo, alarma apagada."
        if len(pend) == 1:
            return _cancel(pend[0])
        if not pend:
            J.stop_speech(log=False)
            return "No hay alarmas programadas."
        return ("Tienes " + str(len(pend)) + " alarmas: " + "; ".join(f"{a['at']:%H:%M} {a['label']}" for a in pend) +
                ". Dime cuál, por ejemplo «cancela la alarma de las " + f"{pend[0]['at']:%H}" + "».")
    h = int(m.group(1))
    mi = int(m.group(2) or (30 if "y media" in t else 0))
    match = [a for a in pend if a["at"].minute == mi and (a["at"].hour % 12) == (h % 12)]
    if not match:
        return f"No tengo ninguna alarma a las {h}:{mi:02d}." + (" Tienes: " + "; ".join(f"{a['at']:%H:%M} {a['label']}" for a in pend) + "."
                                                                  if pend else "")
    return _cancel(match[0])


def _cancel(a):
    try:
        a["timer"].cancel()
    except Exception:
        pass
    if a in J.alarms:
        J.alarms.remove(a)
    return f"Cancelé la alarma de las {a['at']:%H:%M}: {a['label']}."


# ---------------------------------------------------------------- cronómetro
_CH_START = re.compile(r"^(?:inicia|arranca|empieza|comienza|pon|activa|prende|enciende)(?:me)? (?:el |un )?cronometro$|^cronometro$|"
                       r"^(?:toma|tomame|mide|mideme) el tiempo$")
_CH_ASK = re.compile(r"^cuanto (?:tiempo )?(?:llevo|llevamos|lleva el cronometro|va el cronometro|van)$|^como va el cronometro$|^tiempo del cronometro$")
_CH_STOP = re.compile(r"^(?:para|deten|detente|pare|apaga|termina|frena) (?:el )?cronometro$|^(?:para|stop|alto) el tiempo$")


def _dur(s):
    s = int(round(s))
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    out = []
    if h:
        out.append(f"{h} hora{'s' if h != 1 else ''}")
    if m:
        out.append(f"{m} minuto{'s' if m != 1 else ''}")
    if sec or not out:
        out.append(f"{sec} segundo{'s' if sec != 1 else ''}")
    return " y ".join([", ".join(out[:-1]), out[-1]] if len(out) > 1 else out)


def af86_chrono(t):
    if _CH_START.match(t):
        af86.update(chrono=time.time(), chrono_stop=None)
        return "Cronómetro en marcha. Pregúntame «¿cuánto tiempo llevo?» o di «para el cronómetro»."
    if _CH_STOP.match(t):
        if not af86["chrono"]:
            return "El cronómetro no está en marcha. Di «inicia el cronómetro»."
        el = time.time() - af86["chrono"]
        af86.update(chrono=None, chrono_stop=el)
        return f"Cronómetro detenido: {_dur(el)}."
    if _CH_ASK.match(t) and af86["chrono"]:
        return f"Llevas {_dur(time.time() - af86['chrono'])}."
    return None


# ---------------------------------------------------------------- entrada
def afina86_voice(text, t):
    if _COIN.match(t):
        J.reply(random.choice(("Salió cara.", "Salió sello.")), "AZAR")
        return True
    msg = af86_chrono(t)
    if msg:
        J.reply(msg, "CRONÓMETRO")
        return True
    if _AL_STOP.match(t):
        J.reply(af86_alarm_stop(t), "ALARMA")
        return True
    if _AL_LIST.match(t):
        pend = list(J.alarms)
        J.reply("Alarmas: " + "; ".join(f"{a['at']:%H:%M} {a['label']}" for a in pend) + "." if pend else
                "No tienes alarmas programadas. Tus recordatorios con fecha los ves con «qué tengo pendiente».", "ALARMA")
        return True
    if _LEAVE.match(t):
        J.reply(af86_leave_text(), "HORARIO")
        return True
    if _LENGTH.match(t):
        J.reply(af86_length_text(), "HORARIO")
        return True
    if _HOW_MANY_ALL.match(t):
        cs = list(aula.data.get("cursos", {}))
        n = sum(len(aula.students(c)) for c in cs)
        J.reply(f"Tienes {n} estudiantes en {len(cs)} curso{'s' if len(cs) != 1 else ''}: " +
                ", ".join(f"{c} ({len(aula.students(c))})" for c in cs) + "." if cs else
                "Aún no tengo tus listas de estudiantes. Agrégalas en el tablero del aula.", "AULA")
        return True
    for rx, fn in ((_HOW_MANY, af86_course_count), (_WHO_MISSING, af86_course_missing), (_COURSE_HOW, af86_course_status)):
        m = rx.match(t)
        if m:
            frag = next(g for g in m.groups() if g)
            c = _af86_course(frag)
            if not c:
                cs = list(aula.data.get("cursos", {}))
                J.reply(f"No encuentro el curso {frag.upper()}. " + (f"Tus cursos: {', '.join(cs)}." if cs else
                        "Aún no tengo tus listas de estudiantes: agrégalas en el tablero del aula."), "AULA")
                return True
            J.reply(fn(c), "AULA")
            return True
    m = _WHEN_IS.match(t)
    if m and not re.match(r"^(?:la |el )?(?:proximo |siguiente )?(?:festivo|puente|clase|vacaciones|receso)\b", m.group(1)):
        found = af86_find_event(m.group(1))
        if found:
            J.reply(found, "AGENDA")
            return True
        if t.startswith("a que hora"):
            J.reply(f"No encuentro «{m.group(1)}» en tu agenda ni en tu calendario. Anótalo, por ejemplo: «anota reunión de padres el "
                    "viernes a las 2».", "AGENDA")
            return True
        return False                                    # «¿cuándo es la independencia?»: que responda la IA
    if not getattr(J._tl, "nl_pass", False):
        for rx, to in _ALIASES:
            m = rx.match(t)
            if m:
                J.nl_run(to(m))
                return True
    return False


__all__ = ["af86", "afina86_voice", "af86_course_count", "af86_course_missing", "af86_course_status", "af86_find_event",
           "af86_leave_text", "af86_length_text", "af86_alarm_stop", "af86_chrono"]
