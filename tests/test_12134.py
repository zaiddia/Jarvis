"""12.134: la conexión que se queda con Antigravity y el puente para que él use a Jarvis."""
import json
import os
import sys
import time

import pytest

import antigravity as GR
import aprobaciones
from comprobar_mcp_exe import main as comprobar
from test_12128 import espera, si
from test_12133 import agy, avisos  # noqa: F401


@pytest.fixture
def fija(jv, agy, monkeypatch):      # noqa: F811
    import nucleo.antisesion134 as M
    monkeypatch.setattr(M, "subprocess", sys.modules["nucleo.antigravity133"].subprocess)
    jv.gy134.update(fija=True, s=None, cerca=0, t=0.0)
    yield agy
    jv.gy134_cerrar()
    jv.gy134.update(fija=False, cerca=0)


@pytest.mark.parametrize("s,f,c,o", [("conéctate con Antigravity", 0, 0, "conecta"), ("Conéctate siempre con Antigravity", 0, 0, "conecta"), ("desconéctate de Antigravity", 0, 0, "desconecta"), ("desconéctate", 1, 0, "desconecta"),
                                     ("desconéctate", 0, 0, None), ("deja que Antigravity use a Jarvis", 0, 0, "puente"), ("no dejes que Antigravity te use", 0, 0, "sin_puente"),
                                     ("Ahora ponle Sonido", 1, 1, ("ajusta", "ponle Sonido")), ("cambia el título por «Mis fracciones»", 1, 1, ("ajusta", "cambia el título por «Mis fracciones»")), ("mejora la página", 1, 1, ("ajusta", "mejora la página")),
                                     ("ahora ponle sonido", 1, 0, None), ("ahora ponle sonido", 0, 1, ("ajusta", "ponle sonido")), ("pon música", 1, 1, None), ("cambia el volumen", 1, 1, None), ("pon un temporizador de 5 minutos", 1, 1, None),
                                     ("cambia las preguntas del quiz", 1, 1, None), ("agrega leche a la lista", 1, 1, None), ("¿qué hora es?", 1, 1, None), ("abre YouTube", 1, 1, None)])
def test_frases(s, f, c, o):
    assert GR.orden_sesion(s, bool(f), bool(c)) == o


def test_varios_pedidos_por_una_sola_sesion(jv, ask, fija, avisos):      # noqa: F811
    ask("crea un juego de fracciones con Antigravity")
    assert espera(lambda: avisos, 20) and avisos[0].startswith("Listo 1 ñ.")
    assert "sobre el último trabajo" in ask("ahora ponle sonido")[1]
    assert espera(lambda: len(avisos) == 2, 20)
    a, b = fija()
    assert a["pid"] == b["pid"] and a["cwd"] == b["cwd"] and "ponle sonido" in b["txt"]
    assert a["args"][a["args"].index("--mode") + 1] == "accept-edits" and "--sandbox" in a["args"] and "-p" not in a["args"] and not any("skip-perm" in x for x in a["args"])
    ask("crea una página de los planetas con Antigravity")      # un trabajo nuevo, en su carpeta
    assert espera(lambda: len(avisos) == 3, 20) and fija()[2]["cwd"] != a["cwd"] and "--conversation" not in fija()[2]["args"]
    assert jv.gy134_cerrar() and not jv.gy134["s"]


def test_si_se_cae_se_reconecta_y_sigue(jv, fija, monkeypatch):
    monkeypatch.setenv("MODO", "cae")
    r = jv.gy133_run("crea una página")
    u = jv.gy133_ultimo()
    r = jv.gy133_run("ponle sonido", sigue=u)
    v = fija()
    assert r["dicho"] == "Listo 1 ñ." and len(v) == 3 and v[2]["pid"] != v[1]["pid"] and v[2]["cwd"] == v[0]["cwd"]
    assert v[2]["args"][-1] == "conv-123456" and v[2]["txt"].startswith("Se cortó la conexión") and "ponle sonido" in v[2]["txt"]


def test_si_la_sesion_no_sirve_lo_hace_suelto(jv, fija, monkeypatch):
    monkeypatch.setenv("MODO", "nunca")
    assert "Hice un juego" in jv.gy133_run("crea una página")["dicho"]
    assert [("-p" in x["args"]) for x in fija()] == [False, False, True]


@pytest.mark.parametrize("modo,dice", [("cupo", "cupo"), ("abierto", "hacer todo sin preguntar")])
def test_fallas_que_no_se_reintentan(jv, fija, monkeypatch, modo, dice):
    monkeypatch.setenv("MODO", modo)
    with pytest.raises(ValueError, match=dice):
        jv.gy133_run("crea una página")
    assert len(fija()) <= 1


