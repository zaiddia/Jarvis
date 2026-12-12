"""Pruebas de la 12.94: funciones que suenan, Tomás, entrevistas, debate y fractales."""
import importlib
import json
import random
import time

import pytest

import maravillas as MV


def _M():
    return importlib.import_module("nucleo.maravillas94")


@pytest.fixture()
def env(jv, monkeypatch):
    M = _M()
    opened, said, emitted = [], [], []
    monkeypatch.setattr(jv, "open_window", lambda path, title: opened.append(path))
    monkeypatch.setattr(jv, "speak", lambda text, *a, **k: said.append((text, k.get("voice"))))
    monkeypatch.setattr(jv.socketio, "emit", lambda ev, data=None, *a, **k: emitted.append((ev, data)))
    monkeypatch.setitem(jv.state, "ai", "ok")
    monkeypatch.setattr(jv, "push_chat", lambda *a, **k: None)
    M.rol_end(say=False)
    M.db94["d"] = None
    M.fr94["seen"] = 0.0
    yield {"M": M, "opened": opened, "said": said, "emitted": emitted}
    M.rol_end(say=False)
    M.db94["d"] = None


# ─────────────────────────────────────────────── lógica pura
def test_logica_pura():
    r = MV.game_round(random.Random(3))
    assert r["secreta"] in r["opciones"] and len(set(r["opciones"])) == 4
    assert MV.find_misconception("la suma de fracciones") == "fracciones"
    assert MV.find_misconception("comparar números negativos") == "negativos"
    assert MV.find_misconception("trigonometría") is None
    assert MV.tomas_parse("Mmm… ¿y eso por qué? [AVANCE:1]") == ("Mmm… ¿y eso por qué?", 1)
    assert MV.tomas_parse("¡Ahhh, ya entendí! [ENTENDIDO]")[1] == 3
    assert MV.find_figure("una entrevista a Hipatia de Alejandría") == "hipatia"
    assert MV.find_figure("hablar con Ada Lovelace") == "lovelace" and MV.find_figure("nada que ver") is None
    assert MV.find_fractal("el triángulo de Sierpinski") == "sierpinski" and MV.find_fractal("copo de nieve") == "koch"
    k = MV.koch_stats(3)
    assert k["lados"] == 192 and abs(k["perimetro"] - 3 * (4 / 3) ** 3) < 1e-9 and abs(MV.koch_stats(60)["area"] - 1.6) < 1e-9
    for f in MV.FIGURES.values():                                 # cada personaje con voz y datos
        assert f["voz"].startswith("es-") and len(f["datos"]) > 80
    for m in MV.MISCONCEPTIONS.values():
        assert all(m[k] for k in ("tema", "cree", "abre", "clave"))
    custom = MV.parse_custom('Aquí va: {"tema": "límites", "cree": "que el límite es el valor en el punto", "abre": "El límite es f(a).", "clave": "x"}')
    assert custom["tema"] == "límites" and MV.parse_custom("nada") is None


def test_debate_puro():
    d = MV.new_debate("El cero es par")
    assert MV.vote(d, "antes", "cel-aaaa1111", "si")[0] and MV.vote(d, "antes", "cel-bbbb2222", "no")[0]
    assert not MV.vote(d, "despues", "cel-aaaa1111", "no")[0]                 # aún no abre la segunda
    assert not MV.vote(d, "antes", "x", "si")[0] and not MV.vote(d, "antes", "cel-cccc3333", "talvez")[0]
    d["fase"] = "despues"
    MV.vote(d, "despues", "cel-aaaa1111", "si")
    MV.vote(d, "despues", "cel-bbbb2222", "si")
    MV.vote(d, "despues", "cel-dddd4444", "nose")
    assert MV.tally(d, "despues") == {"si": 2, "no": 0, "nose": 1}
    assert MV.changes(d) == {"ambas": 2, "cambiaron": 1, "detalle": {"no>si": 1}}
    assert "1 de 2 cambió de opinión" in MV.results_text(d)
    g = MV.parse_debate(json.dumps({"turnos": [{"lado": "favor", "texto": "Sí."}, {"lado": "contra", "texto": "No."},
                                               {"lado": "otro", "texto": "x"}], "tiene_respuesta": True, "cierre": "Es par."}))
    assert len(g["turnos"]) == 2 and g["cierre"] == "Es par." and MV.parse_debate("{}") is None


