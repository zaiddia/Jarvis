"""Pruebas de la 12.126: Gemini Live 1, Helium, avisos que aprenden y el celular sincronizado y cifrado."""
import base64
import copy
import datetime
import json
import time

import pytest

import aula
import horario
import interrumpir as IN
import notas
import seguimiento
import sincel as SC


# ============================================================================ 1. VOZ EN VIVO
@pytest.fixture
def vivo(jv, monkeypatch):
    for k, v in (("live_version", "nueva"), ("live_model", "gemini-3.8-live"), ("live_search", True)):
        monkeypatch.setitem(jv.settings, k, v)
    monkeypatch.setattr(jv, "_live_load", lambda: {})
    monkeypatch.setattr(jv, "save_settings_file", lambda: None)
    jv.v4.update(pausas={}, cuotas={})
    yield
    jv.v4.update(pausas={}, cuotas={})


def test_live1_primero_y_sin_campos_que_rechaza(jv, vivo):
    at = jv._live_attempts()
    ms = list(dict.fromkeys(a[0] for a in at))
    assert ms[:3] == ["gemini-live-1", "gemini-4-live", "gemini-3.8-live"]
    s = at[0][2]["setup"]
    assert "proactivity" not in s and "historyConfig" not in s and s["generationConfig"]["thinkingConfig"] == {"thinkingLevel": "LOW"}
    assert "proactivity" in next(a for a in at if a[0] == "gemini-4-live")[2]["setup"]


def test_sin_cuota_pasa_a_la_4_y_vuelve(jv, vivo, monkeypatch):
    jv.v4_after_close("gemini-live-1", "You exceeded your current quota")
    assert jv.live_nuevas() == ["gemini-4-live"]
    primera = jv.v4["pausas"]["gemini-live-1"]
    jv.v4_after_close("gemini-live-1", "quota")
    assert jv.v4["pausas"]["gemini-live-1"] >= primera and jv.v4["pausas"]["gemini-live-1"] - time.time() <= 86400 + 400
    monkeypatch.setitem(jv.v4, "pausas", {"gemini-live-1": time.time() - 1})
    assert jv.live_nuevas()[0] == "gemini-live-1"
    jv.v4_after_open("gemini-3.8-live")                 # ninguna nueva conectó: descansan las dos
    assert jv.live_nuevas() == []
    jv.v4_use("estable")
    assert jv.live_nuevas() == [] and jv._live_attempts()[0][0] == "gemini-3.8-live"


# ============================================================================ 2. HELIUM
@pytest.fixture
def gem(jv, monkeypatch):
    for k, v in (("ai_provider", "gemini"), ("gemini_api_key", "x"), ("gemini_model", "gemini-3.5-flash-lite"), ("nvidia_api_key", ""), ("iteracompute_api_key", ""), ("ai_heavy_provider", "auto"),
                 ("ai_heavy_model", "")):
        monkeypatch.setitem(jv.settings, k, v)
    monkeypatch.setitem(jv.net, "offline", False)
    monkeypatch.setattr(jv._tl, "in_job", True, raising=False)
    jv._heavy_off126.clear()
    yield
    jv._heavy_off126.clear()


