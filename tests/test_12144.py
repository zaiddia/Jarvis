"""12.144: cortometrajes con Google Flow: Jarvis pasa las escenas, recoge las descargas y arma la película; la cuenta la maneja la persona."""
import json
import os

import pytest

import cine
import flowcine as FL
from test_1250 import G
from test_12128 import espera
from test_12143 import video

URL = "https://flow.google.com/project/00000000-1111-2222-3333-444444444444"


@pytest.mark.parametrize("s,o", [("lleva la película a Flow", ("lleva", 0)), ("sigue la película en Google Flow", ("lleva", 0)), ("sigue con el cortometraje en Flow", ("lleva", 0)), ("abre Flow", ("abre", 0)), ("abre mi proyecto de Flow", ("abre", 0)), ("repite la escena tres", ("repite", 3)),
                                 ("copia la escena 2", ("copia", 2)), ("salta esta escena", ("salta", 0)), ("ese clip es de la escena 4", ("era", 4)), ("¿cómo va la película en Flow?", ("va", 0)), ("¿Cuántos créditos cuesta la película?", ("costo", 0)),
                                 ("para Flow", ("para", 0)), ("copia los personajes", ("fichas", 0)), ("arma la película", None), ("¿qué es Flow?", None), ("pon una película", None)])
def test_frases(s, o):
    assert FL.orden(s) == o


def test_enlace_y_creditos():
    assert FL.enlace(f"usa este {URL} por favor") == URL and not FL.enlace("https://flow.google.com.malo.co/project/00000000-1111") and not FL.enlace("https://otro.com/?u=flow.google.com/project/1234567890")
    e = [{"segundos": 6}] * 8
    assert FL.creditos(e) == {"360": 48, "720": 144, "veo": 80} and "u 80 en Veo" in FL.cuenta(e)
    assert FL.con_sitio("crea una pelicula sobre el agua con flow") == ("crea una pelicula sobre el agua", "flow")


def test_la_narracion_va_con_su_escena_aunque_falte_una():
    f = [("/c/escena 3.mp4", 3), ("/c/escena 1.mp4", 9), ("/c/otro.mp4", 1)]
    assert cine.clip_scenes(f, 4) == [("/c/escena 1.mp4", 1), ("/c/otro.mp4", 2), ("/c/escena 3.mp4", 3)]


def test_descarga_a_medias_no_cuenta():
    assert FL.nuevos({}, {"a.mp4": (50000, 1)}) == [] and FL.nuevos({"a.mp4": (30000, 1)}, {"a.mp4": (50000, 2)}) == []
    assert FL.nuevos({"a.mp4": (50000, 1)}, {"a.mp4": (50000, 1), "b.crdownload": (50000, 1)}) == ["a.mp4"]


@pytest.fixture
def flow(jv, monkeypatch, tmp_path):
    import types
    r = types.SimpleNamespace(av=[], pega=[], web=[], bajo=tmp_path / "Descargas", out=tmp_path)
    r.bajo.mkdir()
    import nucleo.flow144 as M
    monkeypatch.setitem(jv.settings, "output_dir", str(tmp_path))
    monkeypatch.setitem(jv.settings, "flow_project", "")
    monkeypatch.setitem(jv.state, "ai", "ok")
    monkeypatch.setitem(jv.alto124, "on", False)
    monkeypatch.setattr(jv, "save_settings_file", lambda *a, **k: None)
    monkeypatch.setattr(jv, "ai_chat", lambda *a, **k: json.dumps(dict(G, musica="calma")))
    monkeypatch.setattr(jv, "notify", lambda m, *a, **k: r.av.append(m))
    monkeypatch.setattr(jv, "_open_doc", lambda p: r.av.append("ABRE " + p))
    monkeypatch.setattr(jv, "start_job", lambda label, fn, name="": fn())
    monkeypatch.setattr(jv, "_synth", lambda *a: None)
    monkeypatch.setattr(jv.webbrowser, "open", lambda u: r.web.append(u))
    monkeypatch.setattr(M.skills, "pyperclip", types.SimpleNamespace(copy=r.pega.append))
    monkeypatch.setattr(M, "fl144_descargas", lambda: str(r.bajo))
    jv.cine_state.update(busy=False, last="")
    yield r
    jv.fl144_stop()
    jv.cine_state.update(busy=False, last="")


def test_de_la_idea_a_la_pelicula(jv, flow, ask):
    video(flow.bajo / "vacaciones.mp4", 1)                     # lo que ya estaba no se toca
    ask(f"usa este proyecto de Flow: {URL}")
    assert jv.settings["flow_project"] == URL
    ask("crea un cortometraje vertical sobre el ciclo del agua para quinto con Flow")
    assert flow.web == [URL] and "vertical 9:16" in flow.pega[-1] and "El sol calienta a Gota" in flow.pega[-1] and "Copié la escena 1" in flow.av[-1]
    assert "espero la escena 1 de 2" in jv.jobs_list()[0]["t"]
    video(flow.bajo / "Sol_y_gota.mp4", 1)
    assert espera(lambda: "Llegó la escena 1" in flow.av[-1], 15) and "Gota se junta" in flow.pega[-1]
    f = jv.cine_last_project()
    assert os.path.exists(flow.bajo / "Sol_y_gota.mp4") and list(FL.hechas(f)) == [1]
    video(flow.bajo / "otra.mp4", 1)
    assert espera(lambda: any("Lista la película" in a and "música" in a for a in flow.av), 40), flow.av
    mp4 = next(a for a in flow.av if a.startswith("ABRE") and a.endswith(".mp4"))[5:]
    import subprocess

    import animar
    assert "720x1280" in subprocess.run([animar.ffmpeg_exe(), "-i", mp4], capture_output=True, text=True).stderr and not jv.fl144["on"]


def test_corregir_repetir_y_retomar(jv, flow, ask):
    ask("crea una película sobre el ciclo del agua")
    ask("lleva la película a Flow")
    f = jv.cine_last_project()
    video(flow.bajo / "a.mp4", 1)
    assert espera(lambda: list(FL.hechas(f)) == [1] and jv.fl144["n"] == 2, 15)
    ask("ese clip es de la escena 2")
    assert list(FL.hechas(f)) == [2] and jv.fl144["n"] == 1
    ask("para Flow")
    assert not jv.fl144["on"]
    assert "1 de 2 escenas" in ask("¿cómo va la película en Flow?")[1]
    assert "Copié la escena 1" in ask("sigue la película en Flow")[1]
    assert "Copié la escena 2" in ask("repite la escena 2")[1] and "tiene 2 escenas" in ask("repite la escena 9")[1]
    jv.alto124["on"] = True
    assert espera(lambda: not jv.fl144["on"], 5)
    jv.alto124["on"] = False


def test_sin_pelicula_y_desde_el_celular(jv, flow, ask, monkeypatch):
    assert "Todavía no hay ninguna película" in ask("lleva la película a Flow")[1] and not flow.web
    monkeypatch.setattr(jv._tl, "remote", True, raising=False)
    assert "frente al computador" in ask("abre Flow")[1] and not flow.web
