"""12.137 (lógica pura): el toque de atención cuando te distraes durante un bloque de concentración, y «posponlo» para un aviso que acaba de sonar.

Ideas vistas en Roamies (AGPL), escritas de nuevo aquí. Del título de la ventana solo se mira si contiene una palabra de tu lista: no se guarda.
"""
import datetime
import random
import re

from agenteweb import norm

CADA = 20                # segundos entre miradas
SEGUIDAS = 2             # una ojeada no cuenta: tiene que seguir ahí
PAUSA = 180              # como mucho un toque cada tres minutos
VENTANA = 30 * 60        # «posponlo» vale para lo que sonó hace menos de media hora
_TOQUES = ("Ojo, {q} no estaba en el plan. Te quedan {m}.", "Volvamos a lo tuyo: {q} puede esperar {m}.", "Sigues en {q}. ¿Retomamos? Quedan {m}.",
           "{q} seguirá ahí en {m}. Volvamos.")


def distraccion(titulo, palabras, permitidas=()):
    """La palabra de tu lista que aparece en el título («youtube»), o ""."""
    n = " " + str(titulo or "").lower() + " "
    ok = {norm(p) for p in permitidas}
    for p in palabras:
        p = str(p).strip().lower()
        if p and norm(p) not in ok and re.search(rf"(?<![\w.]){re.escape(p)}(?![\w])", n):
            return p
    return ""


class Vigia:
    """Cuenta cuánto llevas distraído. mira() → la palabra cuando toca avisarte, o ""."""

    def __init__(self, palabras, hasta):
        self.palabras, self.hasta, self.permitidas = list(palabras), hasta, set()
        self.seguidas, self.ultimo, self.veces, self.n = 0, -1e9, 0, 0

    def mira(self, titulo, ahora):
        q = distraccion(titulo, self.palabras, self.permitidas)
        if not q:
            self.seguidas = 0
            return ""
        self.seguidas += 1
        self.n += 1
        if self.seguidas == SEGUIDAS:
            self.veces += 1
        if self.seguidas >= SEGUIDAS and ahora - self.ultimo >= PAUSA:
            self.ultimo = ahora
            return q
        return ""

    def toque(self, q, ahora, azar=random):
        m = max(1, round((self.hasta - ahora) / 60))
        t = azar.choice(_TOQUES).format(q=q, m=f"{m} minuto{'s' if m != 1 else ''}")
        return t[0].upper() + t[1:]

    def resumen(self):
        if not self.veces:
            return " No te distrajiste ni una vez."
        m = max(1, round(self.n * CADA / 60))
        return f" Te distrajiste {self.veces} {'vez' if self.veces == 1 else 'veces'}, unos {m} minuto{'s' if m != 1 else ''} en total."


_PERMITE = re.compile(r"^(?:jarvis )?(?:permite|deja|dejame usar|permiteme|necesito) (?:a )?(.{2,30}?)(?: (?:en|durante|para) (?:esta|la|mi) concentracion| por ahora| esta vez)$")


def permite(t):
    m = _PERMITE.match(norm(t))
    return m.group(1).strip() if m else ""


# ---------------------------------------------------------------- posponer
_POSPON = re.compile(r"^(?:jarvis )?(?:(?:posponlo|posponla|pospon|posponer|posponmelo|aplazalo|aplazala|aplaza)(?: (?:eso|esto|el recordatorio|la alarma|el aviso|esa alarma|ese recordatorio))?"
                     r"|recuerdamelo|recuerdamela|avisame|vuelve a (?:recordarmelo|avisarme)|recuerdame eso|recuerdame esto)(?: (?:de nuevo|otra vez|mas tarde|luego|despues))?(?: (.+))?$")
_SUELTA = re.compile(r"^(?:jarvis )?(?:posp|aplaz|recuerdamel|vuelve a|recuerdame es)")
_NUM = {"un": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "diez": 10, "quince": 15, "veinte": 20, "treinta": 30, "cuarenta": 40, "media": 30}


def pospone(t, sono, ahora=None):
    """«posponlo 10 minutos» → {"seg": 600} · «recuérdamelo mañana» → {"cuando": "mañana a las 15:00"} · None. sono: a qué hora sonó (datetime)."""
    n = norm(t)
    m = _POSPON.match(n)
    if not m or not (_SUELTA.match(n) or re.match(r"^(?:jarvis )?avisame (?:de nuevo|otra vez)", n)):
        return None
    c = re.sub(r"^(?:para|en|dentro de|unos|por) ", "", (m.group(1) or "").strip())
    c = re.sub(r"^(?:en|dentro de|unos) ", "", c)
    c = re.sub(r"\b(\d{1,2}) (\d{2})\b", r"\1:\2", c)      # «a las 3:30» (norm quitó los dos puntos)
    if not c:
        return {"seg": 3600 if re.search(r"\b(?:mas tarde|luego|despues)$", n) else 600}
    x = re.fullmatch(r"(\d{1,3}|" + "|".join(_NUM) + r") ?(minutos?|min|horas?|hora)(?: y (media|cuarto))?", c)
    if x:
        k = int(x.group(1)) if x.group(1).isdigit() else _NUM[x.group(1)]
        if x.group(1) == "media":
            return {"seg": 1800}
        s = k * (3600 if x.group(2).startswith("hora") else 60) + {"media": 1800, "cuarto": 900}.get(x.group(3) or "", 0)
        return {"seg": s} if 60 <= s <= 24 * 3600 else None
    if c == "un rato":
        return {"seg": 1800}
    if c in ("esta noche", "la noche"):
        return {"cuando": "a las 8 de la noche"}
    if re.fullmatch(r"manana|manana a la misma hora|(?:el )?(?:lunes|martes|miercoles|jueves|viernes|sabado|domingo)", c):
        h = (sono or ahora or datetime.datetime.now())
        dia = c.split(" a ")[0].replace("manana", "mañana")
        return {"cuando": f"{dia} a las {h.hour % 12 or 12}{f':{h.minute:02d}' if h.minute else ''} de la {'mañana' if h.hour < 12 else 'tarde' if h.hour < 19 else 'noche'}"}
    if re.match(r"^(?:manana |hoy |el \w+ )?a las? \d", c):
        return {"cuando": c.replace("manana", "mañana")}
    return None


def limpio(aviso):
    """«Atención: Llamar a la coordinadora.» → «llamar a la coordinadora»."""
    s = re.sub(r"^\W+", "", str(aviso or "")).strip()
    s = re.sub(r"^(?:atención|recordatorio|recuerda(?: que)?|te recuerdo(?: que)?|es hora de|ahora)\s*[:,]?\s*", "", s, flags=re.I).strip(" .")
    return (s[:1].lower() + s[1:])[:150] if s[1:2].islower() else s[:150]


__all__ = ["CADA", "SEGUIDAS", "PAUSA", "VENTANA", "distraccion", "Vigia", "permite", "pospone", "limpio"]