def test_helium_hace_lo_pesado_y_descansa_sola(jv, gem, monkeypatch):
    c = jv.heavy_pick(4000, jv._ai_cfg())
    assert c["model"] == "gemini-helium" and jv.heavy_pick(500, jv._ai_cfg()) is None
    g = jv._gemini_body(c, [{"role": "user", "content": "x"}], 4000)["generationConfig"]
    assert g["thinkingConfig"] == {"thinkingLevel": "high"} and g["maxOutputTokens"] > 4000
    assert jv._gemini_body(dict(c, heavy=False), [{"role": "user", "content": "x"}], 300)["generationConfig"]["thinkingConfig"] == {"thinkingLevel": "minimal"}
    usados = []

    def chat(cfg, *a, **k):
        usados.append(cfg["model"])
        if cfg["model"] == "gemini-helium":
            raise jv.AIError("lleno", kind="quota")
        return "hecho"
    monkeypatch.setattr(jv, "_cloud_chat", chat)
    out = jv._with_fallback(jv.vision_fina(jv._ai_cfg()), lambda x: jv._cloud_chat(x, []))
    assert out == "hecho" and usados == ["gemini-helium", "gemini-3.5-flash-lite"]
    assert jv.settings["gemini_model"] == "gemini-3.5-flash-lite" and not jv.c73_is_down("gemini")     # no frena tu Gemini de siempre
    assert not jv.heavy_free("gemini") and jv.vision_fina(jv._ai_cfg())["model"] == "gemini-3.5-flash-lite"
    monkeypatch.setitem(jv.settings, "nvidia_api_key", "y")
    assert jv.heavy_pick(4000, jv._ai_cfg())["ai_provider"] == "nvidia"


# ============================================================================ 3. SINCRONIZAR (reglas)
def _d(**k):
    d = {"cursos": {"7A": {"est": ["Juan Pérez", "Ana Ruiz"], "asis": {"2026-12-01": ["Ana Ruiz"]}, "notas": {"Quiz": {"Juan Pérez": 4.5}}}},
         "notas": [{"id": "a1", "texto": "Calificar", "fecha": "2026-12-28", "hora": "", "hecho": False}], "horario": [{"dia": 1, "ini": "07:00", "fin": "08:00", "curso": "7A", "materia": "Mate"}]}
    d.update(k)
    return d


def test_ida_y_vuelta_y_tres_fotos():
    a = SC.aplanar(_d())
    assert SC.aplanar(SC.armar(a)) == a
    pc, cel = dict(a), dict(a)
    pc["n|7a|taller|ana ruiz"] = [3.0, "Taller"]
    cel["n|7a|quiz|juan perez"] = [5.0, "Quiz"]
    cel.pop("f|7a|2026-12-01|ana ruiz")
    j, ch, b = SC.juntar(a, pc, cel)
    assert j["n|7a|taller|ana ruiz"][0] == 3 and j["n|7a|quiz|juan perez"][0] == 5 and "f|7a|2026-12-01|ana ruiz" not in j and not ch and b == {"pc": 1, "cel": 0}
    pc["n|7a|quiz|juan perez"] = [2.0, "Quiz"]
    j, ch, _ = SC.juntar(a, pc, cel)
    assert j["n|7a|quiz|juan perez"][0] == 2 and len(ch) == 1 and "el celular tenía 5.0" in SC.describir(*ch[0], j)


def test_sin_base_no_se_borra_nada():
    a = SC.aplanar(_d())
    j, ch, b = SC.juntar(None, a, {})
    assert j == a and b == {"pc": 0, "cel": 0}
    j, ch, b = SC.juntar({}, {}, a)
    assert j == a


def test_un_cambio_le_gana_a_un_borrado():
    a = SC.aplanar(_d())
    pc, cel = dict(a), dict(a)
    k = "n|7a|quiz|juan perez"
    cel.pop(k)
    pc[k] = [3.0, "Quiz"]
    assert SC.juntar(a, pc, cel)[0][k][0] == 3


