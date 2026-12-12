"""Pruebas de la 12.95: espacio, tesoro, holograma, sensores, música, concurso y datos reales."""
import datetime
import importlib
import json
import random
import time

import pytest

import estelar as ES


def _M():
    return importlib.import_module("nucleo.estelar95")


@pytest.fixture()
def env(jv, monkeypatch, tmp_path):
    M = _M()
    opened, emitted = [], []
    monkeypatch.setattr(jv, "open_window", lambda path, title: opened.append(path))
    monkeypatch.setattr(jv.socketio, "emit", lambda ev, data=None, *a, **k: emitted.append((ev, data)))
    monkeypatch.setitem(jv.state, "ai", "ok")
    monkeypatch.setattr(jv, "mobile_on", lambda: True)
    monkeypatch.setattr(jv, "CONFIG_DIR", str(tmp_path))
    M.tq95["h"] = None
    M.qq95["g"] = None
    yield {"M": M, "opened": opened, "emitted": emitted}
    M.tq95["h"] = None
    M.qq95["g"] = None
    M.sen_disconnect()


def _wait(cond, secs=3):
    end = time.time() + secs
    while time.time() < end and not cond():
        time.sleep(.03)
    return cond()


# ─────────────────────────────────────────────── lógica pura
def test_espacio_puro():
    assert ES.pi_digits(12) == "314159265358" and ES.e_digits(10) == "2718281828"
    assert 255 < ES.hohmann_days() < 262                                  # ~259 días a Marte
    assert 90 < ES.orbit_minutes(420, 27600) < 95                         # la EEI da una vuelta en ~93 min
    assert abs(ES.haversine(0, 0, 0, 1) - 111.19) < .1
    for d in range(0, 800, 50):                                           # Tierra–Marte: entre ~0,5 y ~2,5 UA
        au = ES.earth_mars_au(datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc) + datetime.timedelta(days=d))
        assert .5 < au < 2.53
    assert 3 < ES.light_minutes(.524) < 4.5 and 20 < ES.light_minutes(2.52) < 21.5
    w = ES.weight_on(60, "luna")
    assert abs(w["kg_tierra"] - 60 * 1.62 / 9.81) < 1e-9 and w["cuerpo"] == "la Luna"
    iss = ES.iss_parse({"latitude": 3.4, "longitude": -76, "altitude": 418.2, "velocity": 27580, "timestamp": 1})
    f = ES.iss_facts(iss)
    assert f["cali_a_la_vista"] and 15 < f["vueltas_dia"] < 16.5
    assert ES.iss_parse({"iss_position": {"latitude": "1.5", "longitude": "2"}, "timestamp": 5})["aprox"]
    assert ES.iss_parse({"nada": 1}) is None and ES.find_body("¿cuánto pesaría en Júpiter?") == "jupiter"


def test_tesoro_puro():
    probs = [{"problema": f"p{i}", "respuesta": float(i + 1), "texto": str(i + 1)} for i in range(4)]
    h = ES.new_hunt("fracciones", probs, ["biblioteca", "cancha"], teams=3)
    assert [ES.route(h, k)[0] for k in range(3)] == [0, 1, 2]              # cada equipo empieza en un lugar distinto
    assert h["estaciones"][0]["lugar"] == "biblioteca" and h["estaciones"][3]["lugar"] == "la tarjeta número 4"
    tok = {s["id"]: s["token"] for s in h["estaciones"]}
    r = ES.submit(h, 1, tok[0], "1")
    assert not r["ok"] and "cancha" in r["msg"]                            # el equipo 2 empieza en la tarjeta 2
    assert not ES.submit(h, 1, tok[1], "5")["ok"] and h["equipos"][1]["errores"] == 1
    r = ES.submit(h, 1, tok[1], "2,0")
    assert r["ok"] and "la tarjeta número 3" in r["msg"]
    for sid in (2, 3, 0):
        r = ES.submit(h, 1, tok[sid], str(sid + 1))
    assert r["fin"] and "1.º" in r["msg"] and ES.board(h)[0]["nombre"] == "Cóndores"
    assert not ES.submit(h, 0, "falso", "1")["ok"]
    raw = json.dumps([{"problema": "3·4+1", "respuesta": "13", "calculo": "3*4+1"},
                      {"problema": "mal", "respuesta": "10", "calculo": "3*4"}, {"problema": "sin número", "respuesta": "x"}])
    assert [p["problema"] for p in ES.parse_problems(raw, 5)] == ["3·4+1"]  # se descartan las que no cuadran
    assert ES.num("-7/2") == -3.5 and ES.num("1.200") == 1200 and ES.num("2,5") == 2.5 and ES.num("") is None


