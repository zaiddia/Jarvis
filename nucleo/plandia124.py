"""12.124: «planea mi día», «¿me alcanza el tiempo?», «¿qué pasa si aplazo calificar 7A?», «calificar 7A me toma 40 minutos»,
«empiezo a calificar 7A» … «terminé».

Usa tus pendientes y compromisos, tu horario de clases y tu calendario. La cuenta está en plandia.py (sin IA).
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import difflib
import os
import re
import time

import calendario
import compromisos
import horario
import notas
import plandia as PD
from nucleo import J


def pd124_tasks():
    """(tareas para acomodar, citas con hora fija)."""
    out, fijas, seen = [], [], set()
    for src in (notas.pending(), compromisos.pending()):
        for x in src:
            k = PD.norm(x["texto"])
            if k in seen:
                continue
            seen.add(k)
            m, _de = PD.estimar(x["id"], x["texto"])
            if x.get("fecha") and x.get("hora"):
                fijas.append((PD._dt(datetime.date.fromisoformat(x["fecha"]), x["hora"]), m, x["texto"]))
            else:
                out.append({"id": x["id"], "texto": x["texto"], "vence": x.get("fecha") or "", "min": m, "orden": str(x.get("creado", ""))})
    return out[:80], fijas


def _busy124(fijas):
    evs = []
    try:
        for e in calendario.upcoming(limit=200):
            a, b = (datetime.datetime.fromisoformat(e[k]).replace(tzinfo=None) for k in ("inicio", "fin"))
            evs.append((a, b))
    except Exception as e:                              # noqa: BLE001
        J.log_terminal(f"Plan del día: sin calendario ({str(e)[:80]}).", "AVISO")
    evs += [(a, a + datetime.timedelta(minutes=m)) for a, m, _t in fijas]

    def of(dia):
        cl = [] if horario._off(dia) else [(PD._dt(dia, x["inicio"]), PD._dt(dia, x["fin"])) for x in horario.items if x["dia"] == dia.weekday()]
        return cl + [(a, b) for a, b in evs if a.date() <= dia <= b.date()]
    return of


def pd124_plan(now=None, no_antes=None):
    now = (now or datetime.datetime.now()).replace(tzinfo=None)
    ts, fijas = pd124_tasks()
    return PD.planear(now, ts, _busy124(fijas), J.settings["plan_start"], J.settings["plan_end"], no_antes), ts


def _find124(txt, ts):
    ws = PD._ws(txt)
    best = max(ts, key=lambda x: len(ws & PD._ws(x["texto"])), default=None)
    if best and ws & PD._ws(best["texto"]):
        return best
    m = difflib.get_close_matches(PD.norm(txt), [PD.norm(x["texto"]) for x in ts], n=1, cutoff=0.6)
    return next((x for x in ts if m and PD.norm(x["texto"]) == m[0]), None)


_PD_DAY124 = re.compile(r"^(?:jarvis\s+)?(?:mi (?:jornada|dia) (?:es|va)|trabajo|planea mi dia) (?:de|desde) (?:las? )?(.+?) (?:a|hasta) (?:las? )?(.+)$")
_J124 = r"^(?:jarvis\s+)?"
_PD_NEW124 = re.compile(_J124 + r"(?:planea|planeame|organiza|organizame|arma|armame|programa) (?:mi|el) dia(?: de hoy)?$|" + _J124 + r"(?:que|como) (?:hago primero hoy|organizo mi dia)$")
_PD_FIT124 = re.compile(_J124 + r"(?:si )?(?:me (?:va a )?alcanza(?:r)? el tiempo|alcanzo a (?:hacer|terminar) todo|voy bien de tiempo)(?: (?:hoy|esta semana|para todo))?$")
_PD_IF124 = re.compile(_J124 + r"que pasa si (?:aplazo|dejo|pospongo) (.+?)(?: para (manana|pasado manana|el \w+|la otra semana))?$")
_PD_EST124 = re.compile(_J124 + r"(.+?) (?:me toma|me lleva|se demora|me demora|me gasta|me tardo)(?: como| unos| unas)? (\d{1,3}|una|media|dos|tres) (minutos?|horas?)$")
_PD_GO124 = re.compile(_J124 + r"(?:ya )?(?:empiezo|comienzo|arranco)(?: a| con)? (.+)$")
_PD_END124 = re.compile(_J124 + r"(?:ya )?(?:termine|acabe)(?: (?:de |con )?(.+))?$")


def plandia124_voice(text, t):
    now = datetime.datetime.now()
    m = _PD_DAY124.match(t)
    if m:
        a, b = (re.fullmatch(r"(\d{1,2})(?::(\d\d))?\s*(am|pm|a m|p m|de la manana|de la tarde|de la noche)?", x.strip()) for x in m.groups())
        if not a or not b:
            return False
        h1, h2 = int(a.group(1)), int(b.group(1))
        h1 += 12 if a.group(3) in ("pm", "p m", "de la tarde", "de la noche") and h1 < 12 else 0
        h2 += 12 if h2 < 12 and (b.group(3) in ("pm", "p m", "de la tarde", "de la noche") or h2 <= h1) else 0
        if not h1 < h2 <= 23:
            return False
        J.apply_settings({"plan_start": f"{h1:02d}:{a.group(2) or '00'}", "plan_end": f"{h2:02d}:{b.group(2) or '00'}"})
        J.reply(f"Listo: planeo tu día entre las {J.settings['plan_start']} y las {J.settings['plan_end']}.", "PLAN")
        return True
    if _PD_NEW124.match(t) or _PD_FIT124.match(t):
        plan, ts = pd124_plan(now)
        if not ts:
            J.reply("No tienes pendientes anotados. Dime qué hay que hacer: «recuérdame calificar 7A para el viernes».", "PLAN")
        elif _PD_FIT124.match(t):
            J.reply(PD.riesgos(plan, now.date()), "PLAN")
        else:
            J.reply(PD.hablar(plan, now.date()) + ("" if any(PD.estimar(x["id"], x["texto"])[1] != "aproximado" for x in ts) else
                                                 " Los tiempos son aproximados; corrígeme así: «calificar 7A me toma 40 minutos»."), "PLAN")
        return True
    m = _PD_IF124.match(t)
    if m:
        antes, ts = pd124_plan(now)
        x = _find124(m.group(1), ts)
        if not x:
            return False
        w = m.group(2) or "manana"
        d = now.date() + datetime.timedelta(days=1) if w == "manana" else notas.parse_when(w, now)[0] or now.date() + datetime.timedelta(days=7)
        malo = PD.comparar(antes, pd124_plan(now, {x["id"]: d})[0])
        J.reply(f"Si dejas «{x['texto']}» para {PD.dia_txt(d, now.date())}, " + ("todo lo demás sigue a tiempo." if not malo else
                "queda tarde: " + "; ".join(f"{y['texto']} (vence {PD.dia_txt(y['vence'], now.date())})" for y in malo[:4]) + "."), "PLAN")
        return True
    m = _PD_EST124.match(t)
    if m:
        x = _find124(m.group(1), pd124_tasks()[0])
        if not x:
            return False
        n = {"una": 1, "media": 0.5, "dos": 2, "tres": 3}.get(m.group(2)) or int(m.group(2))
        mins = max(1, round(n * (60 if m.group(3).startswith("hora") else 1)))
        PD.data["est"][x["id"]] = mins
        PD.aprender(x["texto"], mins)
        PD.save()
        J.reply(f"Anotado: «{x['texto']}» te toma {mins} minutos.", "PLAN")
        return True
    m = _PD_GO124.match(t)
    if m:
        x = _find124(m.group(1), pd124_tasks()[0])
        if not x:
            return False
        PD.data["cur"] = {"id": x["id"], "texto": x["texto"], "t": time.time()}
        PD.save()
        J.reply(f"Cuento el tiempo de «{x['texto']}». Al terminar di «terminé».", "PLAN")
        return True
    m = _PD_END124.match(t)
    if m and PD.data["cur"]:
        c = PD.data["cur"]
        if m.group(1) and not PD._ws(m.group(1)) & PD._ws(c["texto"]):
            return False
        mins = round((time.time() - c["t"]) / 60)
        PD.data["cur"] = None
        PD.data["est"].pop(c["id"], None)
        PD.save()
        if 2 <= mins <= 480:
            PD.aprender(c["texto"], mins)
        if any(n["id"] == c["id"] for n in notas.notes):
            notas.set_done(c["id"])
        else:
            compromisos.done(c["id"])
        J.reply(f"Hecho «{c['texto']}»" + (f" en {mins} minutos; lo tendré en cuenta la próxima vez." if 2 <= mins <= 480 else "."), "PLAN")
        return True
    return False


def plandia124_start():
    PD.configure(os.path.join(J.CONFIG_DIR, "plandia.json"))


__all__ = ["pd124_tasks", "pd124_plan", "plandia124_voice", "plandia124_start"]