# ============================================================================ 3b. SINCRONIZAR (con el PC de verdad y por el sobre cifrado)
@pytest.fixture
def pc(jv, monkeypatch, tmp_path):
    viejo = (copy.deepcopy(aula.data), copy.deepcopy(seguimiento.data), copy.deepcopy(notas.notes), copy.deepcopy(horario.items), aula._path, seguimiento._path, notas._path, horario._path)
    aula._path, seguimiento._path, notas._path, horario._path = (str(tmp_path / f"{x}.json") for x in ("a", "s", "n", "h"))
    hoy = datetime.date.today().isoformat()
    aula.data.update(cursos={"7A": ["Juan Pérez", "Ana Ruiz", "Luis Gil"]}, activo="7A", pendientes={}, asistencia={"7A": {hoy: ["Luis Gil"]}})
    seguimiento.data.clear()
    seguimiento.data["7A"] = {"Juan Pérez": [{"actividad": "Quiz", "nota": 4.5, "fecha": hoy, "origen": "voz", "dim": "saber"}], "Retirado Díaz": [{"actividad": "Quiz", "nota": 2.0, "fecha": hoy, "origen": "voz"}]}
    notas.notes[:] = [{"id": "p1", "texto": "Calificar los talleres", "creado": "", "fecha": "", "hora": "", "hecho": False, "avisado": []}]
    horario.items[:] = [{"dia": 0, "inicio": "07:00", "fin": "08:00", "curso": "7A", "materia": "Mate"}]
    monkeypatch.setitem(jv.settings, "mobile_token", "0123456789abcdef01234567")
    monkeypatch.setitem(jv.sc126, "path", str(tmp_path / "sync.json"))
    jv.mobile["fails"].clear()
    yield hoy
    aula.data.clear()
    aula.data.update(viejo[0])
    seguimiento.data.clear()
    seguimiento.data.update(viejo[1])
    notas.notes[:], horario.items[:] = viejo[2], viejo[3]
    aula._path, seguimiento._path, notas._path, horario._path = viejo[4:]


class Celular:
    def __init__(self, jv, eq="cel-1"):
        self.jv, self.eq, self.ver, self.d, self.n = jv, eq, "", {"cursos": {}, "notas": [], "horario": []}, 0

    def sobre(self, ruta, cuerpo, **k):
        self.n += 1
        s = self.jv.sobre_cerrar({"ruta": ruta, "cuerpo": cuerpo, "t": k.get("t", time.time()), "id": k.get("id", f"{self.eq}-{self.n}-{time.time()}")})
        return self.jv.mobile_app.test_client().post("/api/sobre", json=s)

    def sync(self, perder=False, **k):
        r = self.jv.sobre_abrir(self.sobre("/api/sync", {"equipo": self.eq, "ver": self.ver, "datos": self.d, **k}).get_json())
        if r["ok"] and not perder:
            self.ver, self.d = r["ver"], r["datos"]
        return r


def test_celular_nuevo_recibe_todo_y_devuelve_cambios(jv, pc):
    c = Celular(jv)
    r = c.sync()
    assert r["cuenta"] == {"cursos": 1, "estudiantes": 3, "notas": 1, "fallas": 1, "pendientes": 1} and r["recibidos"] == 0
    assert c.d["cursos"]["7A"]["est"] == ["Juan Pérez", "Ana Ruiz", "Luis Gil"] and c.d["horario"][0]["dia"] == 1      # el lunes de JavaScript
    c.d["cursos"]["7A"]["notas"]["Quiz"]["Ana Ruiz"] = 3.5
    c.d["cursos"]["7A"]["notas"]["Quiz"]["Juan Pérez"] = 5
    c.d["cursos"]["7A"]["asis"][pc] = ["Ana Ruiz"]
    c.d["notas"][0]["hecho"] = True
    c.d["notas"].append({"id": "c9", "texto": "Llamar a Rosa", "fecha": "2027-01-10", "hora": "15:00", "hecho": False})
    r = c.sync()
    assert seguimiento.data["7A"]["Ana Ruiz"][0]["nota"] == 3.5 and aula.data["asistencia"]["7A"][pc] == ["Ana Ruiz"]
    j = seguimiento.data["7A"]["Juan Pérez"]
    assert len(j) == 1 and j[0]["nota"] == 5 and j[0]["dim"] == "saber"           # se corrige la misma nota, no se duplica
    assert [n["hecho"] for n in notas.notes] == [True, False] and notas.notes[1]["avisado"] == []
    assert seguimiento.data["7A"]["Retirado Díaz"][0]["nota"] == 2.0               # lo de quien ya no está en la lista no se toca
    assert c.sync()["recibidos"] == 0