def test_parar_y_cierre_por_ocio(jv, ask, fija, avisos, monkeypatch):      # noqa: F811
    monkeypatch.setenv("MODO", "lento")
    ask("crea un juego de fracciones con Antigravity")
    assert espera(lambda: fija(), 15)
    ask("para Antigravity")
    assert espera(lambda: avisos, 10) and "Paré Antigravity" in avisos[0] and jv.gy134["s"] is None
    monkeypatch.setenv("MODO", "")
    import nucleo.antisesion134 as M
    monkeypatch.setattr(M, "OCIO134", 0.4)
    jv.gy133_run("crea una página")
    assert espera(lambda: jv.gy134["s"] is None, 10) and jv.gy134["fija"]      # se cierra, pero vuelve sola
    assert jv.gy133_run("crea otra página")["dicho"] == "Listo 1 ñ."


def test_conectar_queda_guardado(jv, ask, fija, avisos, monkeypatch):      # noqa: F811
    jv.gy134["fija"] = False
    ask("conéctate con Antigravity")
    assert espera(lambda: avisos) and avisos[0].startswith("Conectado con Antigravity") and not fija()      # conectarse no gasta cupo
    jv.gy134["fija"] = False
    monkeypatch.setattr(jv, "gy133_corto", lambda a, seg=25: (1, ""))
    jv.gy134_inicio()
    assert jv.gy134["fija"] and "Se cerró tu sesión" in avisos[-1]
    ask("desconéctate")
    jv.gy134_inicio()
    assert not jv.gy134["fija"]


def test_lo_que_ya_no_es_para_el(jv, ask, fija):
    jv.gy134.update(cerca=2, t=time.time())
    for q in ("qué hora es", "qué día es hoy") * 2:
        ask(q)
    assert jv.gy134["cerca"] == 0


# ============================================================================ EL PUENTE
def test_puente_con_permiso_y_sin_tocar_lo_demas(jv, ask, fija, monkeypatch, tmp_path):
    import nucleo.antisesion134 as M
    p = tmp_path / ".gemini" / "config" / "mcp_config.json"
    monkeypatch.setattr(M, "_gy_mcp134", lambda: str(p))
    monkeypatch.setitem(jv.settings, "mcp_server_enabled", False)
    monkeypatch.setattr(jv, "apply_settings", lambda d: jv.settings.update(d))
    p.parent.mkdir(parents=True)
    p.write_text('{"mcpServers": {"otro": {"command": "x"}}, "algo": 1}')
    ask("deja que Antigravity use a Jarvis")
    assert "jarvis" not in p.read_text() and aprobaciones.pending()
    si(jv)
    assert espera(lambda: "jarvis" in p.read_text())
    d = json.loads(p.read_text())
    assert d["algo"] == 1 and d["mcpServers"]["otro"] == {"command": "x"} and d["mcpServers"]["jarvis"] == jv.mcp_enlace134() and jv.settings["mcp_server_enabled"]
    monkeypatch.setattr(jv, "mcp_enlace134", None, raising=False)
    monkeypatch.setattr(M, "mcp_enlace134", lambda: {"command": "nuevo.exe", "args": ["--mcp"]})
    jv.gy134_inicio()                                   # al actualizarse a otra carpeta, la dirección se corrige
    assert json.loads(p.read_text())["mcpServers"]["jarvis"]["command"] == "nuevo.exe"
    ask("no dejes que Antigravity te use")
    assert json.loads(p.read_text())["mcpServers"] == {"otro": {"command": "x"}}
    p.write_text("// roto {")
    M._gy_poner134()
    assert p.read_text() == "// roto {"                  # lo que no se entiende no se toca


def test_otra_ia_no_recibe_nombres(jv, monkeypatch):
    monkeypatch.setitem(jv.settings, "mcp_server_enabled", True)
    monkeypatch.setitem(jv.mcp_server_token, "value", "t" * 64)
    monkeypatch.setattr(jv, "telegram_run", lambda t: "Zutano sacó 2")
    monkeypatch.setattr(jv, "privacy_names_in", lambda s: "Zutano" in s)
    r = jv.app.test_client().post("/api/mcp", json={"tool": "jarvis_orden", "args": {"texto": "notas"}}, headers={"X-Jarvis-Token": "t" * 64})
    assert "Zutano" not in r.get_json()["text"] and "mírala en Jarvis" in r.get_json()["text"]


def test_el_exe_se_llama_a_si_mismo_y_contesta(jv, monkeypatch):
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    assert comprobar([sys.executable, os.path.join(raiz, "jarvis.py")]) == 0
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert jv.mcp_enlace134() == {"command": sys.executable, "args": ["--mcp"]}
