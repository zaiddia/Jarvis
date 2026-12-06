"""Pruebas de la 12.83: Jarvis entiende mejor (preguntas de concepto, activaciones por error, vacaciones, pantalla)."""
import datetime

import afinar as AF
import calendario_cali as CC

D = datetime.date


# ============================================================================ 1. PREGUNTAS DE CONCEPTO
CONCEPTOS = ["qué es el clima organizacional", "¿cómo afecta el clima a los cultivos?", "diferencia entre clima y tiempo atmosférico",
             "qué es el correo electrónico y para qué sirve", "qué significa la palabra alarma", "qué es un recordatorio de pago",
             "qué es la agenda 2030", "para qué sirve el temporizador", "historia del calendario gregoriano", "qué es el clima",
             "para qué sirve la agenda", "historia del recordatorio"]
ORDENES = {"¿cómo está el clima hoy en Cali?": "CLIMA", "qué tengo mañana": "AGENDA", "recuérdame mañana a las 7 llamar al rector": "NOTAS",
           "qué es el modo ligero": None, "qué es lo urgente": None, "qué significa hello en español": None}


def test_concepto_puro():
    for p in ["que es el clima organizacional", "para que sirve el correo electronico", "historia del calendario gregoriano",
              "explicame que es la agenda 2030", "como funciona el volumen de un cilindro"]:
        assert AF.is_concept(p), p
    for p in ["que es el clima hoy en cali", "que es lo urgente", "que significa hello en espanol", "que es el modo ligero",
              "que tengo manana", "que es mejor un pc o un portatil", "para que sirves", "que es lo que tengo pendiente"]:
        assert not AF.is_concept(p), p


def test_las_preguntas_se_responden(jv, ask):
    for p in CONCEPTOS:
        who, _said = ask(p)
        assert who == "IA", (p, who)


def test_las_ordenes_siguen_igual(jv, ask):
    for p, want in ORDENES.items():
        who, _said = ask(p)
        assert who != "IA" or want is None, (p, who)
        if want:
            assert who == want, (p, who)


# ============================================================================ 2. ACTIVACIONES POR ERROR
def test_hablar_de_jarvis_no_lo_despierta(jv):
    no = ["el asistente de coordinación vino", "la asistente social llega mañana", "los estudiantes le preguntaron a jarvis por la tarea",
          "a jarvis no le gusta eso", "estaba hablando con jarvis", "la voz de jarvis es rara", "y entonces jarvis se quedó callado"]
    si = {"jarvis abre word": "abre word", "abre word jarvis": "abre word", "hola jarvis qué hora es": "qué hora es",
          "yarvis qué hora es": "qué hora es", "asistente qué hora es": "qué hora es", "oye jarvis": "", "jarvis": "",
          "chicos jarvis abre el tablero": "chicos abre el tablero"}
    for s in no:
        assert jv._match_wake(s) is None, s
    for s, rest in si.items():
        assert jv._match_wake(s) == rest, s


def test_no_te_hablaba_a_ti(jv, ask, monkeypatch):
    stopped = []
    monkeypatch.setattr(jv, "stop_speech", lambda **k: stopped.append(1))
    monkeypatch.setitem(jv.settings, "wake_words", "jarvis, yarvis, asistente")
    monkeypatch.setattr(jv, "save_settings_file", lambda: None)
    for _ in range(3):
        jv._match_wake("asistente qué hora es")            # se despertó con «asistente»…
        who, said = ask("no te hablaba a ti")              # …y no era para él
        assert stopped and who == "VOZ"
    assert "«asistente»" in said and "quita la palabra" in said
    who, said = ask("quita la palabra asistente")
    assert jv.settings["wake_words"] == "jarvis, yarvis" and "ya no me despierto con «asistente»" in said
    assert AF.is_false_alarm("no era contigo") and AF.is_false_alarm("no te estaba hablando")
    assert not AF.is_false_alarm("no te olvides de la reunión")
    assert AF.suggest_remove([("jarvis", 100.0)] * 5, 200.0) == ""      # «jarvis» nunca se propone quitar


# ============================================================================ 3. VACACIONES
def test_vacaciones_puro():
    items = AF.breaks([], CC.student_breaks(2026) + CC.student_breaks(2027))
    assert AF.vacation_state(D(2026, 12, 5), items)[:3] == ("en", D(2026, 11, 30), D(2027, 1, 24))
    assert AF.vacation_state(D(2026, 9, 1), items)[:2] == ("falta", D(2026, 10, 5))
    assert AF.vacation_state(D(2027, 1, 25), items)[:2] == ("falta", D(2027, 3, 22))
    mine = AF.breaks([{"titulo": "Vacaciones colegio", "desde": "2026-12-10", "hasta": "2027-01-15"}], CC.student_breaks(2026))
    st = AF.vacation_state(D(2026, 12, 1), mine)
    assert st[0] == "falta" and st[1] == D(2026, 12, 10) and st[4] == "tuyo"   # tu calendario manda


def test_vacaciones_por_voz(jv, ask, monkeypatch):
    for p in ["¿cuántos días faltan para vacaciones?", "cuándo salimos a vacaciones", "¿cuándo volvemos a clases?",
              "cuándo es el próximo receso"]:
        who, said = ask(p)
        assert who == "CALENDARIO" and any(w in said for w in ("Faltan", "faltan", "empieza", "No tengo la fecha")), (p, said)
    t = jv.af_vacation_text(D(2026, 12, 5))
    assert "vuelven el lunes 25 de enero de 2027" in t and "faltan 51 días" in t and "lunes 11 de enero" in t


# ============================================================================ 4. PANTALLA
def test_que_hay_en_mi_pantalla(jv, ask, monkeypatch):
    seen = []
    monkeypatch.setattr(jv, "describe_screen", lambda q="": seen.append(q))
    for p in ["¿qué hay en mi pantalla?", "lee lo que está en la pantalla", "qué tengo en la pantalla", "qué hay en la pantalla"]:
        ask(p)
    assert len(seen) == 4