def test_si_se_pierde_la_respuesta_no_se_deshace_nada(jv, pc):
    c = Celular(jv)
    c.sync()
    seguimiento.data["7A"]["Juan Pérez"][0]["nota"] = 2.0     # el PC cambia…
    c.d["cursos"]["7A"]["notas"]["Quiz"]["Luis Gil"] = 4.0    # …y el celular también
    c.sync(perder=True)
    assert seguimiento.data["7A"]["Luis Gil"][0]["nota"] == 4.0
    c.sync()
    assert seguimiento.data["7A"]["Juan Pérez"][0]["nota"] == 2.0 and c.d["cursos"]["7A"]["notas"]["Quiz"]["Juan Pérez"] == 2.0


def test_borrados_grandes_y_datos_cerrados(jv, pc, monkeypatch):
    aula.data["cursos"]["8B"] = [f"Estudiante {chr(65 + i)}" for i in range(20)]
    c = Celular(jv)
    c.sync()
    antes = copy.deepcopy(c.d)
    monkeypatch.setattr(aula, "locked", True)
    assert not c.sync()["ok"]
    monkeypatch.setattr(aula, "locked", False)
    guardado = aula.data["cursos"].pop("8B")
    r = c.sync()
    assert not r["ok"] and r["pregunta"] and "celular" in r["motivo"] and c.d == antes
    assert c.sync(confirmar=True)["ok"] and "8B" not in c.d["cursos"]
    aula.data["cursos"]["8B"] = guardado
    c.sync()
    del c.d["cursos"]["8B"]                             # borrar un curso en el celular no lo borra del PC
    assert c.sync()["ok"] and "8B" in aula.data["cursos"] and "8B" not in c.d["cursos"]


def test_el_orden_de_la_lista_se_respeta(jv, pc):
    c = Celular(jv)
    lista = [f"Alumno {x}" for x in "ZQAMBYCXD"]
    c.d["cursos"]["9C"] = {"est": list(lista), "asis": {}, "notas": {}}
    c.sync()
    assert aula.data["cursos"]["9C"] == lista and c.d["cursos"]["9C"]["est"] == lista


def test_dos_celulares_y_pendiente_repetido(jv, pc):
    a, b = Celular(jv, "a"), Celular(jv, "b")
    b.d["notas"] = [{"id": "zz", "texto": "calificar los talleres", "fecha": "", "hora": "", "hecho": False}]
    r = b.sync()
    assert r["ids"] == {"zz": "p1"} and len(notas.notes) == 1
    a.sync()
    a.d["cursos"]["7A"]["notas"]["Quiz"]["Ana Ruiz"] = 4
    a.sync()
    b.sync()
    assert b.d["cursos"]["7A"]["notas"]["Quiz"]["Ana Ruiz"] == 4


def test_el_sobre_no_se_abre_ni_se_repite(jv, pc):
    c = Celular(jv)
    s = jv.sobre_cerrar({"ruta": "/api/estado", "cuerpo": {}, "t": time.time(), "id": "u1"})
    assert "Juan" not in json.dumps(s) and "0123456789" not in json.dumps(s)
    w = jv.mobile_app.test_client()
    r = w.post("/api/sobre", json=s)
    assert r.status_code == 200 and jv.sobre_abrir(r.get_json())["cuerpo"]["version"] == jv.VERSION
    assert w.post("/api/sobre", json=s).status_code == 409           # repetido
    assert c.sobre("/api/estado", {}, t=time.time() - 900).status_code == 409
    malo = dict(s, ct=base64.b64encode(b"x" * 40).decode())
    assert w.post("/api/sobre", json=malo).status_code == 403 and w.post("/api/sobre", json={}).status_code == 403
    assert c.sobre("/api/otra", {}).status_code == 404


