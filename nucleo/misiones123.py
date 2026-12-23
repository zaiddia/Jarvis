"""12.123: misiones: «misión: que los que van perdiendo en 7A se recuperen antes del 15 de marzo».

Propone un plan, lo apruebas, y cada día hace lo que toca, mide con tus notas y te avisa. Las órdenes corren con las reglas
del celular (nada de borrar ni apagar) y solo si preparan o consultan; el resto pide tu «sí». La lógica está en misiones.py.
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import os
import re
import threading
import time

import aula
import misiones as MI
import notas
import seguimiento
from nucleo import J

_mi_busy123 = threading.Lock()


def mi123_course(text):
    t = MI.norm(text)
    cs = sorted(set(aula.data.get("cursos", {})) | set(seguimiento.data), key=len, reverse=True)
    for c in cs:
        if re.search(rf"(?<!\w){re.escape(MI.norm(c))}(?!\w)", t):
            return c
    for m in re.finditer(r"\b(\d{1,2})\s?([a-z])\b", t):
        c = aula.find_course(m.group(1) + m.group(2))
        if c:
            return c
    return ""


def mi123_averages(curso):
    """El promedio de cada estudiante; con varias asignaturas en el curso, las de ese nombre exacto."""
    names = set(aula.students(curso)) | set(seguimiento.data.get(curso, {}))
    return {n: seguimiento.average(curso, n) for n in names}


def mi123_measure(m):
    md = m.get("medida")
    return MI.medir(m, mi123_averages(md["curso"]), md["umbral"]) if md else None


def _mi123_context(curso, base):
    acts = {}
    for n in base:
        for x in seguimiento.data.get(curso, {}).get(n, []):
            acts.setdefault(x["actividad"], []).append(x["nota"])
    low = sorted(acts.items(), key=lambda kv: sum(kv[1]) / len(kv[1]))[:3]
    return (f"curso {curso}; {len(base)} estudiantes por debajo de {J.settings['risk_grade']}. Las actividades donde peor les fue: " +
            "; ".join(f"«{a}» (promedio {sum(v) / len(v):.1f})" for a, v in low))


def _mi123_default(curso, limite):
    hoy = datetime.date.today()
    dias = max(7, (datetime.date.fromisoformat(limite) - hoy).days) if limite else 28
    return {"pasos": [{"titulo": f"Revisar quiénes están en riesgo en {curso}", "tipo": "jarvis", "orden": f"quiénes están en riesgo en {curso}", "dia": 0},
                      {"titulo": "Preparar el plan de recuperación", "tipo": "jarvis", "orden": f"haz el plan de recuperación de {curso}", "dia": 0},
                      {"titulo": "Entregar el plan y hablar con los estudiantes", "tipo": "tu", "dia": min(3, dias)},
                      {"titulo": "Hablar con las familias de quienes no han avanzado", "tipo": "tu", "dia": dias // 2},
                      {"titulo": "Aplicar la evaluación de recuperación y anotar las notas", "tipo": "tu", "dia": max(1, dias - 5)}]}


def mi123_plan(objetivo, limite, curso, base, anterior=None):
    ctx = _mi123_context(curso, base) if base else (f"curso {curso}" if curso else "")
    try:
        if J.state.get("ai") != "ok":
            raise RuntimeError("la IA no está conectada")
        pasos = MI.plan_clean(J._extract_json(J.ai_chat([{"role": "user", "content": MI.plan_prompt(objetivo, limite, ctx, anterior=anterior)}],
                                                        json_mode=True, max_tokens=1800)), limite=limite)
        if len(pasos) >= 2:
            return pasos
    except Exception as e:                              # noqa: BLE001
        J.log_terminal(f"Misión: no pude planear con la IA ({getattr(e, 'why', e)}).", "AVISO")
    return MI.plan_clean(_mi123_default(curso, limite), limite=limite) if curso and base else []


def mi123_new(objetivo):
    """Arma la propuesta y pide permiso. → la misión o None."""
    f, _h = notas.parse_when(objetivo)
    limite = f.isoformat() if f and f > datetime.date.today() else ""
    curso = mi123_course(objetivo)
    medida, base = None, {}
    if curso and MI.es_recuperacion(objetivo):
        umb = float(J.settings["risk_grade"])
        base = {n: v for n, v in mi123_averages(curso).items() if v is not None and v < umb}
        if not base:
            J.notify(f"En {curso} nadie va por debajo de {str(umb).replace('.', ',')} con las notas que tengo: esa misión no hace falta todavía.", "MISIÓN")
            return None
        medida = {"tipo": "recuperacion", "curso": curso, "umbral": umb, "base": base}
    pasos = mi123_plan(objetivo, limite, curso, base)
    if not pasos:
        J.notify("No pude armar el plan de esa misión. Revisa que la IA esté conectada y vuelve a pedirla.", "MISIÓN")
        return None
    m = MI.nueva(objetivo, limite, pasos, medida)
    resumen = (f"Empieza con {len(base)} estudiantes por debajo de {str(medida['umbral']).replace('.', ',')} y mido con tus notas. " if medida else "")

    def ok():
        m["estado"] = "activa"
        MI.nota(m, "Aprobaste el plan.")
        MI.save()
        J.notify(f"Empieza la misión {m['n']}. Cada día hago lo que me toca y te aviso lo tuyo.", "MISIÓN")
        mi123_day(m, forzar=True)

    def no():
        m["estado"] = "cancelada"
        MI.save()
        J.reply("Vale, no empiezo esa misión.", "MISIÓN")
    J.request_approval("mision", f"Empezar la misión {m['n']}: {objetivo[:110]}", resumen + "\n" + MI.plan_txt(pasos), on_ok=ok, on_no=no, ttl=24 * 3600,
                       say=f"Misión {m['n']}: {len(pasos)} pasos. {resumen}" + " ".join(f"{i + 1}, {p['titulo']}." for i, p in enumerate(pasos[:5])) +
                           " ¿Empiezo? Di «sí» o «no».")
    return m


def mi123_run_step(m, p):
    """Una orden de la misión, con las reglas del celular. → True si salió."""
    J.log_terminal(f"Misión {m['n']}: {p['orden']}", "MISIÓN")
    old = getattr(J._tl, "via", None)
    J._tl.via = "tarea"                                 # una misión no puede aprobar sus propias cosas
    try:
        res = str(J.telegram_run(p["orden"]) or "").strip()
    except Exception as e:                              # noqa: BLE001
        res = f"No pude hacerlo: {e}"
    finally:
        J._tl.via = old
    bad = bool(re.match(r"^(?:no pude|por seguridad|no encuentro|no tengo|falta|necesito la ia|para .{0,40}necesito)", MI.norm(res))) or not res
    p.update(estado="falló" if bad else "hecho", resultado=res[:500], hecho=datetime.date.today().isoformat())
    MI.nota(m, f"{'No salió' if bad else 'Hecho'}: {p['titulo']}. {res[:200]}")
    MI.save()
    return not bad


def _mi123_ask_step(m, p):
    p["estado"] = "por aprobar"

    def ok():
        with _mi_busy123:
            good = mi123_run_step(m, p)
        J.notify(f"Misión {m['n']}: {'hice' if good else 'no pude hacer'} «{p['titulo']}». {p['resultado'][:200]}", "MISIÓN")

    def no():
        p["estado"] = "omitido"
        MI.nota(m, f"No aprobaste: {p['titulo']}.")
        MI.save()
    J.request_approval("mision", f"Misión {m['n']}: {p['titulo']}", f"Orden: «{p['orden']}»", on_ok=ok, on_no=no, ttl=20 * 3600, quiet=True)


def mi123_replan(m, av):
    hechos = [p["titulo"] for p in m["pasos"] if p["estado"] == "hecho"]
    md = m.get("medida") or {}
    base = {n: v for n, v in (md.get("base") or {}).items() if not av or n in av["faltan"]}
    pasos = mi123_plan(m["objetivo"], m["limite"], md.get("curso", ""), base, {"hecho": hechos, "avance": MI.avance_txt(m, av)})
    m["replaneada"] = datetime.date.today().isoformat()
    MI.save()
    if not pasos:
        return

    def ok():
        m["pasos"] = [p for p in m["pasos"] if p["estado"] == "hecho"] + pasos
        MI.nota(m, "Cambiamos el plan.")
        MI.save()
        J.notify(f"Listo, la misión {m['n']} sigue con el plan nuevo.", "MISIÓN")
    J.request_approval("mision", f"Cambiar el plan de la misión {m['n']}", f"Llevamos {MI.SEMANAS_SIN_MEJORA} semanas sin mejora. {MI.avance_txt(m, av)}.\n" + MI.plan_txt(pasos),
                       on_ok=ok, on_no=lambda: J.reply("Vale, seguimos con el plan que hay.", "MISIÓN"), ttl=48 * 3600, quiet=True)
    J.notify(f"La misión {m['n']} no está avanzando. Te dejé un plan distinto para aprobar.", "MISIÓN")


def mi123_day(m, forzar=False, hoy=None):
    """La revisión del día de una misión."""
    hoy = hoy or datetime.date.today()
    if J.alto124["on"] or m["estado"] != "activa" or (m["revisada"] == hoy.isoformat() and not forzar):
        return
    with _mi_busy123:
        av = mi123_measure(m)
        if av:
            MI.anotar_avance(m, av, hoy)
        fin = MI.terminada(m, av, hoy)
        if fin:
            m["estado"], m["revisada"] = fin, hoy.isoformat()
            MI.nota(m, f"Terminó: {fin}. {MI.avance_txt(m, av)}.")
            MI.save()
            J.notify((f"¡Misión {m['n']} lograda! " if fin == "lograda" else f"Se cumplió el plazo de la misión {m['n']}. ") + MI.resumen(m, av) +
                     (" Si quieres seguir, créala otra vez con una fecha nueva." if fin == "vencida" else ""), "MISIÓN")
            return
        for p in m["pasos"]:
            if p["estado"] == "por aprobar" and m["revisada"] != hoy.isoformat():
                p["estado"] = "pendiente"              # nadie respondió ayer: se vuelve a preguntar
        ready = J.state.get("ai") == "ok" and not J.is_offline()
        hechos, tuyos, corridos, espera = [], [], 0, False
        for p in MI.tocan(m, hoy):
            if p["tipo"] == "tu":
                p["estado"] = "avisado"
                tuyos.append(p["titulo"])
            elif p["permiso"] or not MI.segura(p["orden"]):
                _mi123_ask_step(m, p)
                tuyos.append(f"aprobar «{p['titulo']}»")
            elif not ready:
                espera = True                          # sin internet o sin IA: se intenta más tarde
            elif corridos < 3:
                corridos += 1
                (hechos if mi123_run_step(m, p) else tuyos).append(p["titulo"] if p["estado"] == "hecho" else f"revisar «{p['titulo']}», que no me salió")
        if not espera:
            m["revisada"] = hoy.isoformat()
        MI.save()
        stuck = ready and MI.estancada(m, hoy)
    if hechos or tuyos:
        J.notify(f"Misión {m['n']}: " + (f"hice {'; '.join(hechos)}. " if hechos else "") + (f"Te toca: {'; '.join(tuyos)}. " if tuyos else "") +
                 (f"Vamos en {MI.avance_txt(m, av)}." if av else ""), "MISIÓN")
    if stuck:
        mi123_replan(m, av)


def misiones123_tick(now=None):
    now = now or datetime.datetime.now()
    if not 7 <= now.hour < 20:
        return
    for m in list(MI.activas()):
        mi123_day(m, hoy=now.date())


_MI_NEW123 = re.compile(r"^(?:jarvis[, ]+)?(?:(?:crea|empieza|inicia|nueva)\s+(?:una\s+)?(?:nueva\s+)?misi[oó]n|tu misi[oó]n(?: es)?|misi[oó]n)\s*(?::|,|\bes\b|\bpara\b|\bde\b)?\s+(.{8,})$", re.I)
_MI_ASK123 = re.compile(r"^(?:jarvis\s+)?(?:como van? (?:la|las|mi|mis) mision(?:es)?|que misiones (?:tengo|hay)|mis misiones|estado de (?:la|las) mision(?:es)?)(?: (\d{1,3}))?$")
_MI_CTL123 = re.compile(r"^(?:jarvis\s+)?(pausa|reanuda|continua|cancela|termina|cierra|revisa)\s+(?:la\s+)?mision(?: (\d{1,3}))?$")
_MI_DONE123 = re.compile(r"^(?:jarvis\s+)?(?:ya\s+)?(.+?)\s+(?:de|en|para)\s+la\s+mision(?: (\d{1,3}))?$")


def misiones123_voice(text, t):
    if "mision" not in t:
        return False
    m = _MI_ASK123.match(t)
    if m:
        if m.group(1):
            x = MI.buscar(m.group(1))
            J.reply(MI.resumen(x, mi123_measure(x)) if x else f"No tengo la misión {m.group(1)}.", "MISIÓN")
        else:
            viv = [x for x in MI.data["misiones"] if x["estado"] in ("activa", "pausada")]
            J.reply(" ".join(MI.resumen(x, mi123_measure(x)) for x in viv[:3]) or "No tienes misiones. Di, por ejemplo, «misión: que los que van perdiendo "
                    "en 7A se recuperen antes del 15 de marzo».", "MISIÓN")
        return True
    m = _MI_CTL123.match(t)
    if m:
        x = MI.buscar(m.group(2))
        if not x or x["estado"] not in ("activa", "pausada"):
            J.reply("¿Cuál misión? Dime el número: «" + m.group(1) + " la misión 1».", "MISIÓN")
            return True
        if m.group(1) == "revisa":
            if x["estado"] != "activa":
                J.reply(f"La misión {x['n']} está en pausa. Di «reanuda la misión {x['n']}».", "MISIÓN")
                return True
            J.reply(f"Reviso la misión {x['n']}.", "MISIÓN")
            J.start_job(f"Misión {x['n']}", lambda: mi123_day(x, forzar=True), "mision")
            return True
        x["estado"] = {"pausa": "pausada", "reanuda": "activa", "continua": "activa"}.get(m.group(1), "cancelada")
        MI.nota(x, f"La dejaste {x['estado']}.")
        MI.save()
        J.reply(f"Misión {x['n']} {x['estado']}." + (" Lo que ya preparé queda guardado." if x["estado"] == "cancelada" else ""), "MISIÓN")
        return True
    m = _MI_DONE123.match(t)
    if m and re.match(r"^(?:jarvis )?(?:ya )?(?:hice|hable|termine|complete|listo|aplique|entregue|envie|reuni|me reuni|revise|califique|anote)\b", t):
        x = MI.buscar(m.group(2))
        p = MI.paso(x, m.group(1)) if x else None
        if not p:
            J.reply("¿Qué paso y de cuál misión? Di «ya hice el paso 2 de la misión 1».", "MISIÓN")
            return True
        p.update(estado="hecho", hecho=datetime.date.today().isoformat(), resultado="Lo hiciste tú.")
        MI.nota(x, f"Hecho: {p['titulo']}.")
        MI.save()
        J.reply(f"Marcado: {p['titulo']}. {MI.resumen(x, mi123_measure(x))}", "MISIÓN")
        return True
    m = _MI_NEW123.match(text.strip())
    if m:
        if getattr(J._tl, "via", None) in ("enlace", "mcp", "tarea"):
            J.reply("Las misiones las creas tú, no un enlace ni una tarea.", "MISIÓN")
            return True
        if len([x for x in MI.data["misiones"] if x["estado"] in ("activa", "pausada")]) >= MI.MAX_ACTIVAS:
            J.reply(f"Ya hay {MI.MAX_ACTIVAS} misiones. Cierra una antes de empezar otra.", "MISIÓN")
            return True
        obj = m.group(1).strip(" .")
        J.reply("Armo el plan de la misión y te lo muestro antes de empezar.", "MISIÓN")
        J.start_job("Planeando la misión", lambda: mi123_new(obj), "mision")
        return True
    return False


def _mi123_worker():
    time.sleep(240)
    while True:
        try:
            misiones123_tick()
        except Exception as e:                          # noqa: BLE001
            J.note_error("MISIÓN", e)
        time.sleep(900)


def misiones123_start():
    MI.configure(os.path.join(J.CONFIG_DIR, "misiones.json"))
    threading.Thread(target=_mi123_worker, daemon=True, name="misiones").start()


__all__ = ["mi123_course", "mi123_averages", "mi123_measure", "mi123_plan", "mi123_new", "mi123_run_step", "mi123_replan", "mi123_day", "misiones123_tick",
           "misiones123_voice", "misiones123_start"]