# ─────────────────────────────────────────────── 1. funciones que suenan
def test_escuchar_funciones(jv, ask, env):
    ask("escucha la parábola")
    assert env["opened"][-1] == "/graficadora?f=x%5E2&modo=sonar"
    ask("haz sonar y = 2x² − 3")
    assert "modo=sonar" in env["opened"][-1] and "f=2%2Ax%5E2-3" in env["opened"][-1]
    who, msg = ask("juguemos a qué función suena")
    assert env["opened"][-1] == "/graficadora?modo=juego" and "clic" in msg
    n = len(env["opened"])
    for p in ("escucha música de los ochenta", "escucha el texto", "escucha el correo de Ana", "haz sonar la alarma"):
        ask(p)
    assert len(env["opened"]) == n                                 # no son funciones
    ask("cómo suena sen x")
    assert "f=sin%28x%29" in env["opened"][-1]


def test_graficadora_trae_el_juego(jv):
    html = jv.app.test_client().get("/graficadora?modo=juego").get_data(as_text=True)
    assert "¿Qué función suena?" in html and '"juego"' in html and "sqrt(x)" in html and "AudioContext" in html


# ─────────────────────────────────────────────── 2. Tomás
def test_tomas_aprende(jv, ask, env, monkeypatch):
    M = env["M"]
    answers = iter(["Mmm, ¿y por qué tienen que ser iguales los pedazos? [AVANCE:1]",
                    "¡Ahhh! Si los pedazos son distintos no se pueden sumar así: 1/2 + 1/3 = 5/6. [ENTENDIDO]"])
    seen = []
    monkeypatch.setattr(jv, "ai_chat", lambda msgs, **k: seen.append(msgs) or next(answers))
    who, msg = ask("Jarvis, activa el estudiante virtual sobre suma de fracciones")
    assert "Tomás" in msg and M.rol94["on"] and M.rol94["key"] == "fracciones"
    assert env["said"][-1][0].startswith("Profe, ya entendí las fracciones") and env["said"][-1][1] == "es-MX-JorgeNeural"
    ask("Tomás, fíjate: dos quintos es menos que un medio")
    assert M.rol94["progress"] == 1 and "pedazos" in env["said"][-1][0] and "[AVANCE" not in env["said"][-1][0]
    assert seen[0][0]["role"] == "system" and "1/2 + 1/3 = 2/5" in seen[0][0]["content"] and seen[0][1]["role"] == "user"
    who, msg = ask("hay que partir todo en sextos para sumar")
    assert "Lo lograron" in msg and not M.rol94["on"]


def test_tomas_deja_pasar_ordenes_y_se_despide(jv, ask, env, monkeypatch):
    M = env["M"]
    monkeypatch.setattr(jv, "ai_chat", lambda msgs, **k: "No sé, profe. [AVANCE:0]")
    ask("trae a Tomás para negativos")
    assert M.rol94["on"] and M.rol94["key"] == "negativos"
    n = M.rol94["turns"]
    ask("sube el volumen")                                         # una orden corta de Jarvis no se la dicen a Tomás
    assert M.rol94["turns"] == n
    who, msg = ask("termina con Tomás")
    assert "Se fue Tomás" in msg and not M.rol94["on"]


def test_tomas_sin_ia(jv, ask, env, monkeypatch):
    monkeypatch.setitem(jv.state, "ai", "off")
    who, msg = ask("activa el estudiante virtual")
    assert "IA conectada" in msg and not env["M"].rol94["on"]


# ─────────────────────────────────────────────── 3. entrevistas
def test_entrevista(jv, ask, env, monkeypatch):
    M = env["M"]
    monkeypatch.setattr(jv, "ai_chat", lambda msgs, **k: "Hola, soy Hipatia; enseñé en Alejandría.")
    who, msg = ask("Jarvis, entrevista a Hipatia")
    assert M.rol94["on"] and M.rol94["kind"] == "historia" and "recreación" in msg
    assert env["said"][-1] == ("Hola, soy Hipatia; enseñé en Alejandría.", "es-ES-ElviraNeural")
    assert "Teón" in M.rol94["system"] and "No inventes" in M.rol94["system"] and M.rol94["turns"] == 0
    ask("¿qué te gustaba enseñar?")
    assert M.rol94["turns"] == 1
    who, msg = ask("gracias Hipatia")
    assert "Terminamos la entrevista" in msg and not M.rol94["on"]
    who, msg = ask("qué matemáticos puedo entrevistar")
    assert "Ramanujan" in msg and "Garavito" in msg


