"""12.77: excelencia. Calidad del material, el truco del día según lo que usas, choques de agenda, calificar respuestas y
accesibilidad.

  · Control de calidad (quiz, Saber, Forms y talleres): cada cálculo se resuelve otra vez con aritmética exacta y una
    segunda IA resuelve las demás sin ver la clave; si no coinciden, decide un juez. Además: repetidas, opciones
    repetidas, letras repartidas, espacios y signos. Ajustes: «quality_check».
  · El truco del día: una función que NO has usado, de los temas que más usas. En el resumen de la mañana o, si no lo
    ves, en el HUD en un momento tranquilo (nunca en clase).
  · Choques de agenda: al agendar un evento o una cita con hora, si se cruza con una clase u otro evento, te avisa y
    propone la primera hora libre.
  · 👍 / 👎 debajo de cada respuesta del HUD («incorrecta», «muy larga», «muy corta», «no entendió»). Va al
    autoexamen del domingo; si marcas varias como largas, Jarvis se vuelve breve.
  · Accesibilidad: al crear material y con «revisa la accesibilidad de este documento»: letra pequeña, colores
    claros, frases largas para el grado, imágenes sin descripción (arregla lo que puede). «Hazme la versión de lectura
    fácil» para estudiantes con PIAR.
"""
import datetime
import json
import os
import re
import threading
import time

import accesible as AC
import adjuntos
import calidad as QC
import choques as CH
import guia
import horario
from nucleo import J

ex77 = {"uso": None, "lock": threading.Lock()}


# ============================================================================ 1. CONTROL DE CALIDAD
def qc_material(kind, m):
    """Revisa el material (quiz, saber o taller) y corrige lo que puede. → (material, [notas para el profesor])."""
    if not J.settings.get("quality_check", True) or not isinstance(m, dict):
        return m, []
    notes = []
    if kind in ("quiz", "saber") and m.get("preguntas"):
        qs = m["preguntas"]
        for q in qs:
            q["enunciado"] = QC.tidy(q["enunciado"])
            q["opciones"] = [re.sub(r"[ \t]{2,}", " ", o).strip() for o in q["opciones"]]
        for i, q in enumerate(qs, 1):
            if len({QC.norm(o) for o in q["opciones"]}) < len(q["opciones"]):
                notes.append(f"la pregunta {i} tiene dos opciones iguales (revísala)")
        exact_done = set()
        for i, q in enumerate(qs):
            r = QC.check_exact(q)
            if not r:
                continue
            exact_done.add(i)
            if r[0] == "fix":
                notes.append(f"corregí la clave de la pregunta {i + 1}: decía {q['respuesta'].upper()} y el cálculo exacto da "
                             f"{QC.fmt(r[2])}, que es la {r[1].upper()}")
                q["respuesta"] = r[1]
            elif r[0] == "none":
                notes.append(f"en la pregunta {i + 1} ninguna opción da {QC.fmt(r[2])}, que es el resultado exacto (revísala)")
        rest = [i for i in range(len(qs)) if i not in exact_done]
        if rest and J.settings.get("quality_second", True):
            notes += _qc_second_opinion(qs, rest)
        dup = QC.duplicates(qs)
        if dup:
            notes.append("preguntas casi repetidas: " + ", ".join(str(i + 1) for i in dup))
        moved = QC.balance(qs)
        if moved:
            notes.append(f"casi todas las respuestas eran la misma letra: reordené las opciones de {moved} preguntas")
    elif kind == "taller" and m.get("ejercicios"):
        for i, e in enumerate(m["ejercicios"], 1):
            e["enunciado"] = QC.tidy(e["enunciado"])
            v = QC.exact_of(e["enunciado"])
            got = QC.value_of(e.get("respuesta", ""))
            if v is not None and got is not None and got != v:
                notes.append(f"corregí la respuesta del ejercicio {i}: decía {e['respuesta']} y el cálculo exacto da {QC.fmt(v)}")
                e["respuesta"] = QC.fmt(v)
    if notes:
        J.log_terminal("Control de calidad: " + "; ".join(notes), "CALIDAD")
    return m, notes


