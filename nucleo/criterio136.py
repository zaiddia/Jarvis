"""12.136: «aprende a calificar como yo» y «califica estos trabajos».

Le muestras de tres a cinco trabajos, le dices tu nota y por qué, y desde ahí revisa con tu criterio. Cada nota dice en qué parte del trabajo se
basa; las dudosas se revisan dos veces y, si no coinciden, decides tú. «Califica estos trabajos» revisa uno por archivo y deja una tabla en Excel.
Ninguna nota se anota sin tu «sí». La lógica está en criterio.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import os
import re
import threading
import time

import aprobaciones
import asignaturas
import aula
import bitacora
import criterio as CR
import seguimiento
from nucleo import J

cr136 = {"on": False, "asig": "", "n": 0, "ult": None, "aprob": None, "lote": None, "stop": False}
_cr_lock136 = threading.Lock()
MAX_LOTE136 = 45


def _cr_asig136(dicha):
    """La asignatura que nombraste, como está en tus ajustes; si no dijiste, la que estás usando."""
    if not dicha:
        return J.current_subject(aula.data.get("activo") or "") or "General"
    return next((s for s in J.subject_choices() if CR.norm(s) == CR.norm(dicha)), "") or next((s for s in J.subject_choices() if CR.norm(dicha) in CR.norm(s)), "") or dicha.capitalize()


def cr136_ctx(asig):
    return CR.contexto(asig or "General")


def cr136_segunda(res, otra):
    """Si la nota es dudosa (la IA no está segura, o queda entre perder y pasar), una segunda revisión por su cuenta."""
    if not CR.dudosa(res):
        return res
    try:
        J.log_terminal("Nota dudosa: la reviso por segunda vez.", "REVISION")
        return CR.junta(res, otra())
    except Exception as e:                              # noqa: BLE001  (sin segunda opinión queda la primera)
        J.log_terminal(f"No pude hacer la segunda revisión: {str(e)[:100]}", "AVISO")
        return res


def cr136_vista(res, quien="", curso="", asig="", que=""):
    """Después de cada revisión. → (lo que se muestra, lo que se dice o None para lo de siempre). En los ejemplos no se adelanta la nota de Jarvis."""
    if not res.get("legible"):
        return res, None
    cr136["ult"] = {"res": res, "quien": quien, "curso": curso, "asig": asig or cr136["asig"] or "General", "que": que or res.get("que_es", ""), "t": time.time(), "usada": False}
    cr136["aprob"] = None
    if not cr136["on"]:
        return res, None
    cr136["ult"]["asig"] = cr136["asig"]
    a, e = len(res["aciertos"]), len(res["errores"])
    return ({**res, "nota": None, "justificacion_nota": "", "notas": [], "evidencias": []},
            f"Ya lo miré: {a} acierto{'s' if a != 1 else ''} y {e} error{'es' if e != 1 else ''}. No te digo mi nota todavía: ¿cuál le pones tú y por qué?")


def _cr_ultima136(seg=3600):
    u = cr136["ult"]
    return u if u and time.time() - u["t"] < seg else None


def _cr_tuya136(v, porque):
    u = cr136["ult"]
    r = CR.aprende(u["asig"], CR.ejemplo(u["res"], u["quien"]), v, porque)
    u["usada"] = True
    ia = r["ia"]
    dif = "" if ia is None else (" Yo le había puesto lo mismo." if abs(ia - v) < 0.05 else f" Yo le había puesto {CR.coma(ia)}.")
    if cr136["on"]:
        cr136["n"] += 1
        n = cr136["n"]
        if n >= 5:
            cr136["on"] = False
        J.reply(f"Anotado: {CR.coma(v)}.{dif} " + (f"Va{'n' if n > 1 else ''} {n}; muéstrame otro." if n < CR.MIN_EJ else
                                                       f"Ya tengo {n} ejemplos y desde ahora reviso con tu criterio en {u['asig']}. {CR.cuenta(u['asig'])}" +
                                                       (" Puedes mostrarme hasta cinco, o di «no más ejemplos»." if cr136["on"] else "")), "REVISION")
        return
    a = cr136["aprob"]
    if a and any(x["id"] == a["id"] for x in aprobaciones.pending()):
        aprobaciones.resolve(a["id"], False, "cambio de nota")      # la sugerida ya no vale: se propone la tuya
        J.socketio.emit("approvals", {"pending": aprobaciones.pending()})
    J.reply(f"Vale, {CR.coma(v)}.{dif} Lo tengo en cuenta para los próximos de {u['asig']}.", "REVISION")
    if u["quien"] and u["curso"]:
        cr136["aprob"] = J.propose_review_grade(u["curso"], u["quien"], u["que"], v, u["asig"] if u["asig"] != "General" else "")


def _cr_oye136(curso, estudiante, _act, nota, origen):
    """«Ponle 3,5 a Juan…» justo después de revisar su trabajo también enseña."""
    u = _cr_ultima136(8 * 3600)
    if origen == "voz" and u and not u["usada"] and u["quien"] == estudiante and u["res"].get("nota") is not None and asignaturas.split(curso)[0] == asignaturas.split(u["curso"])[0]:
        u["usada"] = True
        CR.aprende(u["asig"], CR.ejemplo(u["res"], u["quien"]), nota)


# ============================================================================ VARIOS TRABAJOS
def cr136_jobs():
    x = cr136["lote"]
    return [{"t": f"Calificando {x['tot']} trabajos", "s": int(time.time() - x["t"]), "parar": "Parar", "ev": "criterio_parar", "paso": f"{x['i']} de {x['tot']}"}] if x else []


@J.socketio.on("criterio_parar")
def handle_criterio_parar(data=None):
    cr136["stop"] = True
    return {"ok": bool(cr136["lote"])}


def _cr_quien136(archivo, curso):
    n = re.sub(r"\s+", " ", re.sub(r"[_\-.]+", " ", re.sub(r"\s*\(\d+\)$", "", os.path.splitext(archivo)[0]))).strip()
    names = aula.students(curso) if curso else []
    if names:
        try:
            return aula.find_student(n, names)[0] or "", n
        except (ValueError, KeyError, TypeError):
            pass
    return "", n


def cr136_lote(archivos, curso, asig, que=""):
    """Un trabajo por archivo (foto o PDF; el nombre del archivo es el del estudiante). → (filas, ruta del Excel)"""
    filas = []
    grado = f"{aula.grade_of(curso)}°" if curso and aula.grade_of(curso) else ""
    for i, (p, nom) in enumerate(archivos, 1):
        if cr136["stop"] or J.alto124["on"]:
            break
        cr136["lote"].update(i=i)
        J._emit_jobs()
        quien, escrito = _cr_quien136(nom, curso)
        try:
            pags = J.review_pages([{"ruta": p, "nombre": nom, "tipo": "pdf" if nom.lower().endswith(".pdf") else "imagen"}])
            try:
                res, doc = J.review_work(pags if len(pags) > 1 else pags[0], quien or escrito, que, "", grado, asig)
            finally:
                for x in pags:
                    if os.path.basename(x).startswith("jarvis_trabajo_"):
                        try:
                            os.remove(x)
                        except OSError:
                            pass
            filas.append({"quien": quien, "nombre": quien or escrito, "res": res, "doc": doc, "archivo": nom, "error": "" if res["legible"] else "no se lee bien"})
        except J.AIError as e:
            filas.append({"quien": quien, "nombre": quien or escrito, "res": None, "doc": "", "archivo": nom, "error": e.why})
            if getattr(e, "kind", "") in ("key", "config", "quota", "balance", "net"):
                break                                   # con los demás pasaría lo mismo
        except Exception as e:                          # noqa: BLE001
            filas.append({"quien": quien, "nombre": quien or escrito, "res": None, "doc": "", "archivo": nom, "error": str(e)[:120]})
    return filas, _cr_excel136(filas, curso, asig)


def _cr_excel136(filas, curso, asig):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    if not filas:
        return ""
    wb = Workbook()
    ws = wb.active
    ws.title = "Revisión"
    ws.append(["Estudiante", "Nota sugerida", "Tu nota", "Revisar", "En qué se basa", "Por corregir", "Mensaje para el estudiante", "Archivo"])
    limpio = lambda s: ("'" + s) if str(s).startswith(("=", "+", "-", "@")) else str(s)      # noqa: E731  (texto de una hoja: nunca una fórmula)
    for f in sorted(filas, key=lambda f: (0 if f["error"] else 1 if f["res"].get("duda") else 2, CR.norm(f["nombre"]))):
        r = f["res"] or {}
        ev = "; ".join(f"«{e['dice']}» ({e['cuenta']})" for e in r.get("evidencias") or []) or r.get("justificacion_nota", "")
        ws.append([limpio(f["nombre"]), None if f["error"] or r.get("duda") else r.get("nota"), None,
                   f["error"] or (f"Dudosa: {CR.coma(min(r['notas']))} o {CR.coma(max(r['notas']))}" if r.get("duda") else "" if f["quien"] or not curso else "No está en la lista"),
                   limpio(ev), limpio("; ".join(e["que_esta_mal"] for e in r.get("errores") or [])), limpio(r.get("retroalimentacion", "")), limpio(f["archivo"])])
        if ws.cell(ws.max_row, 4).value:
            ws.cell(ws.max_row, 4).fill = PatternFill("solid", fgColor="FFE699")
    for c, w in zip("ABCDEFGH", (28, 14, 10, 24, 60, 50, 50, 26)):
        ws.column_dimensions[c].width = w
    for fila in ws.iter_rows():
        for c in fila:
            c.alignment = Alignment(wrap_text=True, vertical="top")
            if c.row == 1:
                c.font = Font(bold=True)
    ws.freeze_panes = "B2"
    d = os.path.join(J.settings["output_dir"], "Revisiones")
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, f"Trabajos {curso or ''} {datetime.datetime.now():%Y-%m-%d %H%M%S}.xlsx".replace("  ", " "))
    wb.save(p)
    J.generated_files.add(p)
    return p


def _cr_lote_fin136(filas, path, curso, asig, que):
    ok = [f for f in filas if not f["error"] and not f["res"].get("duda") and f["res"].get("nota") is not None]
    dud = [f for f in filas if not f["error"] and f not in ok]
    mal = [f for f in filas if f["error"]]
    bitacora.add(f"Revisé {len(filas)} trabajos{' de ' + curso if curso else ''}", "archivo")
    J.ar124.update(hits=[path], t=time.time())
    J.notify(f"Revisé {len(filas)} trabajo{'s' if len(filas) != 1 else ''}: {len(ok)} con nota sugerida" + (f", {len(dud)} para que decidas tú" if dud else "") +
             (f" y {len(mal)} que no pude ({mal[0]['error']})" if mal else "") + f". La tabla está en Revisiones; di «ábrelo». {CR.cuenta(asig)}", "REVISION")
    listos = [f for f in ok if f["quien"]]
    if not (curso and listos):
        return
    key = asignaturas.key(asignaturas.split(curso)[0], asig, len(J.subjects_for(curso)) >= 2)
    act = que or f"Trabajo revisado {datetime.date.today():%d/%m}"

    def anota():
        for f in listos:
            seguimiento.add(key, f["quien"], act, f["res"]["nota"], origen="revision")
        J.reply(f"Anoté {len(listos)} nota{'s' if len(listos) > 1 else ''} en «{act}» ({key.replace(asignaturas.SEP, ', ')}).", "REVISION")
    J.request_approval("nota", f"Anotar {len(listos)} nota{'s' if len(listos) > 1 else ''} de {curso} en «{act}»", "\n".join(f"{f['quien']}: {CR.coma(f['res']['nota'])}" for f in listos), on_ok=anota,
                       on_no=lambda: J.reply("Vale, no las anoto. Quedan en la tabla.", "REVISION"), ttl=8 * 3600,
                       say=f"¿Anoto {'las ' + str(len(listos)) + ' notas' if len(listos) > 1 else 'la nota'} en {key.replace(asignaturas.SEP, ', ')}? Míralas antes en la tabla. Las dudosas no van. Di «sí» o «no».")


def _cr_lote_voz136(text, resto):
    fs, de = J.pr132_files(re.sub(r"(?i)\s+(?:de|del)(?: curso)?\s+\d{1,2}\s?-?\s?[a-z0-9]{1,2}\s*[.!]*$", "", text))
    fs = [x for x in fs if x[1].lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".bmp", ".pdf"))]
    if not fs:
        J.reply(f"No tengo trabajos para revisar en {de}. Sube las fotos o los PDF con el clip, uno por estudiante, o di «califica los trabajos de la carpeta …».", "REVISION")
        return
    cfg, err = J._vision_cfg()
    if not cfg:
        J.reply(err, "REVISION")
        return
    if len(fs) > MAX_LOTE136:
        J.reply(f"Son {len(fs)} y reviso hasta {MAX_LOTE136} de una vez. Hazlo por partes.", "REVISION")
        return
    m = re.search(r"\bde (\d{1,2} ?-? ?[a-z0-9]{1,2})\b", resto)
    curso = (J._resolve_course(m.group(1)) if m else "") or aula.data.get("activo") or ""
    asig = _cr_asig136("")

    def go():
        if not _cr_lock136.acquire(blocking=False):
            J.reply("Ya estoy revisando otros trabajos.", "REVISION")
            return
        cr136.update(lote={"tot": len(fs), "i": 0, "t": time.time()}, stop=False)

        def work():
            J._tl.in_job = True
            try:
                filas, path = cr136_lote(fs, curso, asig)
                if path:
                    _cr_lote_fin136(filas, path, curso, asig, "")
                else:
                    J.notify("Paré antes de revisar el primero.", "REVISION")
            except Exception as e:                      # noqa: BLE001
                J.note_error("REVISION", e)
                J.notify(f"No pude terminar la revisión: {str(e)[:120]}.", "REVISION")
            finally:
                cr136["lote"] = None
                _cr_lock136.release()
                J._emit_jobs()
        J.reply(f"Reviso {len(fs)} trabajo{'s' if len(fs) > 1 else ''}{' de ' + curso if curso else ''} en {asig}, uno por archivo. Te aviso al terminar.", "REVISION")
        threading.Thread(target=work, daemon=True, name="calificar").start()
        J._emit_jobs()
    if len(fs) <= 10:
        go()
    else:
        J.request_approval("nota", f"Revisar {len(fs)} trabajos de {de}", f"Curso: {curso or 'ninguno'} · {asig}\nCada uno gasta una o dos consultas de tu IA de visión.", on_ok=go, on_no=lambda: J.reply("Vale, no los reviso.", "REVISION"), ttl=900,
                           say=f"Son {len(fs)} trabajos y cada uno gasta una o dos consultas de tu IA. ¿Los reviso? Di «sí» o «no».")


# ============================================================================ LO QUE SE DICE
def criterio136_voice(text, t):
    if getattr(J._tl, "via", None) in ("enlace", "mcp", "tarea"):
        return False
    u = _cr_ultima136(900 if not cr136["on"] else 7200)
    if u and not u["usada"]:
        v = CR.nota_tuya(text, cr136["on"])
        if v:
            _cr_tuya136(*v)
            return True
    o = CR.orden(text)
    if not o:
        return False
    if o[0] == "aprende":
        a = _cr_asig136(o[1])
        cr136.update(on=True, asig=a, n=0)
        J.reply(f"Listo, en {a}. Muéstrame de tres a cinco trabajos que ya sepas cómo calificar, ojalá uno flojo, uno regular y uno bueno. Di «revisa este trabajo» con cada uno; después me dices tu nota y por qué.", "REVISION")
    elif o[0] == "fin":
        if not cr136["on"]:
            return False
        cr136["on"] = False
        n = len(CR.ejemplos(cr136["asig"]))
        J.reply(f"Listo. Tengo {n} ejemplo{'s' if n != 1 else ''} de {cr136['asig']}. {CR.cuenta(cr136['asig'])}" + ("" if n >= CR.MIN_EJ else " Con tres o más empiezo a parecerme a ti."), "REVISION")
    elif o[0] == "como":
        a = _cr_asig136(o[1])
        J.reply(f"{a}: {CR.cuenta(a)}" if CR.medida(a) else f"Todavía no tengo notas tuyas de {a}. Di «aprende a calificar como yo».", "REVISION")
    elif o[0] == "olvida":
        a = _cr_asig136(o[1]) if o[1] else ""
        J.reply((f"Olvidé cómo calificas{' en ' + a if a else ''}." if CR.olvida(a) else "No tenía nada aprendido de eso."), "REVISION")
    elif o[0] == "porque":
        if not u or cr136["on"] and not u["usada"]:
            return False
        r = u["res"]
        ev = [f"escribió «{e['dice']}»: {e['cuenta']}, {e['por_que']}" for e in r.get("evidencias") or []]
        J.reply((CR.frase_duda(r) + " " if r.get("duda") else "") + (r.get("justificacion_nota") or "") + (" Me basé en esto: " + "; ".join(ev[:3]) + "." if ev else ""), "REVISION")
    else:
        _cr_lote_voz136(text, o[1])
    return True


def criterio136_start():
    CR.configure(J.CONFIG_DIR)
    if _cr_oye136 not in seguimiento.listeners:
        seguimiento.listeners.append(_cr_oye136)


__all__ = ["cr136", "cr136_ctx", "cr136_segunda", "cr136_vista", "cr136_jobs", "handle_criterio_parar", "cr136_lote", "criterio136_voice", "criterio136_start"]
