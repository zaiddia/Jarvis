"""12.160 (lógica pura): si cuentas que tienes una entrega, una cita o un viaje con fecha, Jarvis propone recordártelo. Nunca lo guarda sin tu «sí».
Se decide en este equipo, sin IA."""
import datetime
import re

import manos as MN
import notas

_DIAS = "lunes martes miércoles jueves viernes sábado domingo".split()
_MES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
_COMPROMISO = re.compile(r"\b(?:tengo (?:que|una?|cita|reunion|examen|clase|turno|control|entrega|vuelo|matricula|audiencia)|hay (?:que|una?|reunion|entrega|izada|consejo)|debo|debemos|tenemos (?:que|una?|reunion)|me toca|nos toca|viajo|viajamos|salgo para|"
                         r"entrego|presento|sustento|me operan|me sacan|vence|se vence|se me vence|cumple anos|cumpleanos|es (?:el|la|mi) (?:examen|entrega|reunion|cita|grado|matricula|cumpleanos|ultimo dia|fecha limite)|(?:el|la) (?:examen|entrega|reunion|cita|matricula|vuelo|izada) (?:es|sera|quedo)|"
                         r"me citaron|nos citaron|quede de|quedamos de|quedamos en)\b")
_ORDEN = re.compile(r"^(?:jarvis )?(?:por favor )?(?:recuerda\w*|recuerde\w*|recordar\w*|anota\w*|apunta\w*|agenda\w*|pon\w*|programa\w*|crea\w*|avisa\w*|no me dejes|acuerdate|guarda\w*|haz\w*|busca\w*|manda\w*|envia\w*|escribe\w*|redacta\w*|prepara\w*|genera\w*|dime|mision|gaste|"
                    r"cancela\w*|borra\w*|mueve\w*|cambia\w*|despierta\w*|traduce\w*|resume\w*|explica\w*|que|cual|cuando|como|cuanto|donde|quien|por que|si|cuantos|cuantas|a que)\b")
_YA = re.compile(r"\b(?:ya (?:lo |la )?(?:anote|agende|tengo anotad[oa]|entregue|hice)|recuerdame|recordarme|recuerdamelo|me recuerdes|no me dejes|ayer|anteayer|la semana pasada|el mes pasado|cada (?:lunes|martes|miercoles|jueves|viernes|sabado|domingo|dia|semana|mes)|todos los|(?:los|las) (?:lunes|martes|miercoles|jueves|viernes|sabados|domingos))\b")
_FECHA = (r"(?:para |antes d)?(?:el |este |esta |el proximo |la proxima semana el )?(?:lunes|martes|miercoles|jueves|viernes|sabado|domingo)(?: (?:que viene|proximo))?(?: \d{1,2} de \w+(?: de \d{4})?)?", r"(?:para |antes d)?(?:el )?\w+ de (?:" + "|".join(MN.norm(m) for m in _MES) + r")(?: de \d{4})?",
          r"(?:para )?pasado manana", r"(?:para )?(?<!la )manana", r"(?:para )?hoy", r"\d{1,2}/\d{1,2}(?:/\d{2,4})?", r"a las? \w+(?::\d{2})?(?: y (?:media|cuarto|\w+))?(?: (?:am|pm|a m|p m|de la (?:manana|tarde|noche)))?", r"al mediodia")


def _asunto(texto):
    """Lo que hay que recordar, con tus palabras y sin la fecha."""
    ws = re.sub(r"[¿?¡!]", " ", str(texto)).split()
    ns = [MN.norm(w) or "·" for w in ws]
    s = " ".join(ns)
    fuera = [False] * len(ws)
    for rx in _FECHA:
        for m in re.finditer(rf"(?<!\S){rx}(?!\S)", s):
            a = s[:m.start()].count(" ")
            for i in range(a, min(len(ws), a + m.group(0).count(" ") + 1)):
                fuera[i] = True
    x = " ".join(w for w, f in zip(ws, fuera) if not f).strip(" .,;:")
    x = re.sub(r"^(?:jarvis\s*,?\s*)?(?:(?:oye|mira|pues|bueno|es que|resulta que|ah|uy|y|imag[ií]nate que|sabes que)\s*,?\s+)*", "", x, flags=re.I)
    x = re.sub(r"^(?:yo\s+)?(?:tengo que|tenemos que|debo|debemos|hay que|me toca|nos toca|qued[eé] de|quedamos de|quedamos en|tengo una?|tenemos una?|hay una?|tengo|tenemos|hay)\s+", "", x, flags=re.I)
    x = re.sub(r"\s+(?:es|será|sera|quedó|quedo|para|el|la|a|de|del|en|antes)$", "", x.strip(" .,;:"), flags=re.I)
    return re.split(r"\s*[.;]\s+|,\s+(?:y|as[ií] que|pero|porque)\s+|\s+y\s+(?=(?:no|me|yo|tengo|ya|todav[ií]a|a[uú]n|ni|estoy)\s)|\s+(?:pero|porque|as[ií] que)\s+", x)[0].strip(" .,;:")[:110]


def dicha(d, hoy):
    n = (d - hoy).days
    return "hoy" if n == 0 else "mañana" if n == 1 else f"el {_DIAS[d.weekday()]}" if n < 7 else f"el {d.day} de {_MES[d.month - 1]}"


def propone(texto, now=None):
    """→ {"que", "cuando", "opciones": [{"t", "orden"}]} o None"""
    now = now or datetime.datetime.now()
    crudo = str(texto or "").strip()
    n = MN.norm(crudo)
    if "?" in crudo or "¿" in crudo or not 4 <= len(n.split()) <= 45 or _ORDEN.match(n) or _YA.search(n) or not _COMPROMISO.search(n):
        return None
    dia, hora = notas.parse_when(crudo, now)
    if dia is None or not 0 <= (dia - now.date()).days <= 366:
        return None
    que = _asunto(crudo)
    if len(que) < 4:
        return None
    hoy, op = now.date(), []

    def pon(d, h, t):
        cu = datetime.datetime.combine(d, datetime.time(*map(int, h.split(":"))))
        if cu > now + datetime.timedelta(minutes=10):
            op.append({"t": t, "orden": f"recuérdame el {d.day} de {_MES[d.month - 1]} de {d.year} a las {h} {que}"})
    if hora:
        hh, mm = map(int, hora.split(":"))
        pon(dia, hora, f"{'Hoy' if dia == hoy else 'Ese día'} a las {(hh - 1) % 12 + 1}{f':{mm:02d}' if mm else ''} {'a. m.' if hh < 12 else 'p. m.'}")
    else:
        pon(dia, "7:00", "Ese día, 7 a. m.")
    pon(dia - datetime.timedelta(days=1), "18:00", "La tarde anterior")
    return {"que": que, "cuando": dicha(dia, hoy), "opciones": op[:2]} if op else None


_SI = re.compile(r"^(?:jarvis )?(?:si |claro |dale |listo |bueno )*(?:recuerdamelo|recuerdame eso|recordamelo|si por favor recuerdamelo|anotalo|agendalo|recuerdemelo)(?: (?P<c>el dia antes|la tarde anterior|un dia antes|ese dia|ese mismo dia))?(?: por favor)?$")


def acepta(texto):
    """«sí, recuérdamelo» → 0 (la primera opción) o 1 (el día antes); None si no es eso."""
    m = _SI.match(MN.norm(texto))
    return None if not m else 1 if m.group("c") and "ante" in m.group("c") else 0


__all__ = ["propone", "acepta", "dicha"]