def _qc_second_opinion(qs, idx):
    """Una segunda IA resuelve las preguntas sin ver la clave; si no coinciden, decide un juez (hasta 6)."""
    notes = []
    sub = [qs[i] for i in idx]
    prev = getattr(J._tl, "think", "")
    J._tl.think = "high"
    try:
        sol = QC.parse_solver(J._extract_json(J.ai_chat([{"role": "user", "content": QC.solver_prompt(sub)}], json_mode=True,
                                                        max_tokens=3000)), len(sub))
    except Exception as e:
        J.log_terminal(f"Control de calidad: la segunda revisión no respondió ({str(e)[:80]})", "CALIDAD")
        J._tl.think = prev
        return []
    judged = 0
    try:
        for k, i in enumerate(idx):
            q = qs[i]
            if k not in sol or sol[k][0] == q["respuesta"]:
                continue
            if judged >= 6:
                notes.append(f"la pregunta {i + 1} tiene dudas en la clave (revísala)")
                continue
            judged += 1
            try:
                v = J._extract_json(J.ai_chat([{"role": "user", "content": QC.judge_prompt(q, q["respuesta"], sol[k][0])}],
                                              json_mode=True, max_tokens=600))
            except Exception:
                notes.append(f"la pregunta {i + 1} tiene dudas en la clave (revísala)")
                continue
            letter = QC.norm((v or {}).get("letra"))[:1]
            if letter == sol[k][0] and letter != q["respuesta"] and (v or {}).get("segura", True):
                notes.append(f"corregí la clave de la pregunta {i + 1}: de {q['respuesta'].upper()} a {letter.upper()} "
                             f"({str(v.get('por_que') or '').strip()[:120]})")
                q["respuesta"] = letter
            elif letter != q["respuesta"]:
                notes.append(f"la pregunta {i + 1} tiene dudas en la clave (revísala)")
    finally:
        J._tl.think = prev
    return notes


def qc_text(notes):
    if not notes:
        return " Revisé la clave y el texto: todo cuadra."
    return " Control de calidad: " + "; ".join(notes[:5]) + ("…" if len(notes) > 5 else "") + "."


# ============================================================================ 2. EL TRUCO DEL DÍA
def _uso_path():
    return os.path.join(J.CONFIG_DIR, "uso_frases.json")


def tip_note(t):
    """Anota (solo en tu equipo) las órdenes que das, para saber qué funciones ya usas."""
    if not t or len(t) < 4:
        return
    with ex77["lock"]:
        if ex77["uso"] is None:
            try:
                with open(_uso_path(), encoding="utf-8") as f:
                    ex77["uso"] = json.load(f)
            except (OSError, ValueError):
                ex77["uso"] = []
        ex77["uso"] = (ex77["uso"] + [t[:160]])[-800:]
        if len(ex77["uso"]) % 10 == 0:
            try:
                with open(_uso_path(), "w", encoding="utf-8") as f:
                    json.dump(ex77["uso"], f, ensure_ascii=False)
            except OSError:
                pass


def tip_pick(now=None):
    """(grupo, ejemplo) de una función que no usas, de los temas que más usas; None si no hay."""
    now = now or datetime.datetime.now()
    with ex77["lock"]:
        used = list(ex77["uso"] or [])
    return guia.smart_pick(J.guide(), used, list(J.settings.get("skill_day_seen") or []),
                           J.current_mode() == "general", now.timetuple().tm_yday)


def tip_tick(now=None):
    """Una vez al día, en un momento tranquilo: si estás en el PC, sin hablar con Jarvis hace un minuto y sin clase."""
    now = now or datetime.datetime.now()
    s = J.settings
    if not s.get("skill_of_day", True) or not (9 <= now.hour < 19) or s.get("tip_day_last") == now.date().isoformat():
        return
    last = J._ag.get("last_user", 0)
    if not (60 < time.time() - last < 900) or horario.now_class(now) or J.in_quiet_hours(now):
        return
    pick = J.tip_pick(now)
    s["tip_day_last"] = now.date().isoformat()
    if not pick:
        return
    name, ex = pick
    s["skill_day_seen"] = (list(s.get("skill_day_seen") or []) + [name])[-300:]
    try:
        J.save_settings_file()
    except OSError:
        pass
    clean = re.sub(r"\s*\(\d+\.\d+(?:\.\d+)?\)", "", name)
    J.card("tip", "Truco del día", f"{clean}: prueba a decir «{ex}».", "💡", secs=25)
    J.log_terminal(f"Truco del día — {clean}: «{ex}»", "TIP")


# ============================================================================ 3. CHOQUES DE AGENDA
def clash_warning(day, hhmm, minutes=60, ignore_title=""):
    """« Ojo: a esa hora ya tienes clase con 9A… La primera hora libre…» o ""."""
    if not day or not hhmm:
        return ""
    try:
        events = [e for e in (J.calendario.cache.get("events") or []) if str(e.get("titulo", "")) != ignore_title]
    except Exception:
        events = []
    try:
        citas = [c for c in J.hogar.data.get("citas", []) if str(c.get("que", "")) != ignore_title]
    except Exception:
        citas = []
    return CH.warning(day, hhmm, minutes, classes=horario.items, events=events, citas=citas, off=horario._off(day))