def test_concurso_puro():
    q = ES.verify_question({"pregunta": "¿7 × 8?", "opciones": ["54", "56", "64", "48"], "correcta": 0, "explicacion": "", "calculo": "7*8"})
    assert q["correcta"] == 1 and q["corregida"]
    assert ES.verify_question({"pregunta": "x", "opciones": ["1", "2", "3", "4"], "correcta": 0, "explicacion": "", "calculo": "9*9"}) is None
    qs = [{"pregunta": f"q{i}", "opciones": ["a", "b", "c", "d"], "correcta": 2, "explicacion": "porque sí"} for i in range(10)]
    g = ES.new_quiz("x", qs)
    assert ES.fifty(qs[0], random.Random(1)) and 2 not in ES.fifty(qs[0], random.Random(1))
    for i in range(6):
        assert ES.answer(g, 2)[0] == "bien" and ES.next_question(g)
    st, txt = ES.answer(g, 0)
    assert st == "fin_mal" and "2.000 puntos" in txt                      # pasó la 5.ª: esos 2.000 puntos ya no se pierden
    assert ES.guaranteed(6) == ES.LADDER[4]
    g2 = ES.new_quiz("x", qs)
    g2["publico_abierto"] = True
    assert ES.audience_vote(g2, "cel-12345678", 1)[0] and not ES.audience_vote(g2, "x", 1)[0]
    assert ES.audience_tally(g2) == [0, 1, 0, 0]
    assert ES.letter("la B") == 1 and ES.letter("respuesta c final") == 2 and ES.letter("Ana") is None


def test_sensores_y_datos_puro():
    assert ES.parse_line("temp:23") == {"temp": 23.0} and ES.parse_line("luz:120, temp:23,5") == {"luz": 120.0, "temp": 23.5}
    assert ES.parse_line("12.5") == {"valor": 12.5} and ES.parse_line("1 2 3") == {"v1": 1.0, "v2": 2.0, "v3": 3.0}
    assert ES.parse_line("hola mundo") == {} and ES.parse_line("") == {}
    assert ES.pick_port([("COM3", 0x0D28, "mbed"), ("COM4", 0x1234, "otro")]) == ("COM3", "micro:bit")
    assert ES.pick_port([("COM7", None, "USB Serial")]) == ("COM7", "USB Serial")
    assert ES.pick_port([])[0] is None and ES.pick_port([("A", None, ""), ("B", None, "")])[0] is None
    lin = [(x, 2 * x + 1 + (.1 if x % 2 else -.1)) for x in range(8)]
    f = ES.fits(lin)
    assert abs(f["lineal"]["coef"][0] - 2) < .05 and ES.best_fit(f, len(lin)) == "lineal"
    ex = [(x, 3 * 2 ** x) for x in range(6)]
    assert ES.best_fit(ES.fits(ex), 6) == "exponencial" and abs(ES.predict("exponencial", ES.fits(ex)["exponencial"]["coef"], 6) - 192) < 1
    qd = [(x, x * x - 2) for x in range(-3, 4)]
    assert ES.best_fit(ES.fits(qd), 7) == "cuadratica" and "exponencial" not in ES.fits(qd)
    assert ES.parse_points("1 2; 2 4,5\n3 9") == [(1, 2), (2, 4.5), (3, 9)]
    w = ES.weather_points({"daily": {"time": ["2026-12-01", "2026-12-02"], "temperature_2m_max": [29.5, None]}})
    assert w["puntos"] == [(1, 29.5)]
    t = ES.trm_points([{"valor": "4000", "vigenciadesde": "2026-12-02"}, {"valor": "3990", "vigenciadesde": "2026-12-01"}])
    assert t["puntos"] == [(1, 3990.0), (2, 4000.0)]
    assert ES.find_music("toca la música de π") == "pi" and ES.find_music("los números primos") == "primos"
    assert ES.find_solid("el holograma del dodecaedro") == "dodecaedro" and 36 < ES.trapezoid_side(60, 10, 35) < 44


# ─────────────────────────────────────────────── 1. espacio
def test_espacio_por_voz(jv, ask, env, monkeypatch):
    M = env["M"]
    fake = {"lat": 10.0, "lon": -70.0, "alt": 420.0, "vel": 27600.0, "t": 1}
    fake.update(ES.iss_facts(fake))
    monkeypatch.setattr(M, "es95_iss", lambda: fake)
    who, msg = ask("Jarvis, ¿dónde está la estación espacial?")
    assert env["opened"][-1] == "/espacio" and "27.600 km/h" in msg and "vueltas al día" in msg
    who, msg = ask("cuánto pesaría en Marte una persona de 45 kilos")
    assert "Marte" in msg and "167 newtons" in msg and "17,0 kg" in msg
    assert "259 días" in ask("cuánto dura un viaje a Marte")[1]
    assert "minutos" in ask("cuánto tarda un mensaje en llegar desde Marte")[1]


