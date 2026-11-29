"""Pruebas de la 12.77: control de calidad del material, truco del día según el uso, choques de agenda, 👍/👎 y
accesibilidad."""
import datetime
import json
import os

import accesible as AC
import calidad as QC
import choques as CH
import guia


def _q(enun, opts, ans):
    return {"enunciado": enun, "opciones": opts, "respuesta": ans, "explicacion": ""}


# ============================================================================ CALIDAD
def test_cuentas_exactas():
    assert QC.exact_of("¿Cuánto es 3/4 + 1/2?") == QC.Fraction(5, 4)
    assert QC.exact_of("Resuelve: 2x + 3 = 11") == 4
    assert QC.exact_of("Halla el valor de x en 3x - 4 = 2x + 1") == 5
    assert QC.exact_of("Calcula (12 ÷ 4) × 3") == 9
    assert QC.exact_of("¿Cuál es mayor, 3/4 o 2/3?") is None                 # no es «el resultado de»
    assert QC.exact_of("¿Cuál expresión representa 3/4 + 1/2?") is None
    assert QC.exact_of("¿Qué es un número primo?") is None
    assert QC.value_of("1 1/4") == QC.Fraction(5, 4) and QC.value_of("x = 4") == 4 and QC.value_of("1,25") == QC.Fraction(5, 4)
    assert QC.check_exact(_q("¿Cuánto es 3/4 + 1/2?", ["5/4", "1", "4/6", "1/4"], "b"))[:2] == ("fix", "a")
    assert QC.check_exact(_q("¿Cuánto es 3/4 + 1/2?", ["5/4", "1", "4/6", "1/4"], "a"))[0] == "ok"
    assert QC.check_exact(_q("¿Cuánto es 3/4 + 1/2?", ["2", "1", "4/6", "1/4"], "a"))[0] == "none"
    assert QC.check_exact(_q("¿Cuál es la capital?", ["a", "b", "c", "d"], "a")) is None


def test_texto_y_letras():
    assert QC.tidy("¿Cuánto es el el doble  de 4") == "¿Cuánto es el doble de 4?"
    qs = [_q(f"Pregunta número {i} sobre temas distintos {i * 7}", ["w", "x", "y", "z"], "a") for i in range(8)]
    assert QC.balance(qs) > 0
    assert max(sum(1 for q in qs if q["respuesta"] == c) for c in "abcd") <= 4
    for q in qs:                                                  # la clave sigue apuntando a la opción correcta
        assert q["opciones"]["abcd".index(q["respuesta"])] == "w"
    dup = [_q("¿Qué es una fracción?", list("abcd"), "a"), _q("¿Qué es una fracción ?", list("abcd"), "a")]
    assert QC.duplicates(dup) == [1]


def test_calidad_del_quiz_con_juez(jv, monkeypatch):
    m = {"titulo": "Fracciones", "preguntas": [
        _q("¿Cuánto es 3/4 + 1/2?", ["5/4", "1", "4/6", "1/4"], "b"),            # la clave está mal: lo arregla el cálculo
        _q("¿Qué fracción es equivalente a 1/2?", ["2/3", "3/6", "1/3", "3/4"], "a"),   # mal: lo arregla la segunda IA + juez
        _q("¿Cuál es el numerador de 3/5?", ["3", "5", "8", "15"], "a")]}
    calls = []

    def chat(msgs, json_mode=False, max_tokens=None):
        p = msgs[0]["content"]
        calls.append(p[:40])
        if p.startswith("Resuelve con cuidado"):
            return json.dumps({"respuestas": [{"n": 1, "letra": "b"}, {"n": 2, "letra": "a"}]})
        return json.dumps({"letra": "b", "por_que": "3/6 = 1/2", "segura": True})
    monkeypatch.setattr(jv, "ai_chat", chat)
    out, notes = jv.qc_material("quiz", m)
    assert out["preguntas"][0]["respuesta"] == "a" and out["preguntas"][1]["respuesta"] == "b" and out["preguntas"][2]["respuesta"] == "a"
    assert any("pregunta 1" in n and "5/4" in n for n in notes) and any("pregunta 2" in n for n in notes)
    assert len(calls) == 2                                        # una segunda opinión y un juez (la 1 no necesitó IA)
    assert "Control de calidad" in jv.qc_text(notes) and "todo cuadra" in jv.qc_text([])


