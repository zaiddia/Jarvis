"""Pruebas de la 12.86: frases del día a día que antes iban al lugar equivocado (salieron de probar ~150 frases reales)."""
import datetime

import aula
import horario
import notas
import seguimiento

HOY = datetime.datetime.now()
WD = HOY.weekday()


def _ask_all(ask, pairs):
    for p, want in pairs:
        who, said = ask(p)
        assert who == want or (callable(want) and want(who, said)), (p, who, said)


def test_sinonimos_van_a_la_orden_de_siempre(jv, ask):
    _ask_all(ask, [("quita el sonido", "skill:volumen"), ("silencia el computador", "skill:volumen"), ("para la música", "skill:multimedia"),
                   ("detén la música", "skill:multimedia"), ("raíz cuadrada de 144", "MATE"), ("qué materias tengo mañana", "HORARIO"),
                   ("qué me toca el lunes", "HORARIO"), ("con qué curso tengo después", "HORARIO"), ("cuánto falta para mi próxima clase", "HORARIO"),
                   ("qué tengo que comprar", "LISTAS"), ("cuántos pendientes tengo", "NOTAS")])


def test_cosas_que_respondia_mal(jv, ask):
    _ask_all(ask, [("qué película me recomiendas", "IA"), ("qué serie me recomiendas", "IA"),
                   ("qué celular me recomiendas de 800 mil", "COMPRAS"),             # comprar sí sigue siendo comprar
                   ("lanza una moneda", "AZAR"), ("cara o sello", "AZAR"), ("qué hora es", "JARVIS"), ("qué hora es en Madrid", "HORA")])
    who, said = ask("a qué hora es la reunión")
    assert who == "AGENDA" and "Son las" not in said                                # antes: la hora actual
    assert ask("marca como hecho comprar marcadores")[0] != "PC"                     # antes: intentaba llamar por teléfono
    assert ask("llama a mi esposa")[0] == "PC"


def test_el_contenido_de_un_mensaje_no_es_una_pregunta(jv, ask):
    who, said = ask("anota que mañana no hay clase")
    assert who == "NOTAS" and "Anotado" in said
    assert ask("recuérdame decirle a Juan que mañana hay clase")[0] == "NOTAS"
    assert ask("envíale un correo a Juan diciendo que mañana no hay clase")[0] == "CORREO"
    assert ask("escríbele a Juan que mañana no hay clase")[0] != "CALENDARIO"
    for p in ["mañana hay clase", "dime si mañana hay clase", "¿el lunes hay clase?"]:   # las preguntas siguen igual
        assert ask(p)[0] == "CALENDARIO", p


def test_cuando_es_busca_en_tu_agenda(jv, ask, monkeypatch):
    monkeypatch.setattr(notas, "notes", [])
    monkeypatch.setattr(notas, "save", lambda: None)
    notas.add("reunión de padres el viernes a las 2 de la tarde")
    who, said = ask("¿a qué hora es la reunión de padres?")
    assert who == "AGENDA" and "Lo tienes anotado" in said and "2" in said
    assert ask("cuándo es la independencia de Colombia")[0] == "IA"                 # lo que no está en tu agenda lo responde la IA


def test_tus_cursos_con_tus_datos(jv, ask, monkeypatch):
    monkeypatch.setitem(aula.data, "cursos", {"7B": ["Ana Ruiz", "Luis Pérez", "Sara Gómez"], "8A": ["Juan Díaz"]})
    monkeypatch.setitem(aula.data, "asistencia", {"7B": {datetime.date.today().isoformat(): ["Luis Pérez"]}})
    monkeypatch.setattr(seguimiento, "data", {"7B": {"Ana Ruiz": [{"actividad": "a", "nota": 4.0, "fecha": "2026-11-01", "origen": "voz"}],
                                                     "Luis Pérez": [{"actividad": "a", "nota": 2.0, "fecha": "2026-11-01", "origen": "voz"}]}})
    who, said = ask("¿cuántos estudiantes tiene el 7B?")
    assert who == "AULA" and "3 estudiantes" in said
    who, said = ask("quién falta hoy en el 7B")
    assert "Luis Pérez" in said
    who, said = ask("¿cómo va el 7B?")
    assert "Promedio del curso: 3,0" in said and "En riesgo" in said and "Luis Pérez" in said
    who, said = ask("cuántos estudiantes tengo")
    assert "4 estudiantes en 2 cursos" in said
    who, said = ask("cómo va el 9C")
    assert who == "AULA" and "No encuentro el curso 9C" in said and "7B" in said     # no se lo inventa la IA


def test_horario_salida_y_duracion(jv, monkeypatch):
    monkeypatch.setattr(horario, "items", [{"dia": WD, "inicio": "07:00", "fin": "07:55", "curso": "7B", "materia": "Matemáticas"},
                                           {"dia": WD, "inicio": "11:00", "fin": "11:55", "curso": "8A", "materia": "Tecnología"}])
    monkeypatch.setattr(horario, "_off", lambda d: False)
    assert "sales a las 11:55" in jv.af86_leave_text(HOY)
    t = jv.af86_length_text(HOY.replace(hour=7, minute=20))
    assert "dura 55 minutos" in t and "Quedan 35 minutos" in t


def test_alarmas_se_pueden_cancelar(jv, ask):
    import threading                                   # (en las pruebas trigger_alarm está simulado: la alarma se registra a mano)
    tm = threading.Timer(3600, lambda: None)
    jv.alarms.append({"at": datetime.datetime.now() + datetime.timedelta(hours=1), "label": "Despertar", "timer": tm})
    try:
        at = jv.alarms[-1]["at"]
        who, said = ask("qué alarmas tengo")
        assert "Despertar" in said
        h12 = at.hour % 12 or 12
        who, said = ask(f"cancela la alarma de las {h12}:{at.minute:02d}")
        assert "Cancelé la alarma" in said and not jv.alarms
        who, said = ask("apaga la alarma")
        assert "No hay alarmas" in said
    finally:
        for a in list(jv.alarms):
            a["timer"].cancel()
            jv.alarms.remove(a)


def test_cronometro(jv, ask, monkeypatch):
    import nucleo.afina86 as A
    clock = [1000.0]
    monkeypatch.setattr(A.time, "time", lambda: clock[0])
    assert "Cronómetro en marcha" in ask("inicia el cronómetro")[1]
    clock[0] += 125
    assert ask("¿cuánto tiempo llevo?")[1] == "Llevas 2 minutos y 5 segundos."
    clock[0] += 60
    assert ask("para el cronómetro")[1] == "Cronómetro detenido: 3 minutos y 5 segundos."
    assert "no está en marcha" in ask("para el cronómetro")[1]
    assert ask("pon un cronómetro de 5 minutos")[0] == "temporizador"               # con minutos sigue siendo cuenta regresiva
