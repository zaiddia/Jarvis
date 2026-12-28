"""12.146: aplicaciones con Lovable: la instrucción se escribe aquí, sin nombres de estudiantes, y la envía la persona."""
import types
import urllib.parse

import pytest

import lovable as LV
from test_12128 import espera

CUERPO = "Es un juego de fracciones para sexto. " * 10


@pytest.mark.parametrize("s,o", [("crea en Lovable una aplicación para practicar fracciones", ("crea", "una aplicacion para practicar fracciones")), ("hazme una app de inglés con Lovable", ("crea", "una app de ingles")),
                                 ("pídele a Lovable que haga un juego de verbos", ("crea", "un juego de verbos")), ("abre Lovable", ("abre", "")), ("repite la instrucción de Lovable", ("otra", "")),
                                 ("¿qué es Lovable?", None), ("hazme una página sobre fracciones", None), ("crea una aplicación", None)])
def test_frases(s, o):
    assert LV.orden(s) == o


def test_instruccion_y_enlace():
    x = LV.arma("un juego", CUERPO)
    assert "un juego" in x and CUERPO.strip() in x and x.endswith(LV.REGLAS) and len(LV.arma("a", "x" * 90000)) < LV.TOPE
    assert LV.REGLAS in LV.arma("un juego", "") and LV.pide_datos("una app para registrar las notas") and not LV.pide_datos("un juego de fracciones")
    u = LV.enlace("¿a & b # c?\nsí")
    assert u.startswith("https://lovable.dev/#prompt=") and u.count("#") == 1 and "&" not in u and urllib.parse.unquote(u.split("=", 1)[1]) == "¿a & b # c?\nsí"


@pytest.fixture
def lov(jv, monkeypatch, tmp_path):
    import nucleo.lovable146 as M
    r = types.SimpleNamespace(web=[], pega=[], av=[], pide=[])
    monkeypatch.setitem(jv.settings, "output_dir", str(tmp_path))
    monkeypatch.setitem(jv.state, "ai", "ok")
    monkeypatch.setitem(jv.lv146, "texto", "")
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    monkeypatch.setattr(jv, "notify", lambda m, *a, **k: r.av.append(m))
    monkeypatch.setattr(jv, "ai_chat", lambda m, **k: r.pide.append(m[0]["content"]) or CUERPO + " Ejemplo de Laura Gómez.")
    monkeypatch.setattr(jv.webbrowser, "open", lambda u: r.web.append(u))
    monkeypatch.setattr(M.skills, "pyperclip", types.SimpleNamespace(copy=r.pega.append))
    monkeypatch.setitem(jv.aula.data, "cursos", {"6A": ["Laura Gómez Ruiz", "Pedro Díaz Mora"]})
    return r


def test_sin_nombres_y_sin_enviar(jv, lov, ask, tmp_path):
    jv.settings["privacy_students"], antes = False, jv.settings.get("privacy_students", True)
    try:
        ask("crea en Lovable una aplicación para que Laura Gómez practique fracciones")
        assert espera(lambda: lov.av)
    finally:
        jv.settings["privacy_students"] = antes
    x = lov.pega[-1]
    assert "Gómez" not in x and "Gómez" not in lov.pide[0] and "Estudiante 1" in x and "pulsa enviar" in lov.av[-1]
    assert next((tmp_path / "Lovable").iterdir()).read_text(encoding="utf-8") == x
    c = jv.app.test_client()
    ruta = lov.web[-1].replace(jv.URL, "")
    r = c.get(ruta)
    assert r.status_code == 302 and urllib.parse.unquote(r.headers["Location"]) == "https://lovable.dev/#prompt=" + x and c.get(ruta).status_code == 404
    ask("repite la instrucción de Lovable")
    assert len(lov.web) == 2 and lov.web[0] != lov.web[1]


def test_sin_ia_datos_y_celular(jv, lov, ask, monkeypatch):
    def cae(*a, **k):
        raise jv.AIError("x", why="caída")
    monkeypatch.setattr(jv, "ai_chat", cae)
    assert "datos reales" in ask("crea en Lovable una app para registrar las notas de 6A")[1]
    assert espera(lambda: lov.av) and "versión corta" in lov.av[-1] and LV.REGLAS in lov.pega[-1]
    monkeypatch.setattr(jv._tl, "remote", True, raising=False)
    assert "frente al computador" in ask("crea en Lovable un juego de verbos")[1] and len(lov.web) == 1
