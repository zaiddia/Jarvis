"""Pruebas de la 12.101: modo cine, proyectar en la tele, sonidos, oficios de la casa y ajedrez por voz."""
import datetime
import importlib
import os
import sys
import time
import types

import pytest

import ajedrez as AJ
import velada as VL


def _wait(cond, secs=8):
    end = time.time() + secs
    while time.time() < end and not cond():
        time.sleep(.03)
    return cond()


def _perft(p, d):
    if d == 0:
        return 1
    n = 0
    for m in p.legal():
        p.push(m, record=False)
        n += _perft(p, d - 1)
        p.pop(record=False)
    return n


# ─────────────────────────────────────────────── ajedrez: reglas y motor
def test_reglas_perft():
    assert [_perft(AJ.Position(), d) for d in (1, 2, 3)] == [20, 400, 8902]
    kiwi = "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"     # enroques, al paso, clavadas
    assert [_perft(AJ.Position(kiwi), d) for d in (1, 2)] == [48, 2039]
    assert _perft(AJ.Position("8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1"), 3) == 2812
    assert _perft(AJ.Position("r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1"), 2) == 264
    p = AJ.Position()
    p.push(AJ.parse_uci("e2e4", p))
    assert p.fen() == "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1"
    p.pop()
    assert p.fen() == AJ.START


def test_finales():
    p = AJ.Position()
    for u in ("f2f3", "e7e5", "g2g4", "d8h4"):                    # mate del loco
        p.push(AJ.parse_uci(u, p))
    assert p.result() == "mate"
    assert AJ.Position("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1").result() == "ahogado"
    assert AJ.Position("8/8/4k3/8/8/3NK3/8/8 w - - 0 1").result() == "material"
    q = AJ.Position()
    for _ in range(2):
        for u in ("g1f3", "g8f6", "f3g1", "f6g8"):
            q.push(AJ.parse_uci(u, q))
    assert q.result() == "repeticion"


def test_motor_juega_bien():
    mate = AJ.Position("6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1")
    assert AJ.uci(AJ.best_move(mate, "intermedio")) == "a1a8"
    hang = AJ.Position("rnb1kbnr/pppp1ppp/8/4p3/4P2q/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3")
    assert AJ.uci(AJ.best_move(hang, "intermedio")) == "f3h4"           # se come la dama regalada
    t = time.time()
    AJ.best_move(AJ.Position(), "principiante")
    assert time.time() - t < 2


@pytest.mark.parametrize("frase,uci", [
    ("e4", "e2e4"), ("e cuatro", "e2e4"), ("peón a e4", "e2e4"), ("caballo a efe tres", "g1f3"), ("de e2 a e4", "e2e4"),
    ("f3", "f2f3"), ("caballo a c3", "b1c3"),
])
def test_jugadas_en_espanol(jv, frase, uci):
    m, err = AJ.parse_move(jv.normalize(frase), AJ.Position())
    assert m and AJ.uci(m) == uci, err


