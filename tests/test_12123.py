"""Pruebas de la 12.123: memoria conectada, misiones y autocorrección."""
import datetime

import pytest

import aula
import compromisos
import errores
import informes
import mejora as MJ
import misiones as MI
import personas as PE
import seguimiento

HOY = datetime.date.today()


@pytest.fixture
def cole(jv, monkeypatch, tmp_path):
    n = lambda a, v, d=3: {"actividad": a, "nota": v, "fecha": (HOY - datetime.timedelta(days=d)).isoformat(), "origen": "voz"}      # noqa: E731
    monkeypatch.setattr(aula, "data", {"cursos": {"7A": ["Juan Pérez", "Ana Ruiz", "Luna Díaz"], "8B": ["Juan Mora"]}, "activo": "7A", "pendientes": {}, "asistencia":
                                       {"7A": {(HOY - datetime.timedelta(days=2)).isoformat(): ["Juan Pérez"]}}})
    monkeypatch.setattr(seguimiento, "data", {"7A": {"Juan Pérez": [n("quiz de fracciones", 2.0)], "Ana Ruiz": [n("quiz de fracciones", 4.5)], "Luna Díaz": [n("taller", 2.5)]}})
    monkeypatch.setattr(informes, "data", {"7A": {"Juan Pérez": [{"fecha": "2026-11-03", "tipo": "positiva", "texto": "Ayudó a un compañero"}]}})
    monkeypatch.setattr(compromisos, "data", {"items": [], "respondidos": [], "descartados": []})
    monkeypatch.setattr(seguimiento, "save", lambda: None)
    PE.configure(str(tmp_path / "personas.json"))
    MI.configure(str(tmp_path / "misiones.json"))
    MJ.configure(str(tmp_path / "mejoras.json"))
    monkeypatch.setitem(jv.settings, "risk_grade", 3.0)
    monkeypatch.setitem(jv.state, "ai", "off")
    jv.mem123.update(items=[], titulo="", pid="")
    monkeypatch.setattr(jv, "gmail_ready", lambda: False)
    jobs = []
    monkeypatch.setattr(jv, "start_job", lambda n, fn, k="": (jobs.append(n), fn())[0])
    pend = []
    monkeypatch.setattr(jv, "request_approval", lambda tipo, titulo, detalle="", on_ok=None, on_no=None, **k: pend.append((titulo, detalle, on_ok, on_no)))
    avisos = []
    monkeypatch.setattr(jv, "notify", lambda t, o="": avisos.append(t))
    yield type("C", (), {"pend": pend, "avisos": avisos})
    for x in (PE, MI, MJ):
        x._path = None
    PE.data, MI.data, MJ.data = {"personas": []}, {"misiones": []}, {"mejoras": [], "vistos": {}}


# ============================================================================ MEMORIA CONECTADA
def test_ficha_junta_todo_con_fuente_y_fecha(jv, cole, ask):
    _w, said = ask("anota sobre la mamá de Juan de 7A que trabaja de noche y se llama Rosa Gil")
    assert "mamá de Juan Pérez" in said
    ask("hablé con la mamá de Juan de 7A: está preocupada por fracciones, quedamos en que hará el refuerzo cada lunes")
    compromisos.add("Enviarle el taller a la mamá de Juan")
    _w, said = ask("¿qué sabes de la mamá de Juan de 7A?")
    for x in ("trabaja de noche", "refuerzo cada lunes", "me lo dijiste", "Enviarle el taller"):
        assert x.lower() in said.lower(), said
    items = jv.mem123["items"]
    assert items[0]["clase"] in ("acuerdo", "alerta", "pendiente") and all(x["fuente"] for x in items)
    assert any("Promedio 2" in x["texto"] and x["fuente"] == "notas" for x in items) and any(x["clase"] == "positivo" for x in items)
    _w, said = ask("¿qué sabes de Rosa Gil?")
    assert "trabaja de noche" in said.lower()


def test_no_confunde_ni_inventa_personas(jv, cole, ask):
    who, said = ask("¿qué sabes de Juan?")
    assert "¿Cuál?" in said and "8B" in said                       # hay dos: pregunta
    for frase in ("¿qué sabes de la luna?", "¿qué sabes de la fotosíntesis?"):
        assert not jv.memoria123_voice(frase, jv.normalize(frase)), frase
    assert not jv.memoria123_voice("Llamé a un taxi y llegó tarde", "llame a un taxi y llego tarde")
    assert PE.data["personas"] == []


def test_corregir_y_borrar_solo_lo_tuyo(jv, cole, ask):
    ask("anota sobre la coordinadora que prefiere los correos por la mañana")
    ask("¿qué sabes de la coordinadora?")
    _w, said = ask("corrige el dato 1: prefiere que la llamen")
    assert "Corregido" in said
    _w, said = ask("¿qué sabes de la coordinadora?")
    assert "prefiere que la llamen" in said and "correos" not in said
    ask("borra el dato 1")
    assert not PE.data["personas"][0]["hechos"]
    ask("¿qué sabes de Juan Pérez de 7A?")
    i = next(k for k, x in enumerate(jv.mem123["items"]) if x["fuente"] == "notas") + 1
    _w, said = ask(f"borra el dato {i}")
    assert "viene de notas" in said and seguimiento.data["7A"]["Juan Pérez"]