# ============================================================================ 6. AVISOS QUE APRENDEN
@pytest.fixture
def av(jv, monkeypatch, tmp_path):
    IN.configure(str(tmp_path / "i.json"))
    jv.av126.update(tema="", t=0.0, hasta=0.0, porque="", resumen="")
    dichos = []
    monkeypatch.setattr(jv, "notify", lambda t, o="": dichos.append(t))
    yield dichos
    IN._path = None
    IN.data.update(temas={}, cola=[], dichos=[])


def test_aprende_de_que_lo_callen(jv, av, monkeypatch):
    for i in range(3):
        IN.data["dichos"].clear()
        jv.av126_notify("oficios", f"Falta barrer {i}")
        assert len(av) == i + 1
        jv.av126_cut()
    IN.data["dichos"].clear()
    jv.av126_notify("oficios", "Falta trapear")
    assert len(av) == 3 and IN.data["cola"][0]["x"] == "Falta trapear"
    assert jv.notices[-1]["text"] == "Falta trapear" and jv.notices[-1]["tema"] == "oficios"
    jv.av126_cut()                                      # callarlo cuando no hay aviso sonando no cuenta
    assert IN.data["temas"]["oficios"]["no"] < 3
    for _ in range(3):
        jv.av126_rate("oficios", True)
    assert IN.aprendido("oficios") == "ya"


def test_lo_importante_no_se_calla_solo(jv, av):
    for i in range(10):
        IN.data["dichos"].clear()
        jv.av126_notify("pagos", f"Paga la luz {i}")
        jv.av126_cut()
    assert len(av) == 10


def test_no_repite_ni_interrumpe_de_mas(jv, av):
    jv.av126_notify("lluvia", "Va a llover")
    jv.av126_notify("lluvia", "Va a llover")
    assert av == ["Va a llover"]
    for x in "abc":
        jv.av126_notify("festivos", f"Festivo {x}")
    assert len(av) == 3 and [c["x"] for c in IN.data["cola"]] == ["Festivo c"]


def test_avisos_por_voz_y_resumen(jv, av, ask, monkeypatch):
    assert "ya no te lo digo" in ask("no me avises de las pausas")[1]
    jv.av126_notify("pausa", "Llevas dos horas")
    assert not av and not IN.data["cola"]
    assert "va al resumen" in ask("deja la lluvia para el resumen")[1]
    jv.av126_notify("lluvia", "Va a llover a las 5")
    assert "Va a llover a las 5." in ask("dame el resumen de avisos")[1]
    assert "No tengo avisos" in ask("¿qué avisos guardaste?")[1]
    assert "te aviso siempre" in ask("avísame siempre de la lluvia")[1]
    jv.av126_notify("lluvia", "Llueve ya")
    assert av == ["Llueve ya"] and "me pediste avisarte siempre" in ask("¿por qué me avisaste?")[1]
    assert "las pausas" in ask("¿qué aprendiste de mis avisos?")[1].lower()
    IN.guardar("mes", "Resumen listo")
    monkeypatch.setitem(jv.settings, "notice_digest", "12:30")
    monkeypatch.setattr(jv, "dnd_reason", lambda *a: "")
    monkeypatch.setattr(jv, "in_quiet_hours", lambda *a: False)
    d = datetime.datetime(2026, 12, 24, 12, 31)
    assert not jv.av126_tick(d.replace(hour=11)) and jv.av126_tick(d) and "Resumen listo" in av[-1]
    IN.guardar("mes", "Otro")
    assert not jv.av126_tick(d)                         # ese resumen ya se dio


def test_frases_que_no_son_para_los_avisos(jv, av):
    for f in ("no me hables", "dime siempre la verdad", "avísame a las 5", "no me avises", "pon música para el resumen"):
        assert not jv.avisos126_voice(f, jv.normalize(f)), f
