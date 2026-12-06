"""12.83: Jarvis entiende mejor. Lógica pura.

1. Preguntas de concepto: «¿qué es el clima organizacional?», «¿para qué sirve el correo electrónico?», «historia del
   calendario» son preguntas para responder, no órdenes del clima, del correo o del calendario.
2. Activaciones por error: «le preguntaron a Jarvis por la tarea» o «el asistente de coordinación» hablan DE Jarvis
   (o de otra persona), no LE hablan a Jarvis.
3. Vacaciones y regreso a clases con el calendario escolar (el tuyo primero; si no, el oficial de Cali).
"""
import datetime
import re

# ---------------------------------------------------------------- 1. preguntas de concepto
CONCEPT = re.compile(
    r"^(?:jarvis\s+)?(?:(?:me\s+)?(?:puedes\s+)?(?:explicas|explicame|explica|dime)\s+)?"
    r"(?:que es|que son|que significa(?: la palabra)?|que quiere decir|cual es la diferencia entre|que diferencia hay entre|"
    r"diferencia entre|para que sirven?|como funcionan?|como afectan?|como influyen?|(?:cual es )?(?:la )?historia de(?:l)?|"
    r"(?:cual es )?el origen de(?:l)?)\s+\S")
NOT_CONCEPT = re.compile(
    r"\b(?:mi|mis|me|tengo|tenemos|hoy|manana|ahora|ahorita|pendientes?|programad\w*|esta semana|este mes|aqui|jarvis|modo|"
    r"tu|tus|puedes|sirves)\b|^(?:jarvis\s+)?que es lo\b|"
    r"\ben (?:espanol|castellano|ingles|frances|portugues|aleman|italiano|chino|japones)\b|\bque es (?:mejor|peor|mas)\b")


def is_concept(t):
    """t ya normalizado. ¿Es una pregunta de concepto (para responderla), no una orden?"""
    t = str(t or "").strip()
    return bool(CONCEPT.match(t)) and not NOT_CONCEPT.search(t)


# ---------------------------------------------------------------- 2. activaciones por error
ABOUT = {"a", "de", "del", "al", "con", "para", "por", "sobre", "que", "le", "les", "su", "sus", "este", "ese", "como"}
ARTICLES = {"el", "la", "los", "las", "un", "una", "al", "del", "mi", "su", "nuestro", "nuestra", "este", "esta", "ese", "esa"}
COMMON_NOUNS = {"asistente"}          # palabras de activación que también son palabras de todos los días


def about_not_to(words, i, wake):
    """words normalizadas; en words[i] empieza la palabra de activación. ¿Hablan DE Jarvis (o de otro), no A Jarvis?"""
    prev = words[i - 1] if i > 0 else ""
    if wake in COMMON_NOUNS and prev in ARTICLES:
        return True                    # «el asistente de coordinación», «la asistente social»
    return i > 0 and prev in ABOUT     # «le preguntaron a jarvis», «la voz de jarvis», «hablando con jarvis»


FALSE_RE = re.compile(r"^(?:jarvis\s+)?(?:no|nada|tranquilo|perdon|disculpa)?\s*,?\s*(?:no\s+)?(?:te (?:hablaba|estaba hablando|hable|estoy hablando|"
                      r"llame|estaba llamando)(?: a ti)?|no era (?:contigo|para ti|a ti)|no es (?:contigo|para ti)|"
                      r"no te (?:estoy|estaba) (?:hablando|llamando)|no hablaba contigo)$")


def is_false_alarm(t):
    t = str(t or "").strip()
    return bool(FALSE_RE.match(t)) and ("te " in t or "contigo" in t or "para ti" in t or "a ti" in t)


def suggest_remove(hits, now, days=14, n=3):
    """hits: [(palabra, ts)]. → la palabra (que no sea «jarvis») que se activó por error n veces en `days` días, o ''."""
    cnt = {}
    for w, ts in hits:
        if now - ts <= days * 86400 and w and w != "jarvis":
            cnt[w] = cnt.get(w, 0) + 1
    best = max(cnt.items(), key=lambda kv: kv[1], default=("", 0))
    return best[0] if best[1] >= n else ""


# ---------------------------------------------------------------- 3. vacaciones
VAC_Q = re.compile(
    r"^(?:jarvis\s+)?(?:cuantos dias|cuanto)\s+(?:faltan?|falta|quedan?|queda)\s+para\s+(?:las\s+|el\s+)?(?:vacaciones|receso)\b.*$|"
    r"^(?:jarvis\s+)?cuando\s+(?:salimos|salen|empiezan|son|inician|comienzan|arrancan)\s+(?:a\s+|las\s+|los\s+)?(?:vacaciones|receso|recesos)\b.*$|"
    r"^(?:jarvis\s+)?cuando\s+es\s+el\s+(?:proximo\s+)?receso\b.*$|"
    r"^(?:jarvis\s+)?cuando\s+(?:volvemos|regresamos|entramos|vuelven|regresan|entran)\s+(?:a\s+)?(?:clases?|estudiar|al colegio)\b.*$|"
    r"^(?:jarvis\s+)?cuando\s+(?:empiezan|inician|comienzan|arrancan)\s+(?:las\s+)?clases\b.*$")
BREAK_RE = re.compile(r"vacacion|receso")


def breaks(user_events, official):
    """→ [(desde, hasta, título, 'tuyo'|'oficial')], los de tu calendario primero."""
    out = []
    for e in user_events or []:
        if BREAK_RE.search(_n(e.get("titulo", ""))):
            try:
                a = datetime.date.fromisoformat(e["desde"])
                b = datetime.date.fromisoformat(e.get("hasta") or e["desde"])
            except (KeyError, ValueError, TypeError):
                continue
            out.append((a, b, e.get("titulo", "Receso"), "tuyo"))
    for a, b, title in official or []:
        out.append((a, b, title, "oficial"))
    return out


def _n(s):
    import unicodedata
    s = unicodedata.normalize("NFD", str(s or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def vacation_state(today, items):
    """→ ('en', desde, hasta, título, fuente) si hoy es receso; ('falta', …) con el próximo; o None.
    Si tu calendario tiene alguno vigente o futuro, se usa ese y no el oficial."""
    mine = [x for x in items if x[3] == "tuyo" and x[1] >= today]
    pool = mine or [x for x in items if x[3] == "oficial" and x[1] >= today]
    now = sorted((x for x in pool if x[0] <= today <= x[1]), key=lambda x: x[1], reverse=True)
    if now:
        a, b, title, src = now[0]
        # recesos pegados (fin de año + desarrollo institucional) cuentan como uno
        for x in sorted(pool):
            if x[0] <= b + datetime.timedelta(days=1) and x[1] > b:
                b = x[1]
        return ("en", a, b, title, src)
    nxt = sorted(x for x in pool if x[0] > today)
    if nxt:
        a, b, title, src = nxt[0]
        return ("falta", a, b, title, src)
    return None


__all__ = ["CONCEPT", "NOT_CONCEPT", "is_concept", "ABOUT", "ARTICLES", "COMMON_NOUNS", "about_not_to", "FALSE_RE",
           "is_false_alarm", "suggest_remove", "VAC_Q", "breaks", "vacation_state"]
