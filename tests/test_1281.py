"""Pruebas de la 12.81: respuestas con dibujo y dictado limpio."""
import json

import dictadolimpio as DL
import visual as VIS

BARS = {"tipo": "barras", "titulo": "Ríos más largos de Colombia", "unidad": "km",
        "datos": [["Magdalena", 1528], ["Cauca", 965], ["Atrato", "750,5"]]}


def _ans(d, before="Los ríos más largos son el Magdalena y el Cauca."):
    return before + "\n```visual\n" + json.dumps(d, ensure_ascii=False) + "\n```"


# ============================================================================ RESPUESTAS CON DIBUJO
def test_visual_puro():
    v = VIS.validate(BARS)
    assert v["datos"][2] == ["Atrato", 750.5] and v["unidad"] == "km"
    assert VIS.validate({"tipo": "barras", "datos": [["a", 1]]}) is None                  # un solo dato: no vale la pena
    assert VIS.validate({"tipo": "barras", "datos": [["a", "x"], ["b", float("inf")]]}) is None
    assert VIS.validate({"tipo": "pastel", "datos": [["a", 1], ["b", 2]]}) is None
    t = VIS.validate({"tipo": "línea tiempo", "eventos": [{"fecha": "1810", "texto": "Grito"}, ["1819", "Boyacá"]]})
    assert t["tipo"] == "linea_tiempo" and t["eventos"][0] == ["1810", "Grito"]
    assert VIS.validate({"tipo": "pasos", "pasos": ["Lee", "Resuelve", {"x": 1}]})["pasos"] == ["Lee", "Resuelve"]
    a = _ans(BARS)
    assert VIS.specs(a)[0]["titulo"] == "Ríos más largos de Colombia"
    assert VIS.strip(a) == "Los ríos más largos son el Magdalena y el Cauca."
    r = VIS.strip(a, readable=True)
    assert "• Magdalena: 1528 km" in r and "```" not in r
    assert VIS.strip("Hola\n```visual\n{\"tipo\": \"barr") == "Hola"                         # sin cerrar: no se ve
    assert VIS.strip("x ```visual nada``` y", readable=True) == "x  y"                      # inválido: se quita
    st = {}
    assert VIS.speakable("Son tres ríos. ```visual {", st) == "Son tres ríos. " and st["mute"]
    assert VIS.speakable('"Cauca", 965]]}', st) == ""


def test_la_regla_va_a_la_ia_y_se_puede_apagar(jv, ask, monkeypatch):
    assert "```visual" in jv.system_static()
    who, said = ask("respuestas sin dibujos")
    assert "solo con texto" in said and jv.settings["visual_answers"] is False
    assert "```visual" not in jv.system_static()
    who, said = ask("respuestas con dibujos")
    assert jv.settings["visual_answers"] is True and "```visual" in jv.system_static()


def test_la_voz_no_lee_el_dibujo(jv, monkeypatch):
    import nucleo.ia as IA
    monkeypatch.setattr(jv, "answer_question_streaming", IA.answer_question_streaming)
    answer = _ans(BARS)
    monkeypatch.setattr(jv, "_stream_chunks", lambda cfg, msgs: iter([answer[i:i + 7] for i in range(0, len(answer), 7)]))
    spoken, pushed = [], []
    monkeypatch.setattr(jv, "speak", lambda text, **k: spoken.append(text))
    monkeypatch.setattr(jv, "push_chat", lambda role, text, src="": pushed.append(text))
    monkeypatch.setattr(jv, "rc_put", lambda *a, **k: None)
    jv.answer_question_streaming("¿cuáles son los ríos más largos de Colombia?")
    said = " ".join(spoken)
    assert "Magdalena y el Cauca" in said and "1528" not in said and "tipo" not in said and "visual" not in said
    assert pushed and "```visual" in pushed[-1]                       # el HUD sí recibe el dibujo


def test_al_celular_va_como_texto(jv, monkeypatch):
    import nucleo.voz as VZ
    monkeypatch.setattr(jv, "reply", VZ.reply)
    jv._tl.capture = []
    try:
        jv.reply(_ans(BARS))
        out = list(jv._tl.capture)
    finally:
        jv._tl.capture = None
    assert "```" not in out[0] and "• Cauca: 965 km" in out[0]


def test_el_hud_y_el_proyector_dibujan():
    import os
    js = open(os.path.join(os.path.dirname(__file__), "..", "static", "js", "mdmath.js"), encoding="utf-8").read()
    assert "function visual(body)" in js and "linea_tiempo" in js and "esc(" in js
    hud = open(os.path.join(os.path.dirname(__file__), "..", "static", "js", "hud.js"), encoding="utf-8").read()
    assert "```visual" in hud                                          # «Copiar» no copia el JSON


# ============================================================================ DICTADO LIMPIO
def test_dictado_puro():
    assert DL.clean("eh este eh los estudiantes que que llegaron tarde coma deben traer la excusa punto") == \
        ("Los estudiantes que llegaron tarde, deben traer la excusa.", True)
    assert DL.clean("este libro es bueno")[0] == "Este libro es bueno"                    # «este» de verdad se queda
    assert DL.clean("el punto de encuentro es la cancha")[0] == "El punto de encuentro es la cancha"
    assert DL.clean("y luego vamos", sentence_start=False) == ("y luego vamos", False)
    assert DL.clean("la tarea es para el lunes punto y seguido traigan el cuaderno")[0] == \
        "La tarea es para el lunes. Traigan el cuaderno"
    assert DL.clean("cuándo es la reunión signo de pregunta")[0] == "¿Cuándo es la reunión?"
    assert DL.clean("o sea que no hay clase punto y aparte")[0] == "Que no hay clase.\n"
    assert DL.clean("em mmm") == ("", True)
    assert DL.clean("Hola, ¿cómo están?")[0] == "Hola, ¿cómo están?"                     # Whisper ya lo trae bien


def test_dictado_en_vivo(jv, monkeypatch):
    import skills
    typed = []
    monkeypatch.setattr(skills, "dictation_type", lambda s: typed.append(s))
    monkeypatch.setitem(jv.settings, "dictation_clean", True)
    jv._set_dictation(True)
    try:
        jv.handle_dictation("eh los niños salen a las doce punto")
        jv.handle_dictation("mañana hay reunión")
        jv.handle_dictation("em")                                      # solo muletilla: nada
        assert typed == ["Los niños salen a las doce.", "Mañana hay reunión"]
        jv.handle_dictation("dictado tal cual")
        assert jv.settings["dictation_clean"] is False
        jv.handle_dictation("eh hola")
        assert typed[-1] == "eh hola"
        jv.handle_dictation("dictado limpio")
        assert jv.settings["dictation_clean"] is True
    finally:
        jv._set_dictation(False)


def test_el_enrutador_no_confunde_el_dibujo_con_una_accion(jv, monkeypatch):
    import nucleo.ia as IA
    monkeypatch.setattr(jv, "ask_ai", IA.ask_ai)
    monkeypatch.setattr(jv, "ai_chat", lambda msgs, **k: _ans(BARS))
    kind, answer = jv.ask_ai("compara los ríos de Colombia", route=True)
    assert kind == "chat" and "Magdalena y el Cauca" in answer and "```visual" in answer
