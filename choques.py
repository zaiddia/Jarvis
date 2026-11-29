"""12.77: choques de agenda. Lógica pura.

Al agendar algo con hora, se compara con el horario de clases y con los demás eventos y citas de ese día. Si se cruzan,
se avisa y se propone la primera hora libre del mismo día (entre las 6 a. m. y las 8 p. m.).
"""
import datetime

DAY_START, DAY_END = 6 * 60, 20 * 60


def _m(hhmm):
    try:
        h, m = str(hhmm).strip()[:5].split(":")
        return int(h) * 60 + int(m)
    except (ValueError, AttributeError):
        return None


def _hhmm(mins):
    return f"{mins // 60:02d}:{mins % 60:02d}"


def busy(day, classes=(), events=(), citas=(), off=False):
    """[(inicio, fin, qué)] en minutos del día. classes: horario.items; events: [{titulo, inicio iso, fin iso, todo_el_dia}];
    citas: [{que, fecha, hora}] (se cuentan 60 min)."""
    out = []
    if not off:
        for c in classes:
            if c.get("dia") == day.weekday():
                a, b = _m(c.get("inicio")), _m(c.get("fin"))
                if a is not None and b is not None and b > a:
                    what = "clase" + (f" con {c['curso']}" if c.get("curso") else "") + (f" ({c['materia']})" if c.get("materia") else "")
                    out.append((a, b, what))
    for e in events:
        if e.get("todo_el_dia") or str(e.get("inicio", ""))[:10] != day.isoformat():
            continue
        a = _m(str(e.get("inicio", ""))[11:16])
        b = _m(str(e.get("fin", ""))[11:16]) if str(e.get("fin", ""))[:10] == day.isoformat() else None
        if a is not None:
            out.append((a, b if b and b > a else a + 60, f"«{str(e.get('titulo', 'un evento'))[:60]}»"))
    for c in citas:
        if str(c.get("fecha", ""))[:10] == day.isoformat() and _m(c.get("hora")) is not None:
            a = _m(c["hora"])
            out.append((a, a + 60, f"«{str(c.get('que', 'una cita'))[:60]}»"))
    return sorted(out)


def clashes(day, hhmm, minutes=60, **kw):
    """Lo que se cruza con [hhmm, hhmm+minutes) ese día. → [(inicio, fin, qué)]."""
    a = _m(hhmm)
    if a is None:
        return []
    b = a + max(10, int(minutes or 60))
    return [x for x in busy(day, **kw) if x[0] < b and a < x[1]]


def free_slot(day, hhmm, minutes=60, **kw):
    """La primera hora libre del mismo día a partir de la pedida (o antes, si después no hay). → "HH:MM" o ""."""
    a = _m(hhmm)
    if a is None:
        return ""
    dur = max(10, int(minutes or 60))
    bs = busy(day, **kw)

    def ok(s):
        return DAY_START <= s and s + dur <= DAY_END and all(not (x[0] < s + dur and s < x[1]) for x in bs)
    cands = sorted({x[1] for x in bs if x[1] >= a} | {a})
    for s in cands:
        s = ((s + 4) // 5) * 5
        if ok(s):
            return _hhmm(s)
    for s in sorted({x[1] for x in bs if x[1] < a}, reverse=True):
        if ok(s):
            return _hhmm(s)
    return ""


def warning(day, hhmm, minutes=60, **kw):
    """« Ojo: a esa hora tienes clase con 9A (10:00 a 10:55). La primera hora libre es 11:00.» o ""."""
    cs = clashes(day, hhmm, minutes, **kw)
    if not cs:
        return ""
    what = "; ".join(f"{w} ({_hhmm(a)} a {_hhmm(b)})" for a, b, w in cs[:2])
    alt = free_slot(day, hhmm, minutes, **kw)
    return f" Ojo: a esa hora ya tienes {what}." + (f" La primera hora libre ese día es a las {alt}." if alt else "")


def parse_day(s):
    try:
        return datetime.date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


__all__ = ["busy", "clashes", "free_slot", "warning", "parse_day"]