def test_prepararme_sin_ia_y_con_ia(jv, cole, ask, monkeypatch):
    ask("hablé con la mamá de Juan de 7A: quedamos en que hará el refuerzo")
    _w, said = ask("prepárame para hablar con la mamá de Juan de 7A sobre las fracciones")
    assert "Empezar por lo bueno" in said and "Revisar lo que quedó" in said
    monkeypatch.setitem(jv.state, "ai", "ok")
    vistos = []
    monkeypatch.setattr(jv, "ai_chat", lambda m, **k: (vistos.append(m[0]["content"]), '{"puntos": ["Reconocer su ayuda", "Acordar una fecha"]}')[1])
    _w, said = ask("prepárame para hablar con la mamá de Juan de 7A")
    assert "Acordar una fecha" in said and "No inventes" in vistos[-1]


def test_borrar_ficha_pide_permiso_y_candado(jv, cole, ask, monkeypatch):
    ask("anota sobre la rectora que cumple en mayo")
    ask("borra la ficha de la rectora")
    assert PE.data["personas"] and cole.pend
    cole.pend[-1][2]()
    assert not PE.data["personas"]
    monkeypatch.setattr(jv, "lk_locked", lambda: True)
    assert jv.handle_centro123({})["estado"] is None


def test_la_ficha_se_guarda(cole, tmp_path):
    p = PE.ensure("Andrea Ortiz", tipo="contacto")
    PE.add(p, "le gusta el café")
    PE.load()
    assert PE.data["personas"][0]["hechos"][0]["texto"] == "Le gusta el café"


# ============================================================================ MISIONES
def _mision(jv, cole, ask, txt="misión: que los que van perdiendo en 7A se recuperen"):
    ask(txt)
    return MI.data["misiones"][-1]


def test_mision_se_aprueba_corre_y_mide(jv, cole, ask, monkeypatch):
    ordenes = []
    monkeypatch.setattr(jv, "telegram_run", lambda o: (ordenes.append((o, jv._tl.via)), "Listo, quedó en Documentos.")[1])
    monkeypatch.setitem(jv.state, "ai", "ok")                         # (la IA de las pruebas no contesta: sale el plan de fábrica)
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    m = _mision(jv, cole, ask)
    assert m["estado"] == "propuesta" and not ordenes and set(m["medida"]["base"]) == {"Juan Pérez", "Luna Díaz"}
    assert "Tú:" in cole.pend[-1][1]
    cole.pend[-1][2]()
    assert m["estado"] == "activa" and len(ordenes) == 2 and all(v == "tarea" for _o, v in ordenes)
    jv.mi123_day(m)
    assert len(ordenes) == 2                                          # una vez al día
    seguimiento.data["7A"]["Juan Pérez"] = [{"actividad": "x", "nota": 4.0, "fecha": HOY.isoformat(), "origen": "voz"}]
    _w, said = ask("¿cómo va la misión 1?")
    assert "1 de 2 estudiantes" in said
    seguimiento.data["7A"]["Luna Díaz"] = [{"actividad": "x", "nota": 3.5, "fecha": HOY.isoformat(), "origen": "voz"}]
    jv.mi123_day(m, forzar=True)
    assert m["estado"] == "lograda" and "lograda" in cole.avisos[-1]


def test_lo_delicado_de_una_mision_pide_permiso(jv, cole, monkeypatch):
    for mala in ("envía un correo a los padres", "ponle 5 a Juan de 7A", "borra las notas de 7A", "haz un taller y mándalo por WhatsApp", "paga el recibo",
                 "abre el explorador", "prepara y publica la circular"):
        assert not MI.segura(mala), mala
    for buena in ("crea un taller de fracciones para séptimo", "investiga juegos de fracciones", "¿quiénes están en riesgo en 7A?"):
        assert MI.segura(buena), buena
    corridas = []
    monkeypatch.setattr(jv, "telegram_run", lambda o: (corridas.append(o), "Hecho.")[1])
    monkeypatch.setitem(jv.state, "ai", "ok")
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    pasos = MI.plan_clean({"pasos": [{"titulo": "Avisar", "tipo": "jarvis", "orden": "envía un correo a los padres", "dia": 0},
                                     {"titulo": "Taller", "tipo": "jarvis", "orden": "crea un taller de fracciones", "dia": 0}, {"titulo": "", "tipo": "x"}, 7]})
    m = MI.nueva("algo", "", pasos)
    m["estado"] = "activa"
    jv.mi123_day(m)
    assert corridas == ["crea un taller de fracciones"] and "Avisar" in cole.pend[-1][0]
    cole.pend[-1][3]()
    assert pasos[0]["estado"] == "omitido"