def test_taller_y_apagado(jv, monkeypatch):
    t = {"ejercicios": [{"enunciado": "Calcula 12 × 3", "respuesta": "34"}, {"enunciado": "Explica qué es un ángulo", "respuesta": "…"}]}
    out, notes = jv.qc_material("taller", t)
    assert out["ejercicios"][0]["respuesta"] == "36" and notes
    monkeypatch.setitem(jv.settings, "quality_check", False)
    assert jv.qc_material("taller", {"ejercicios": [{"enunciado": "Calcula 2 + 2", "respuesta": "5"}]})[1] == []


# ============================================================================ TRUCO DEL DÍA
def test_truco_segun_lo_que_usas():
    g = [{"id": "dinero", "nombre": "Dinero", "grupos": [{"nombre": "Gastos (12.0)", "ejemplos": [{"t": "anota un gasto de 20 mil en mercado", "probar": True}]},
                                                       {"nombre": "Presupuesto (12.1)", "ejemplos": [{"t": "cómo va mi presupuesto del mes", "probar": True}]}]},
         {"id": "casa", "nombre": "Casa", "grupos": [{"nombre": "Música (9.0)", "ejemplos": [{"t": "pon música relajante", "probar": True}]}]}]
    used = ["anota un gasto de 15 mil en transporte", "anota un gasto de 8 mil en almuerzo", "gasto en mercado"]
    name, ex = guia.smart_pick(g, used)
    assert name == "Presupuesto (12.1)"                          # del tema que más usas, y algo que aún no usas
    assert guia.smart_pick(g, used, seen=["Presupuesto (12.1)"])[0] == "Música (9.0)"


def test_truco_en_el_hud(jv, monkeypatch):
    cards = []
    monkeypatch.setattr(jv, "card", lambda kind, title, body="", icon="", secs=9, **k: cards.append(body))
    monkeypatch.setattr(jv, "tip_pick", lambda now=None: ("Presupuesto (12.1)", "cómo va mi presupuesto"))
    monkeypatch.setitem(jv.settings, "tip_day_last", "")
    monkeypatch.setitem(jv._ag, "last_user", jv.time.time() - 120)
    monkeypatch.setattr(jv.horario, "now_class", lambda at=None: None)
    now = datetime.datetime(2026, 11, 30, 10, 0)
    jv.tip_tick(now)
    assert cards and "Presupuesto" in cards[-1] and "(12.1)" not in cards[-1]
    jv.tip_tick(now)
    assert len(cards) == 1                                        # una vez al día
    monkeypatch.setitem(jv.settings, "tip_day_last", "")
    monkeypatch.setattr(jv.horario, "now_class", lambda at=None: {"curso": "9A"})
    jv.tip_tick(now)
    assert len(cards) == 1                                        # nunca en clase


# ============================================================================ CHOQUES DE AGENDA
CLASSES = [{"dia": 0, "inicio": "10:00", "fin": "10:55", "curso": "9A", "materia": "Matemáticas"},
           {"dia": 0, "inicio": "11:00", "fin": "11:55", "curso": "8B", "materia": ""}]


def test_choques_puros():
    mon = datetime.date(2026, 11, 30)
    w = CH.warning(mon, "10:30", 30, classes=CLASSES)
    assert "clase con 9A" in w and "11:55" in w                   # 10:00-10:55 y 11:00-11:55 ocupados: la primera libre, 11:55
    assert CH.warning(mon, "14:00", 60, classes=CLASSES) == ""
    ev = [{"titulo": "Consejo académico", "inicio": "2026-11-30T15:00", "fin": "2026-11-30T16:30", "todo_el_dia": False}]
    assert "Consejo académico" in CH.warning(mon, "16:00", 60, classes=CLASSES, events=ev)
    assert CH.warning(mon, "10:30", 30, classes=CLASSES, off=True) == ""             # vacaciones: no hay clases
    cit = [{"que": "Odontólogo", "fecha": "2026-11-30", "hora": "17:00"}]
    assert "Odontólogo" in CH.warning(mon, "17:30", 30, citas=cit)


