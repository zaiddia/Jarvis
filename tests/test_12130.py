"""12.130: que Jarvis no se quede sordo sin decir por qué."""
import time

import numpy as np
import pytest

import vozid as V
from test_12129 import _limpio, avisos, mi_voz, voces  # noqa: F401  (fixtures)


@pytest.fixture(autouse=True)
def _oidos(jv, monkeypatch):
    for k, v in (("t", time.time()), ("pico", 0.3), ("pico_t", time.time()), ("cero", 0.0), ("reabrio", 0.0), ("oido", ""), ("oido_t", 0.0)):
        monkeypatch.setitem(jv.oi130, k, v)
    monkeypatch.setitem(jv.settings, "mic_enabled", True)
    monkeypatch.setitem(jv.settings, "mic_sensitivity", 0)
    monkeypatch.setitem(jv.state, "mic", "on")
    monkeypatch.setitem(jv.dk129, "on", False)
    jv.mic_restart.clear()
    yield
    jv.mic_restart.clear()


def _telefono(b):
    """La misma voz por un micrófono malo (solo de 300 a 3400 Hz)."""
    a = np.frombuffer(b, "<i2").astype(float)
    f, q = np.fft.rfft(a), np.fft.rfftfreq(len(a), 1 / 16000)
    f[(q < 300) | (q > 3400)] = 0
    return np.fft.irfft(f, len(a)).clip(-32768, 32767).astype("<i2").tobytes()


def test_con_otro_microfono_basta_un_era_yo(jv, mi_voz):      # noqa: F811
    assert jv.vz129_sumar(_telefono(mi_voz["2609"][2]))
    assert jv.vz129_check(_telefono(mi_voz["2609"][3])) is True
    for k in ("3331", "1998"):
        assert jv.vz129_check(_telefono(mi_voz[k][2])) is False and jv.vz129_check(mi_voz[k][3]) is False


def test_era_yo_aprende_y_hace_la_orden(jv, mi_voz, monkeypatch):      # noqa: F811
    hechas, emit = [], []
    monkeypatch.setattr(jv, "submit_command", lambda t, o="": hechas.append(t))
    monkeypatch.setattr(jv.socketio, "emit", lambda ev, d=None, **k: emit.append(ev))
    raw = mi_voz["1998"][2]                             # suena a otra persona: el dueño ronco, por ejemplo
    assert jv.vz129_block(raw, "jarvis abre word") and "otra_voz" in emit
    assert jv.handle_era_yo({})["ok"] and hechas == ["abre word"]
    assert not jv.vz129_block(mi_voz["1998"][3], "jarvis abre word")
    jv.handle_era_yo({"todos": True})
    assert not jv.settings["voice_only"]


def test_aprender_a_medias_no_se_traga_las_ordenes(jv, voces, monkeypatch):      # noqa: F811
    hechas = []
    monkeypatch.setattr(jv, "submit_command", lambda t, o="": hechas.append(t))
    monkeypatch.setattr(jv, "refine_speech", lambda raw, fb: fb)
    monkeypatch.setattr(jv, "live_mode", lambda: "clasico")
    monkeypatch.setattr(jv, "convo", dict(jv.convo))
    jv.vz129_load()
    jv.vz129["aprende"] = {"limpia": [], "bulla": [], "t": time.time(), "raras": 0}
    jv.handle_voice("buenos días a todos hoy vamos a empezar la clase", voces["2609"][0])
    assert len(jv.vz129["aprende"]["limpia"]) == 1       # la frase leída sí cuenta
    jv.handle_voice("jarvis qué hora es", voces["2609"][2])
    assert jv.vz129["aprende"] is None and hechas == ["qué hora es"]


def test_dictado_abierto_sin_querer_se_cierra_solo(jv, monkeypatch):
    class M:
        def feed(self, d, p):
            return None

        def reset(self):
            pass
    monkeypatch.setitem(jv.dk129, "on", True)
    jv.dk129.update(libre=True, fin=False, t=time.time() - 13, voz=0.0, raw=bytearray(), txt=[])
    monkeypatch.setattr(jv, "refine_speech", lambda raw, fb: "")
    jv.dk129_feed(M(), b"\0" * 8000, 0.0)
    assert not jv.dk129["on"]


def test_no_me_escuchas_arregla(jv, ask, mi_voz, monkeypatch):      # noqa: F811
    monkeypatch.setitem(jv.oi130, "t", 0.0)              # otra prueba pudo tocar el micrófono hace rato: en un equipo lento parecería mudo
    assert "no encuentro nada" in ask("¿me escuchas?")[1]
    jv.vz129_block(mi_voz["3331"][2], "jarvis abre word")
    monkeypatch.setitem(jv.settings, "mic_enabled", False)
    monkeypatch.setitem(jv.dk129, "on", True)
    said = ask("¿por qué no me escuchas?")[1]
    assert "encendí el micrófono" in said and "apagué «solo tu voz»" in said and "cerré el dictado" in said
    assert jv.settings["mic_enabled"] and not jv.settings["voice_only"] and not jv.dk129["on"]


def test_microfono_mudo(jv, ask, monkeypatch):
    monkeypatch.setitem(jv.oi130, "pico", 0.0)
    assert "casi no entrega sonido" in ask("no me escuchas")[1] and jv.mic_restart.is_set()
    jv.mic_restart.clear()
    jv.oi130["cero"] = time.time() - 61
    jv.oi130_nivel(0.0)
    assert jv.mic_restart.is_set()                       # se reabre solo
    jv.mic_restart.clear()
    jv.oi130["cero"] = time.time() - 61
    jv.oi130_nivel(0.0)
    assert not jv.mic_restart.is_set()                   # pero no a cada rato


def test_con_eco_y_bulla(jv, mi_voz):      # noqa: F811
    for i in (2, 3):
        assert jv.vz129_check(V.con_eco(mi_voz["2609"][i], 0.7, 99)) is True
    assert jv.vz129_check(V.con_eco(mi_voz["3331"][2], 0.7, 99)) is False


def test_lo_aprendido_con_la_12_129_sigue_sirviendo(jv, mi_voz):      # noqa: F811
    for k in ("eco", "reciente"):
        jv.vz129["d"].pop(k, None)
    assert jv.vz129_check(mi_voz["2609"][2]) is True and jv.vz129_check(mi_voz["3331"][2]) is False