def test_mision_estancada_propone_otro_plan(jv, cole, monkeypatch):
    monkeypatch.setitem(jv.state, "ai", "ok")
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    monkeypatch.setattr(jv, "ai_chat", lambda m, **k: '{"pasos": [{"titulo": "Tutoría en parejas", "tipo": "tu", "dia": 1}, {"titulo": "Quiz corto", "tipo": "jarvis", "orden": "haz un quiz de fracciones", "dia": 2}]}')
    m = MI.nueva("recuperar 7A", "", MI.plan_clean({"pasos": [{"titulo": "Hablar", "tipo": "tu", "dia": 0}]}),
                 {"tipo": "recuperacion", "curso": "7A", "umbral": 3.0, "base": {"Juan Pérez": 2.0}}, hoy=HOY - datetime.timedelta(days=20))
    m.update(estado="activa", avances=[{"f": (HOY - datetime.timedelta(days=18)).isoformat(), "logrado": 0, "total": 1, "suben": 0}])
    jv.mi123_day(m)
    assert "Cambiar el plan" in cole.pend[-1][0]
    cole.pend[-1][2]()
    assert [p["titulo"] for p in m["pasos"]] == ["Tutoría en parejas", "Quiz corto"]


def test_control_de_misiones(jv, cole, ask):
    m = MI.nueva("ordenar el aula", "", MI.plan_clean({"pasos": [{"titulo": "Hablar con las familias", "tipo": "tu", "dia": 0}, {"titulo": "Pintar", "tipo": "tu", "dia": 3}]}))
    m["estado"] = "activa"
    assert "Marcado" in ask("ya hablé con las familias de la misión 1")[1] and m["pasos"][0]["estado"] == "hecho"
    ask("pausa la misión")
    assert m["estado"] == "pausada"
    ask("reanuda la misión 1")
    assert m["estado"] == "activa"
    ask("ya hice el paso 2 de la misión 1")
    jv.mi123_day(m, forzar=True)
    assert m["estado"] == "lograda"
    jv._tl.via = "enlace"
    try:
        ask("misión: conquistar el mundo entero")
    finally:
        jv._tl.via = None
    assert len(MI.data["misiones"]) == 1


# ============================================================================ SE CORRIGE SOLO
def _errs(texto, n=4, origen="EN VIVO", horas=2):
    t = datetime.datetime.now() - datetime.timedelta(hours=horas)
    return [{"t": (t + datetime.timedelta(minutes=i)).isoformat(timespec="seconds"), "nivel": "error", "origen": origen, "error": f"{texto} {100000 + i}",
             "orden": "", "traza": ""} for i in range(n)]


def test_propone_aplica_vigila_y_deshace(jv, cole, monkeypatch):
    errs = _errs("gemini-4-live se cerró tras")
    monkeypatch.setattr(errores, "recent", lambda n=50: errs)
    monkeypatch.setitem(jv.settings, "live_version", "nueva")
    monkeypatch.setattr(jv, "apply_settings", lambda d: jv.settings.update(d))
    prs = jv.mj123_check()
    assert len(prs) == 1 and prs[0]["d"]["cambios"] == {"live_version": "estable"}
    jv.mj123_propose(prs[0])
    assert jv.settings["live_version"] == "nueva" and not jv.mj123_check()     # nada sin tu «sí», y no insiste cada día
    cole.pend[-1][2]()
    assert jv.settings["live_version"] == "estable" and MJ.data["mejoras"][0]["estado"] == "a prueba"
    errs += [dict(e, t=(datetime.datetime.now() + datetime.timedelta(minutes=5)).isoformat(timespec="seconds")) for e in errs[:2]]
    jv.mj123_check()
    assert "Deshacer la mejora 1" in cole.pend[-1][0]
    cole.pend[-1][2]()
    assert jv.settings["live_version"] == "nueva" and MJ.data["mejoras"][0]["estado"] == "deshecha"


def test_lo_que_no_sabe_deja_informe_sin_claves(jv, cole, monkeypatch, tmp_path):
    monkeypatch.setitem(jv.settings, "output_dir", str(tmp_path))
    monkeypatch.setattr(errores, "recent", lambda n=50: _errs("KeyError raro token=abcdefgh12345678", origen="AULA"))
    txt = jv.mj123_propose(jv.mj123_check()[0])
    f = list((tmp_path / "Informes de Jarvis").iterdir())
    assert "No sé arreglarlo solo" in txt and len(f) == 1 and "abcdefgh12345678" not in f[0].read_text(encoding="utf-8")


def test_mejora_que_sirvio_y_errores_sueltos(cole):
    assert MJ.grupos(_errs("x", n=2)) == []
    g = MJ.grupos(_errs("timed out"))[0]
    assert MJ.diagnostico(g, {})["tipo"] == "consejo"
    m = MJ.nueva(g, {"titulo": "a", "dice": "b", "tipo": "ajuste", "cambios": {"x": 1}}, {"x": 0}, ahora=datetime.datetime.now() - datetime.timedelta(days=4))
    assert MJ.revisar([]) == [(m, "sirvió")]