# ─────────────────────────────────────────────── 4. debate
def test_debate_completo(jv, ask, env, monkeypatch):
    M = env["M"]
    script = {"turnos": [{"lado": "favor", "texto": "Entre 0,999… y 1 no cabe ningún número."},
                         {"lado": "contra", "texto": "Pero siempre le falta un poquito."}],
              "tiene_respuesta": True, "cierre": "Son el mismo número: 1/3 = 0,333…, y por 3 da 0,999… = 1."}
    monkeypatch.setattr(jv, "ai_chat", lambda msgs, **k: "```json\n" + json.dumps(script) + "\n```")
    monkeypatch.setattr(jv, "mobile_on", lambda: True)
    who, msg = ask("haz un debate sobre si 0,999… es igual a 1")
    assert env["opened"][-1] == "/debate" and "Ada" in msg and "celular" in msg
    for _ in range(50):
        if M.db94["d"]["guion"]:
            break
        time.sleep(.05)
    d = M.db94["d"]
    assert d["afirmacion"].startswith("0,999") and d["guion"]["cierre"].startswith("Son el mismo")
    mc = jv.mobile_app.test_client()
    assert "0,999" in mc.get(f"/db/{d['code']}").get_data(as_text=True)
    assert mc.get("/db/otro-codigo").status_code == 404
    assert mc.post(f"/db/{d['code']}/votar", json={"fase": "antes", "dev": "cel-aaaa1111", "voto": "no"}).get_json()["ok"]
    ask("empieza el debate")
    assert [s[1] for s in env["said"][-2:]] == ["es-CO-SalomeNeural", "es-MX-JorgeNeural"]
    for _ in range(80):
        if d["fase"] == "despues":
            break
        time.sleep(.05)
    assert d["fase"] == "despues"
    assert mc.post(f"/db/{d['code']}/votar", json={"fase": "despues", "dev": "cel-aaaa1111", "voto": "si"}).get_json()["ok"]
    who, msg = ask("resultados")
    assert "1 de 1 cambió de opinión" in msg and "Son el mismo número" in msg and d["fase"] == "fin"
    st = jv.app.test_client().get("/debate/estado").get_json()
    assert st["fase"] == "fin" and st["cierre"] and st["turnos"][0]["quien"] == "Ada"
    ask("termina el debate")
    assert M.db94["d"] is None


# ─────────────────────────────────────────────── 5. fractales
def test_fractales(jv, ask, env):
    M = env["M"]
    who, msg = ask("muéstrales los fractales")
    assert env["opened"][-1] == "/fractales?modo=mandelbrot" and "z por z más c" in msg
    ask("acércate")
    assert ("fr94", {"op": "zoom_in", "mode": "mandelbrot"}) in env["emitted"]
    ask("cambia a sierpinski")
    assert M.fr94["mode"] == "sierpinski" and ("fr94", {"op": "mode", "mode": "sierpinski"}) in env["emitted"]
    ask("el copo de koch")
    assert env["opened"][-1] == "/fractales?modo=koch"
    M.fr94["seen"] = 0.0
    n = len(env["emitted"])
    ask("acércate")                                                # sin la página abierta, «acércate» no es para los fractales
    assert not any(e[0] == "fr94" for e in env["emitted"][n:])


def test_paginas(jv, env):
    c = jv.app.test_client()
    html = c.get("/fractales?modo=julia").get_data(as_text=True)
    assert "webgl" in html and '"julia"' in html and "fr94_alive" in html and "cdn" not in html.lower()
    assert c.get("/fractales", environ_base={"REMOTE_ADDR": "10.0.0.9"}).status_code == 403
    assert "Debate entre dos IA" in c.get("/debate").get_data(as_text=True)
    assert c.get("/debate/estado").get_json() == {"on": False}
    assert c.get("/debate-qr.png").status_code == 404