# ============================================================================ 4. CALIFICAR RESPUESTAS
RT_KINDS = {"up": "buena", "wrong": "incorrecta", "long": "muy larga", "short": "muy corta", "misheard": "no entendió"}


def _rt_path():
    return os.path.join(J.CONFIG_DIR, "calificaciones.jsonl")


def rt_add(said, reply, kind):
    if kind not in RT_KINDS:
        return False
    rec = {"t": datetime.datetime.now().isoformat(timespec="seconds"), "k": kind, "orden": str(said or "")[:300],
           "respuesta": str(reply or "")[:600]}
    try:
        with open(_rt_path(), "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except OSError:
        return False
    if kind == "long":
        recent = [r for r in rt_recent(7) if r["k"] == "long"]
        if len(recent) >= 3 and J.settings.get("assistant_style", "normal") not in ("breve", "corto"):
            J.settings["assistant_style"] = "breve"
            try:
                J.save_settings_file()
            except OSError:
                pass
            J.notify("Marcaste varias respuestas como muy largas: desde ahora respondo más breve. Si quieres volver, di "
                     "«modo normal».", "CALIFICAR")
    return True


def rt_recent(days=7):
    since = (datetime.datetime.now() - datetime.timedelta(days=days)).isoformat()
    out = []
    try:
        with open(_rt_path(), encoding="utf-8") as f:
            for ln in f:
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if r.get("t", "") >= since:
                    out.append(r)
    except OSError:
        pass
    return out


def rt_week_text():
    rs = rt_recent(7)
    if not rs:
        return ""
    up = sum(1 for r in rs if r["k"] == "up")
    bad = [r for r in rs if r["k"] != "up"]
    txt = f" Calificaste {len(rs)} respuestas: {up} buenas"
    if bad:
        by = {}
        for r in bad:
            by[RT_KINDS[r["k"]]] = by.get(RT_KINDS[r["k"]], 0) + 1
        txt += " y " + ", ".join(f"{n} {k}" for k, n in by.items())
        wrong = [r for r in bad if r["k"] == "wrong"][-2:]
        if wrong:
            txt += ". Las incorrectas fueron sobre: " + "; ".join(f"«{r['orden'][:60]}»" for r in wrong)
    return txt + "."


@J.socketio.on("rate_answer")
def handle_rate_answer(data=None):
    d = data or {}
    kind = str(d.get("kind") or "")
    if kind == "misheard":
        return J.handle_misheard({"said": d.get("said"), "reply": d.get("reply"), "origin": d.get("origin", "")})
    return {"ok": J.rt_add(d.get("said"), d.get("reply"), kind)}


# ============================================================================ 6. ACCESIBILIDAD
def ac_check_docx(path, grade="", fix=True):
    """Revisa el Word. Si fix, arregla en el mismo archivo la letra pequeña y los colores claros. → [notas]."""
    gm = re.search(r"\d+", str(grade or ""))
    grade = gm.group(0) if gm else ""
    try:
        a = AC.analyze_docx(path, grade)
    except Exception as e:
        J.log_terminal(f"Accesibilidad: {e}", "AVISO")
        return []
    notes = AC.report(a)
    if fix and (a["pequenas"] or a["claros"]):
        try:
            n = AC.fix_docx(path, path)
            notes.append(f"arreglé {n} partes (letra a 11 puntos y colores oscuros)")
        except Exception as e:
            J.log_terminal(f"Accesibilidad (arreglar): {e}", "AVISO")
    return notes


def ac_grade():
    try:
        return J.aula.grade_of(J.aula.data.get("activo") or "") or ""
    except Exception:
        return ""


def ac_easy(text, name="material"):
    """La versión de lectura fácil (docx). → ruta."""
    grade = J.ac_grade()
    m = AC.easy_validate(J._extract_json(J.ai_chat([{"role": "user", "content": AC.easy_prompt(text, grade)}], json_mode=True,
                                                   max_tokens=8000)))
    folder = os.path.join(J.settings["output_dir"], "Material de clase")
    os.makedirs(folder, exist_ok=True)
    base = re.sub(r"[^\w\- ]+", "", os.path.splitext(name)[0])[:50].strip() or "material"
    path = AC.easy_docx(m, os.path.join(folder, f"{base} - lectura fácil {datetime.datetime.now():%Y-%m-%d %H%M}.docx"))
    J.generated_files.add(path)
    return path


def _ac_last_text():
    lm = getattr(J, "last_material", {}) or {}
    if lm.get("m"):
        return json.dumps(lm["m"], ensure_ascii=False)[:20000], lm["m"].get("titulo", "material")
    return "", ""


_AC_CHECK = re.compile(r"\b(?:revisa|chequea|mira)\s+(?:la\s+)?accesibilidad\s+(?:de|del|a)\s+(?:este|ese|el|mi|la)?\s*(?:documento|archivo|guia|taller|material|word)\b")
_AC_EASY = re.compile(r"\b(?:hazme|haz|crea|creame|prepara|preparame|genera|dame)\s+(?:la|una)\s+version\s+(?:de|en)\s+lectura\s+facil"
                      r"(?:\s+(?:de|del|para)\s+(?:este|ese|el|la|mi)?\s*(documento|archivo|material|quiz|taller|guia|evaluacion|piar))?\b")


def excelencia77_voice(text, t):
    if J.current_mode() == "general" and J._CAL_NEXT.search(t):       # 12.78: los festivos no son solo del colegio
        import festivos
        today = datetime.date.today()
        nxt = festivos.next_holidays(today, 3)
        J.reply("Próximos festivos: " + "; ".join(f"{name}, {festivos.spoken(d, today)}" for d, name in nxt) + ".", "CALENDARIO")
        return True
    if _AC_CHECK.search(t):
        its = [x for x in adjuntos.recent(3600) if x["nombre"].lower().endswith(".docx")]
        if not its:
            J.reply("Sube el documento en Word (.docx) y dime «revisa la accesibilidad de este documento».", "ACCESIBILIDAD")
            return True
        J.ac_attach(its[-1])
        return True
    m = _AC_EASY.search(t)
    if m:
        its = adjuntos.recent(3600)
        src_text, name = "", ""
        if its and its[-1]["tipo"] in ("pdf", "word", "texto"):
            src_text, name = adjuntos.text_of(its[-1], 20000), its[-1]["nombre"]
        if not src_text:
            src_text, name = _ac_last_text()
        if not src_text:
            J.reply("Sube el documento (o crea primero el material) y dime «hazme la versión de lectura fácil».", "ACCESIBILIDAD")
            return True
        J.reply(f"Preparo la versión de lectura fácil de «{name}»: frases cortas, letra grande y una idea por línea…", "ACCESIBILIDAD")

        def work():
            try:
                p = J.ac_easy(src_text, name)
                msg = f"Lista la versión de lectura fácil: «{os.path.basename(p)}», en la carpeta Material de clase."
                if J.IS_WIN and J.settings.get("aula_open_docs", True) and not os.environ.get("JARVIS_PRUEBAS"):
                    try:
                        os.startfile(p)
                    except OSError:
                        pass
            except J.AIError as e:
                msg = J.ai_error_reply(e)
            except Exception as e:
                msg = f"No pude hacer la versión de lectura fácil: {str(e)[:150]}"
            J.notify(msg, "ACCESIBILIDAD")
        J.start_job("Versión de lectura fácil", work, "lectura-facil")
        return True
    return False


def ac_attach(it):
    if not it["nombre"].lower().endswith(".docx"):
        J.notify("La revisión de accesibilidad funciona con documentos de Word (.docx).", "ACCESIBILIDAD")
        return
    out = os.path.join(J.settings["output_dir"], "Material de clase")
    os.makedirs(out, exist_ok=True)
    dst = os.path.join(out, os.path.splitext(it["nombre"])[0] + " (accesible).docx")
    import shutil
    shutil.copyfile(it["ruta"], dst)                  # el original no se toca
    notes = J.ac_check_docx(dst, J.ac_grade(), fix=True)
    if not notes:
        os.remove(dst)
        J.notify(f"«{it['nombre']}» está bien: letra legible, colores que salen en fotocopia y frases de buen tamaño.", "ACCESIBILIDAD")
        return
    J.generated_files.add(dst)
    J.notify(f"Revisé «{it['nombre']}»: " + "; ".join(notes) + f". La copia arreglada es «{os.path.basename(dst)}» (el original "
             "no lo toqué). Si es para un estudiante con PIAR, di «hazme la versión de lectura fácil».", "ACCESIBILIDAD")


__all__ = ["RT_KINDS", "ex77", "ac_attach", "ac_check_docx", "ac_easy", "ac_grade", "clash_warning", "excelencia77_voice",
           "handle_rate_answer", "qc_material", "qc_text", "rt_add", "rt_recent", "rt_week_text", "tip_note", "tip_pick", "tip_tick",
           "_AC_CHECK", "_AC_EASY"]