def test_choque_al_agendar_cita(jv, ask, monkeypatch):
    monkeypatch.setattr(jv.horario, "items", CLASSES)
    monkeypatch.setattr(jv.hogar, "save", lambda: None)
    who, said = ask("tengo cita con el odontólogo el lunes 30 de noviembre a las 10:30")
    assert "Anotada" in said and "clase con 9A" in said


# ============================================================================ 👍 / 👎
def test_calificar(jv, monkeypatch, tmp_path):
    monkeypatch.setattr(jv, "CONFIG_DIR", str(tmp_path))
    notes = []
    monkeypatch.setattr(jv, "notify", lambda m, o="": notes.append(m))
    monkeypatch.setitem(jv.settings, "assistant_style", "normal")
    assert jv.handle_rate_answer({"kind": "up", "said": "¿qué es un primo?", "reply": "Un número…"})["ok"]
    assert jv.handle_rate_answer({"kind": "wrong", "said": "¿cuánto es 7 por 8?", "reply": "54"})["ok"]
    assert not jv.handle_rate_answer({"kind": "rm", "said": "x", "reply": "y"})["ok"]
    for _ in range(3):
        jv.rt_add("explícame la fotosíntesis", "…" * 50, "long")
    assert jv.settings["assistant_style"] == "breve" and notes        # tres «muy larga»: se vuelve breve
    txt = jv.rt_week_text()
    assert "1 buenas" in txt and "1 incorrecta" in txt and "7 por 8" in txt
    js = open(os.path.join(os.path.dirname(jv.__file__), "static", "js", "hud.js"), encoding="utf-8").read()
    assert 'socket.emit("rate_answer"' in js and "Muy larga" in js


# ============================================================================ ACCESIBILIDAD
def _docx(path, size=8, color="DDDDDD", text="Hola."):
    from docx import Document
    from docx.shared import Pt, RGBColor
    d = Document()
    r = d.add_paragraph().add_run(text)
    r.font.size = Pt(size)
    r.font.color.rgb = RGBColor.from_string(color)
    d.add_paragraph("Una frase normal y corta.")
    d.save(path)


def test_accesibilidad_pura(tmp_path):
    p = str(tmp_path / "g.docx")
    long = "Los estudiantes deben leer con mucha atención el texto completo de la guía y luego responder todas las preguntas de la parte de atrás sin ayuda."
    _docx(p, text=long)
    a = AC.analyze_docx(p, "3")
    notes = AC.report(a)
    assert a["pequenas"] == 1 and a["claros"] == 1 and a["largas"] and len(notes) == 3
    assert AC.fix_docx(p, p) == 2 and not AC.report(AC.analyze_docx(p, "11"))
    assert AC.max_words("3° (curso 3A)") == 12 and AC.max_words("10") == 28


def test_accesibilidad_y_lectura_facil(jv, ask, monkeypatch, tmp_path):
    monkeypatch.setitem(jv.settings, "output_dir", str(tmp_path))
    p = str(tmp_path / "Guía.docx")
    _docx(p)
    notes = []
    monkeypatch.setattr(jv, "notify", lambda m, o="": notes.append(m))
    jv.ac_attach({"nombre": "Guía.docx", "ruta": p, "tipo": "word"})
    fixed = os.path.join(str(tmp_path), "Material de clase", "Guía (accesible).docx")
    assert os.path.exists(fixed) and "arreglé" in notes[-1] and "no lo toqué" in notes[-1]
    assert AC.analyze_docx(p)["pequenas"] == 1                   # el original sigue igual
    monkeypatch.setattr(jv, "ai_chat", lambda *a, **k: json.dumps({"titulo": "Fracciones fácil", "bloques": [
        {"tipo": "paso", "texto": "Lee la pregunta."}, {"tipo": "pregunta", "texto": "¿Cuánto es 1/2 + 1/2?", "opciones": ["1", "2"]}]}))
    path = jv.ac_easy("Material largo…", "Fracciones")
    from docx import Document
    d = Document(path)
    assert "lectura fácil" in os.path.basename(path) and d.styles["Normal"].font.size.pt == 14 and "1. Lee la pregunta." in [x.text for x in d.paragraphs]
    import nucleo.adjuntar as AD
    assert AD.ACTIONS["accesible"] == "Revisar accesibilidad"