def test_espacio_paginas(jv, env, monkeypatch):
    M = env["M"]
    monkeypatch.setattr(M, "_es95_json", lambda url: {"latitude": 1, "longitude": 2, "altitude": 410, "velocity": 27500, "timestamp": 3})
    M._iss.update(data=None, t=0)
    c = jv.app.test_client()
    d = c.get("/espacio/iss").get_json()
    assert d["alt"] == 410 and "periodo_min" in d
    html = c.get("/espacio").get_data(as_text=True)
    assert "tierra.json" in html and "Hohmann" in html and c.get("/espacio", environ_base={"REMOTE_ADDR": "10.1.1.1"}).status_code == 403


# ─────────────────────────────────────────────── 2. tesoro
def test_tesoro_completo(jv, ask, env, monkeypatch):
    M = env["M"]
    probs = [{"problema": f"¿{i} + {i}?", "respuesta": str(2 * i), "calculo": f"{i}+{i}"} for i in range(1, 7)]
    monkeypatch.setattr(jv, "ai_chat", lambda msgs, **k: json.dumps(probs))
    who, msg = ask("prepara una búsqueda del tesoro de sumas con 4 estaciones y 2 equipos lugares: biblioteca, cancha, cafetería y patio")
    assert "4 estaciones y 2 equipos" in msg
    assert _wait(lambda: M.tq95["h"] is not None)
    h = M.tq95["h"]
    assert [s["lugar"] for s in h["estaciones"]] == ["biblioteca", "cancha", "cafetería", "patio"] and len(h["equipos"]) == 2
    assert _wait(lambda: "/tesoro" in env["opened"])
    html = jv.app.test_client().get("/tesoro/tarjetas").get_data(as_text=True)
    assert html.count("data:image/png;base64,") == 4 and "Esconder en: <b>cancha</b>" in html and "Respuestas" in html
    mc = jv.mobile_app.test_client()
    s0 = h["estaciones"][0]
    assert "¿1 + 1?" in mc.get(f"/tq/{h['code']}/{s0['token']}").get_data(as_text=True)
    assert mc.get(f"/tq/{h['code']}/otro").status_code == 404
    r = mc.post(f"/tq/{h['code']}/{s0['token']}/responder", json={"equipo": 0, "respuesta": "2"}).get_json()
    assert r["ok"] and "cancha" in r["msg"]
    st = jv.app.test_client().get("/tesoro/estado").get_json()
    assert st["tabla"][0]["nombre"] == "Águilas" and st["tabla"][0]["hechas"] == 1
    who, msg = ask("termina la búsqueda del tesoro")
    assert "1.º Águilas" in msg and M.tq95["h"] is None


# ─────────────────────────────────────────────── 3. holograma
def test_holograma(jv, ask, env):
    who, msg = ask("muéstrales el holograma del dodecaedro")
    assert env["opened"][-1] == "/holograma?solido=dodecaedro" and "pirámide" in msg
    n = len(env["opened"])
    ask("plantilla de la pirámide holográfica")
    assert len(env["opened"]) == n                                        # la plantilla va al navegador (para imprimir)
    c = jv.app.test_client()
    html = c.get("/holograma?solido=toro").get_data(as_text=True)
    assert '"toro"' in html and "data:image/png;base64," in html
    assert "lado inclinado" in c.get("/holograma/plantilla").get_data(as_text=True)
    assert '"cubo"' in jv.mobile_app.test_client().get("/holo?solido=nada").get_data(as_text=True)


# ─────────────────────────────────────────────── 4. sensores
def test_sensores_con_placa_simulada(jv, ask, env, monkeypatch):
    M = env["M"]
    import serial
    lines = [b"temp:23\r\n", b"basura\r\n", b"temp:24,luz:80\r\n", b"25.5\r\n"]

    class FakeSerial:
        def __init__(self, port, baud, timeout=1):
            self.n = 0

        def readline(self):
            if self.n < len(lines):
                self.n += 1
                return lines[self.n - 1]
            time.sleep(.05)
            return b""

        def close(self):
            pass
    monkeypatch.setattr(serial, "Serial", FakeSerial)
    monkeypatch.setattr(M, "_sen_ports", lambda: [("COM5", 0x0D28, "BBC micro:bit")])
    who, msg = ask("conecta el micro:bit")
    assert "micro:bit en COM5" in msg and env["opened"][-1] == "/sensores"
    assert _wait(lambda: M.sen95["seq"] >= 3)
    d = jv.app.test_client().get("/sensores/datos?desde=0").get_json()
    assert [x["v"] for x in d["datos"]] == [{"temp": 23.0}, {"temp": 24.0, "luz": 80.0}, {"valor": 25.5}] and d["placa"] == "micro:bit"
    ask("desconecta la placa")
    assert _wait(lambda: not M.sen95["on"])
    monkeypatch.setattr(M, "_sen_ports", lambda: [])
    who, msg = ask("conecta el arduino")
    assert "no veo ninguna placa" in msg and env["opened"][-1] == "/sensores?codigo=1"
    html = jv.app.test_client().get("/sensores?codigo=1").get_data(as_text=True)
    assert "serial.writeValue" in html and "Serial.begin(115200)" in html


