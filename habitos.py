"""12.129: tus hábitos, con su racha. Lógica pura: qué días toca, si ya lo hiciste y cómo vas."""
import datetime
import re
import unicodedata

DIAS = ("lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo")
_NUEVO = re.compile(r"^\W*(?:jarvis\W+)?(?:(?:nuevo|crea(?:\s+(?:el|un))?|agrega(?:\s+(?:el|un))?|quiero\s+(?:crear\s+|empezar\s+)?(?:el|un)|empiezo\s+(?:el|un))\s+h[aá]bito)(?:\s+nuevo)?\s*(?::|de|para)?\s+(.{3,90}?)\s*\.?$", re.I)
_HECHO = re.compile(r"^(?:jarvis )?(?:marca|cumpli(?: con)?|hoy cumpli(?: con)?|ya cumpli(?: con)?)(?: (?:el )?habito(?: de)?)? (.{3,60})$")
_YA = re.compile(r"^(?:jarvis )?(?:ya|hoy(?: ya| si)?) (.{4,60})$")
_VER = re.compile(r"^(?:jarvis )?(?:como van? (?:mis|los) habitos|mis habitos|que habitos (?:tengo|me faltan)(?: hoy)?|que (?:me )?falta de mis habitos)$")
_QUITA = re.compile(r"^(?:jarvis )?(?:borra|quita|elimina) (?:el )?habito (?:de )?(.{3,60})$")
_VACIAS = {"el", "la", "los", "las", "de", "del", "un", "una", "mi", "mis", "por", "al", "a", "con", "en", "y", "minutos", "horas", "hora", "todos", "dias", "hoy", "ya", "habito", "que", "me", "he"}


def norm(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", "".join(c for c in t if unicodedata.category(c) != "Mn"))).strip()


def leer_nuevo(text):
    """«nuevo hábito: caminar 30 minutos de lunes a viernes» → {"nombre", "dias": [0..6], "veces": 0} o None."""
    m = _NUEVO.match(str(text or "").strip())
    if not m:
        return None
    s, t = m.group(1).strip(), None
    dias, veces = list(range(7)), 0
    t = re.search(r"[,\s]+(?:(\d)|una|dos|tres|cuatro|cinco|seis)\s+(?:veces|vez|d[ií]as)\s+(?:a|por)\s+(?:la\s+)?semana$", s, re.I)
    if t:
        w = t.group(0).split()[0].strip(",").lower()
        veces = int(t.group(1)) if t.group(1) else {"una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6}[norm(w)]
        veces, s = max(1, min(7, veces)), s[:t.start()]
    else:
        t = re.search(r"[,\s]+(?:de\s+)?lunes\s+a\s+(viernes|s[aá]bado)$", s, re.I)
        d = r"(?:lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bados?|domingos?)"
        u = re.search(rf"[,\s]+(?:los\s+|cada\s+|el\s+)?({d}(?:(?:\s*,\s*|\s+y\s+){d})*)$", s, re.I)
        v = re.search(r"[,\s]+(?:todos\s+los\s+d[ií]as|cada\s+d[ií]a|diario|a\s+diario|diariamente)$", s, re.I)
        if t:
            dias, s = list(range(5 if norm(t.group(1)) == "viernes" else 6)), s[:t.start()]
        elif u:
            dias, s = sorted({DIAS.index(re.sub(r"s$", "", x) if x.startswith(("sab", "dom")) else x) for x in re.findall(r"lunes|martes|miercoles|jueves|viernes|sabados?|domingos?", norm(u.group(1)))}), s[:u.start()]
        elif v:
            s = s[:v.start()]
    s = s.strip(" ,.")
    return {"nombre": s[0].upper() + s[1:], "dias": dias, "veces": veces} if len(s) >= 3 else None


def _raices(t):
    out = set()
    for w in norm(t).split():
        if w in _VACIAS or w.isdigit() or len(w) < 3:
            continue
        w = {"hice": "hac", "lei": "lee", "leyo": "lee", "leido": "lee", "dormi": "dorm", "corri": "corr", "fui": "ir"}.get(w, w)
        out.add(re.sub(r"(?:ando|iendo|ado|ido|ar|er|ir|e|i|o|a|s)$", "", w)[:7] or w)
    return out


def cual(items, dicho):
    """El hábito del que hablas, o None. «ya caminé» → «Caminar 30 minutos»."""
    q = _raices(dicho)
    c = [(len(q & _raices(h["nombre"])) / max(1, len(q)), h) for h in items]
    c = sorted((x for x in c if x[0] >= 0.5), key=lambda x: -x[0])
    return c[0][1] if c and (len(c) == 1 or c[0][0] > c[1][0]) else None


def orden(text, t):
    """→ ("nuevo", {...}) · ("ver",) · ("quita", cuál) · ("hecho", cuál) · ("ya", cuál) · None."""
    n = leer_nuevo(text)
    if n:
        return "nuevo", n
    if _VER.match(t):
        return ("ver",)
    for rx, k in ((_QUITA, "quita"), (_HECHO, "hecho"), (_YA, "ya")):
        m = rx.match(t)
        if m:
            return k, m.group(1)
    return None


def toca(h, d):
    return bool(h["veces"]) or d.weekday() in h["dias"]


def _semana(h, d):
    lun = d - datetime.timedelta(days=d.weekday())
    return sum((lun + datetime.timedelta(days=i)).isoformat() in h["hechos"] for i in range(7))


def pendiente(h, hoy):
    if hoy.isoformat() in h["hechos"] or not toca(h, hoy):
        return False
    return not h["veces"] or _semana(h, hoy) < h["veces"]


def racha(h, hoy):
    """Días seguidos (de los que tocaban) o, si es por veces a la semana, semanas seguidas. Hoy sin hacer todavía no la rompe."""
    desde = datetime.date.fromisoformat(h["desde"])
    if h["veces"]:
        n, d = (1 if _semana(h, hoy) >= h["veces"] else 0), hoy - datetime.timedelta(days=7)
        while d >= desde - datetime.timedelta(days=6) and _semana(h, d) >= h["veces"]:
            n, d = n + 1, d - datetime.timedelta(days=7)
        return n
    n, d = 0, hoy
    while d >= desde:
        if d.isoformat() in h["hechos"]:
            n += 1
        elif d.weekday() in h["dias"] and d != hoy:
            break
        d -= datetime.timedelta(days=1)
    return n


def linea(h, hoy):
    r = racha(h, hoy)
    u = ("semana", "semanas") if h["veces"] else ("día", "días")
    if h["veces"]:
        est = f"{_semana(h, hoy)} de {h['veces']} esta semana"
    else:
        est = "hecho hoy" if hoy.isoformat() in h["hechos"] else "falta hoy" if toca(h, hoy) else "hoy no toca"
    return f"{h['nombre']}: {est}" + (f", racha de {r} {u[r != 1]}" if r else "")