def test_jugadas_especiales(jv):
    n = jv.normalize
    p = AJ.Position("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
    assert AJ.uci(AJ.parse_move(n("enroque corto"), p)[0]) == "e1g1" and AJ.uci(AJ.parse_move(n("enroque largo"), p)[0]) == "e1c1"
    assert AJ.say_move(p, AJ.parse_move(n("enroque corto"), p)[0]) == "enroque corto"
    two = AJ.Position("4k3/8/8/8/8/2N3N1/8/4K3 w - - 0 1")
    m, err = AJ.parse_move(n("caballo a e4"), two)
    assert m is None and "c3" in err and "g3" in err
    assert AJ.uci(AJ.parse_move(n("caballo de la g a e4"), two)[0]) == "g3e4"
    assert AJ.say_move(two, (AJ.sq("c3"), AJ.sq("e4"), "")) == "caballo de la c a e4"
    promo = AJ.Position("8/4P3/8/8/8/8/k7/4K3 w - - 0 1")
    assert AJ.uci(AJ.parse_move(n("peón a e8"), promo)[0]) == "e7e8q"
    assert AJ.uci(AJ.parse_move(n("e8 corona en caballo"), promo)[0]) == "e7e8n"
    ep = AJ.Position("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1")
    assert AJ.say_move(ep, AJ.parse_move(n("peón come en d6"), ep)[0]) == "peón de la e come en d6"
    assert AJ.parse_move(n("alfil a c4"), AJ.Position())[1].startswith("Esa jugada no se puede")
    chk = AJ.Position("4k3/8/8/8/8/8/8/R3K3 w - - 0 1")
    assert AJ.say_move(chk, (AJ.sq("a1"), AJ.sq("a8"), "")) == "torre a a8, jaque"


def test_analisis_encuentra_el_error():
    p = AJ.Position()
    moves = []
    for u in ("e2e4", "e7e5", "d1h5", "b8c6", "h5e5"):                # la dama se lanza y la come el caballo
        m = AJ.parse_uci(u, p)
        moves.append(m)
        p.push(m)
    bad = AJ.analyze(moves, "w")
    assert bad and bad[0]["n"] == 3 and "dama come en e5" in bad[0]["jugo"]
    assert "perdió la dama" in AJ.review_text(bad)
    assert AJ.review_text([]).startswith("Jugó muy bien")


# ─────────────────────────────────────────────── ajedrez: partida por voz y por la ventana
@pytest.fixture()
def chess(jv, monkeypatch):
    M = importlib.import_module("nucleo.ajedrez101")
    opened = []
    monkeypatch.setattr(jv, "open_window", lambda path, title="": opened.append(path))
    M.ch101.update(pos=None, on=False, thinking=False)
    yield {"M": M, "opened": opened}
    M.ch101.update(pos=None, on=False)


def test_partida_por_voz(jv, ask, chess):
    M = chess["M"]
    rec = jv._rec
    who, msg = ask("Jarvis, juguemos ajedrez nivel principiante")
    assert "nivel principiante" in msg and chess["opened"] == ["/ajedrez"] and M.ch101["on"]
    rec.clear()
    ask("e cuatro")
    assert _wait(lambda: any(r.startswith("Juego ") for r, _ in rec.replies))
    assert M.ch101["pos"].moves[0] == (AJ.sq("e2"), AJ.sq("e4"), "") and len(M.ch101["pos"].moves) == 2
    who, msg = ask("¿cómo voy?")
    assert "parejos" in msg
    who, msg = ask("alfil a h6")
    assert "no se puede" in msg or "Esa jugada" in msg
    who, msg = ask("retrocede la jugada")
    assert "retrocedí" in msg and M.ch101["pos"].moves == []
    who, msg = ask("me rindo")
    assert "terminamos" in msg.lower() and not M.ch101["on"]
    rec.clear()
    ask("¿dónde me equivoqué?")
    assert _wait(lambda: any("Jugó muy bien" in r or "errores" in r for r, _ in rec.replies))


def test_partida_por_la_ventana(jv, chess):
    M = chess["M"]
    c = jv.app.test_client()
    assert c.get("/ajedrez").status_code == 200 and c.get("/ajedrez/estado").get_json() == {"activa": False, "tablero": None}
    r = c.post("/ajedrez/nueva", json={"nivel": "principiante", "color": "b"}).get_json()
    assert "negras" in r["msg"]
    assert _wait(lambda: len(M.ch101["pos"].moves) == 1)                  # con negras, Jarvis empieza
    st = c.get("/ajedrez/estado").get_json()
    assert st["usuario"] == "b" and st["turno"] == "b" and len(st["legales"]) == 20 and len(st["tablero"]) == 64
    mv = st["legales"][0]
    assert c.post("/ajedrez/jugar", json={"uci": mv}).get_json()["ok"]
    assert _wait(lambda: len(M.ch101["pos"].moves) == 3)
    assert c.post("/ajedrez/jugar", json={"uci": "a1a8"}).get_json()["ok"] is False
    assert c.get("/ajedrez/estado", environ_base={"REMOTE_ADDR": "10.1.1.1"}).status_code == 403
    assert c.post("/ajedrez/accion", json={"op": "retroceder"}).get_json()["ok"] and len(M.ch101["pos"].moves) == 1


def test_mate_del_usuario(jv, ask, chess):
    M = chess["M"]
    ask("juguemos ajedrez")
    M.ch101["pos"] = AJ.Position("6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1")
    who, msg = ask("torre a a8")
    assert "Ganó usted" in msg and not M.ch101["on"]


# ─────────────────────────────────────────────── modo cine y proyectar
@pytest.fixture()
def tvfake(jv, monkeypatch):
    calls = []
    monkeypatch.setattr(jv, "tv99_cfg", lambda: {"ip": "192.168.1.40", "nombre": "[TV] Samsung Sala"})
    monkeypatch.setattr(jv, "tv99_power_on", lambda wait=20.0: calls.append("prender") or "Listo, prendí la tele.")
    monkeypatch.setattr(jv, "tv99_power_off", lambda: calls.append("apagar") or "Listo, apagué la tele.")
    monkeypatch.setattr(jv, "tv99_info", lambda ip, timeout=2.0: None)
    monkeypatch.setattr(jv, "_tv99_do", lambda op, arg: calls.append((op, arg)) or f"Abrí {arg} en la tele.")
    monkeypatch.setitem(jv.settings, "cine_wait", 0)
    return calls


def test_modo_cine(jv, ask, tvfake, monkeypatch):
    M = importlib.import_module("nucleo.velada101")
    M.cine101.update(on=False, busy=False)
    monkeypatch.setitem(jv.dnd, "until", 0.0)
    flushed = []
    monkeypatch.setattr(jv, "dnd_flush", lambda intro=None: flushed.append(intro) or True)
    rec = jv._rec
    ask("Jarvis, modo cine en Disney plus")
    assert _wait(lambda: any("modo cine" in r for r, _ in rec.replies))
    assert tvfake[:2] == ["prender", ("app", "disney plus")] and jv.dnd["until"] > time.time() + 3 * 3600
    assert jv.dnd_reason() == "no molestar"
    rec.clear()
    ask("se acabó la película")
    assert _wait(lambda: any("salí del modo cine" in r for r, _ in rec.replies))
    assert "apagar" in tvfake and jv.dnd["until"] == 0.0 and flushed == ["Mientras veía la película"]


def test_proyectar(jv, ask, tvfake, monkeypatch):
    M = importlib.import_module("nucleo.velada101")
    started, popen = [], []
    monkeypatch.setattr(jv, "IS_WIN", True)
    monkeypatch.setattr(M.os, "startfile", lambda p: started.append(p), raising=False)
    monkeypatch.setattr(M.subprocess, "Popen", lambda args, **k: popen.append(args))
    rec = jv._rec
    ask("proyecta mi pantalla en la tele")
    assert _wait(lambda: any("Transmitir" in r for r, _ in rec.replies))
    assert started == ["ms-settings-connectabledevices:devicediscovery"] and "prender" in tvfake
    ask("pon la pantalla extendida")
    ask("deja de proyectar")
    assert [a[-1] for a in popen] == ["/extend", "/internal"] and popen[0][0].endswith("DisplaySwitch.exe")


# ─────────────────────────────────────────────── sonidos
def test_sonidos_puros(jv):
    import numpy as np
    for kind in VL.SOUND_NAMES:
        x = VL.synth(kind, 6, 8000)
        assert x.dtype == np.float32 and len(x) == 48000 and 0.55 < float(np.abs(x).max()) <= 0.61
        steps = np.abs(np.diff(x))
        assert abs(float(x[-1] - x[0])) <= float(steps.max()) + 1e-6       # el bucle empalma sin salto
    w = VL.wav_bytes(VL.synth("rosa", 1, 8000), 8000)
    assert w[:4] == b"RIFF" and w[8:12] == b"WAVE" and len(w) == 44 + 16000
    n = jv.normalize
    assert VL.snd_parse(n("pon lluvia por 30 minutos")) == ("sonar", {"tipo": "lluvia", "minutos": 30, "tele": False})
    assert VL.snd_parse(n("ponme sonidos para dormir"))[1]["minutos"] == 45 and VL.snd_parse(n("ruido blanco"))[1]["tipo"] == "blanco"
    assert VL.snd_parse(n("pon música de Niche")) is None


class _FakeStream:
    made = []

    def __init__(self, samplerate, channels, dtype, callback, finished_callback, blocksize):
        self.cb, self.fin, self.started, self.closed = callback, finished_callback, False, False
        _FakeStream.made.append(self)

    def start(self):
        self.started = True

    def stop(self):
        pass

    def close(self):
        self.closed = True
        self.fin()


def test_sonidos_suenan(jv, ask, monkeypatch):
    import numpy as np
    M = importlib.import_module("nucleo.velada101")

    class Stop(Exception):
        pass
    fake_sd = types.SimpleNamespace(OutputStream=_FakeStream, CallbackStop=Stop)
    monkeypatch.setitem(sys.modules, "sounddevice", fake_sd)
    _FakeStream.made.clear()
    M.snd101.update(stream=None, buf=None, vol=0.5)
    rec = jv._rec
    ask("pon lluvia por 30 minutos")
    assert _wait(lambda: any("lluvia por 30 minutos" in r for r, _ in rec.replies))
    st = _FakeStream.made[-1]
    assert st.started and M.snd101["kind"] == "lluvia" and M.snd101["until"] > time.time() + 29 * 60
    out = np.zeros((2048, 1), np.float32)
    for _ in range(30):                                                   # entra suave
        st.cb(out, 2048, None, None)
    assert M.snd101["gain"] == 1.0 and np.abs(out).max() > 0.05
    jv.state["mode"] = "speaking"
    st.cb(out, 2048, None, None)
    loud = float(np.abs(out).max())
    jv.state["mode"] = "idle"
    st.cb(out, 2048, None, None)
    assert loud < float(np.abs(out).max())                                 # cuando Jarvis habla, baja
    ask("baja el sonido")
    assert abs(M.snd101["vol"] - 0.35) < 1e-9
    M.snd101["until"] = time.time() - 1                                    # se acabó el tiempo: se apaga suave
    with pytest.raises(Stop):
        for _ in range(200):
            st.cb(out, 2048, None, None)
    st.close()
    assert M.snd101["stream"] is None
    assert M.velada101_voice("quita el sonido", "quita el sonido") is False   # sin sonido: es el volumen del PC


def test_sonido_en_la_tele(jv, monkeypatch, tmp_path):
    M = importlib.import_module("nucleo.velada101")
    T = importlib.import_module("nucleo.tele99")
    shown = []
    monkeypatch.setattr(jv, "CONFIG_DIR", str(tmp_path))
    monkeypatch.setattr(jv, "tv99_show", lambda fid: shown.append(fid))
    real = VL.synth
    monkeypatch.setattr(M.VL, "synth", lambda kind, seconds=60, sr=22050, seed=7: real(kind, 2, 8000))
    T.tv99["media"] = []
    jv.snd101_to_tv("mar")
    item = T.tv99["media"][-1]
    assert shown == [item["id"]] and item["mime"] == "audio/wav" and item["nombre"] == "Sonido de olas del mar.wav"
    assert os.path.getsize(item["ruta"]) == 44 + 2 * 16000 * 10
    T.tv99["media"] = []


# ─────────────────────────────────────────────── oficios
def test_oficios_puros():
    c = {"nombre": "lavar la loza", "personas": ["Sofía", "Juan", "Ana"], "frecuencia": "dia", "desfase": 0}
    d0 = datetime.date(2026, 12, 15)
    seq = [VL.whose_turn(c, d0 + datetime.timedelta(days=i)) for i in range(4)]
    assert len(set(seq[:3])) == 3 and seq[3] == seq[0]
    VL.set_turn(c, "juan", d0)
    assert VL.whose_turn(c, d0) == "Juan" and VL.whose_turn(c, d0 + datetime.timedelta(days=1)) == "Ana"
    w = {"nombre": "barrer", "personas": ["Sofía", "Juan"], "frecuencia": "semana", "desfase": 0}
    mon = datetime.date(2026, 12, 14)
    assert VL.whose_turn(w, mon) == VL.whose_turn(w, mon + datetime.timedelta(days=6)) != VL.whose_turn(w, mon + datetime.timedelta(days=7))
    assert VL.find_chore([c, w], "lavo la loza") is c and VL.find_chore([c, w], "la escoba barrer") is w
    assert VL.names_from("para Sofía, Juan y Ana María", "sofia juan y ana maria") == ["Sofía", "Juan", "Ana María"]


def test_oficios_por_voz(jv, ask, monkeypatch, tmp_path):
    M = importlib.import_module("nucleo.velada101")
    opened, notes = [], []
    monkeypatch.setattr(jv, "CONFIG_DIR", str(tmp_path))
    monkeypatch.setattr(jv, "open_window", lambda path, title="": opened.append(path))
    monkeypatch.setattr(jv, "notify", lambda text, origin="": notes.append(text))
    who, msg = ask("agrega el oficio lavar la loza para Sofía, Juan y Ana cada día")
    assert "por turnos entre Sofía, Juan y Ana" in msg and "Hoy le toca a" in msg
    ask("sacar la basura se turnan Sofía y Juan")
    who, msg = ask("a Juan le toca lavar la loza esta semana")
    assert "le toca a Juan" in msg
    who, msg = ask("¿a quién le toca lavar la loza?")
    assert "hoy le toca a Juan" in msg and "Después sigue Ana" in msg
    who, msg = ask("Juan ya lavó la loza")
    assert "ya está hecho" in msg
    who, msg = ask("¿qué le toca a Juan?")
    assert "lavar la loza (hecho)" in msg
    who, msg = ask("qué oficios faltan")
    assert "/oficios" in opened and "Lavar la loza, hoy le toca a Juan (hecho)" in msg and "sacar la basura, esta semana" in msg
    assert M.velada101_voice("Jarvis ya puedes hablar", jv.normalize("Jarvis ya puedes hablar")) is False
    M.of101["last_remind"] = ""
    jv.of101_tick(datetime.datetime.now().replace(hour=19, minute=0))
    friday = datetime.date.today().weekday() >= 4
    assert (notes and "Oficios que faltan" in notes[-1] and "lavar la loza" not in notes[-1]) or (not notes and not friday)
    n0 = len(notes)
    jv.of101_tick(datetime.datetime.now().replace(hour=19, minute=5))
    assert len(notes) == n0                                                 # una vez al día
    c = jv.app.test_client()
    d = c.get("/oficios/datos").get_json()
    assert [r["nombre"] for r in d["oficios"]] == ["lavar la loza", "sacar la basura"] and len(d["dias"]) == 7
    d = c.post("/oficios/datos", json={"op": "agregar", "nombre": "barrer", "personas": "Ana y Sofía", "frecuencia": "semana"}).get_json()
    assert d["oficios"][-1]["personas"] == ["Ana", "Sofía"]
    who, msg = ask("quita el oficio de barrer")
    assert "quité" in msg
    assert c.get("/oficios", environ_base={"REMOTE_ADDR": "10.0.0.3"}).status_code == 403