# ─────────────────────────────────────────────── 5. música
def test_musica(jv, ask, env):
    who, msg = ask("toca la música de pi")
    assert env["opened"][-1] == "/musica?modo=pi" and "dígito" in msg
    ask("las proporciones de Pitágoras en la música")
    assert env["opened"][-1] == "/musica?modo=pitagoras"
    n = len(env["opened"])
    ask("pon la música de Shakira")
    assert len(env["opened"]) == n
    html = jv.app.test_client().get("/musica?modo=fibonacci").get_data(as_text=True)
    assert "31415926535" in html and '"fibonacci"' in html and "Quinta" in html


# ─────────────────────────────────────────────── 6. concurso
def test_concurso(jv, ask, env, monkeypatch):
    M = env["M"]
    qs = [{"pregunta": f"¿{i} × 2?", "opciones": [str(2 * i), str(2 * i + 1), str(2 * i + 2), str(2 * i + 3)], "correcta": 0,
           "explicacion": f"{i} por 2 es {2 * i}.", "calculo": f"{i}*2"} for i in range(1, 11)]
    calls = iter([json.dumps({"preguntas": qs}), "Piensen en sumar el número dos veces."])
    monkeypatch.setattr(jv, "ai_chat", lambda msgs, **k: next(calls))
    who, msg = ask("juguemos quién quiere ser matemático de multiplicación")
    assert "Bienvenidos" in msg
    assert _wait(lambda: M.qq95["g"] is not None) and _wait(lambda: "/concurso" in env["opened"])
    who, msg = ask("cincuenta cincuenta")
    assert "quedan" in msg and len(M.qq95["g"]["ocultas"]) == 2 and 0 not in M.qq95["g"]["ocultas"]
    assert "ya se usó" in ask("cincuenta cincuenta")[1]
    who, msg = ask("llama a Jarvis")
    assert "sumar el número dos veces" in msg
    who, msg = ask("pregunta al público")
    g = M.qq95["g"]
    assert g["publico_abierto"]
    mc = jv.mobile_app.test_client()
    assert mc.get(f"/qq/{g['code']}/estado").get_json()["abierto"]
    assert mc.post(f"/qq/{g['code']}/votar", json={"dev": "cel-aaaa1111", "voto": 0}).get_json()["ok"]
    who, msg = ask("la A")
    assert "Correcto" in msg and "1 por 2 es 2" in msg and g["estado"] == "bien"
    ask("siguiente")
    assert g["i"] == 1 and g["estado"] == "pregunta"
    who, msg = ask("respuesta c final")
    assert "No era esa" in msg and g["estado"] == "fin_mal"
    st = jv.app.test_client().get("/concurso/estado").get_json()
    assert st["correcta"] == 0 and st["elegida"] == 2
    ask("termina el concurso")
    assert M.qq95["g"] is None


# ─────────────────────────────────────────────── 7. datos reales
def test_datos_reales(jv, ask, env, monkeypatch):
    M = env["M"]
    ask("abre el laboratorio de datos con la temperatura de Cali")
    assert env["opened"][-1] == "/datos-reales?fuente=clima"
    ask("ajusta estos datos: 1 2; 2 4; 3 6")
    assert env["opened"][-1].startswith("/datos-reales?fuente=propios&datos=1+2")
    monkeypatch.setattr(M, "_es95_json", lambda url: {"daily": {"time": ["2026-12-01", "2026-12-02", "2026-12-03"],
                                                                 "temperature_2m_max": [29.1, 30.2, 28.7]}})
    c = jv.app.test_client()
    s = c.get("/datos-reales/serie?fuente=clima").get_json()
    assert s["puntos"] == [[1, 29.1], [2, 30.2], [3, 28.7]] and "Cali" in s["titulo"]
    r = c.post("/datos-reales/ajustar", json={"texto": "1 3\n2 5\n3 7\n4 9"}).get_json()
    assert r["mejor"] == "lineal" and r["ajustes"]["lineal"]["texto"] == "y = 2x + 1"
    assert "propios" in c.get("/datos-reales?fuente=propios&datos=1+2").get_data(as_text=True)
