"""Pruebas de la 12.110: orbe 3D y orbe que palpita con la voz de Jarvis."""
import io
import os
import wave

import numpy as np
import pytest

import orbe110 as OB


def _wav(tmp_path, rate=16000):
    t = np.arange(rate * 2) / rate
    on = (np.sin(2 * np.pi * 3 * t) > 0)                       # 3 «sílabas» por segundo, con silencios entre ellas
    sig = (np.sin(2 * np.pi * 220 * t) * on * 9000).astype(np.int16)
    p = tmp_path / "frase.wav"
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(sig.tobytes())
    return p


def test_ritmo_de_la_voz(tmp_path):
    data = open(_wav(tmp_path), "rb").read()
    samples, rate = OB.from_wav_bytes(data)
    env = OB.envelope(samples, rate)
    assert len(env) == 60 and max(env) == 1.0                  # 2 s a 30 cuadros por segundo
    assert min(env) < .2                                       # en los silencios baja
    assert sum(1 for a, b in zip(env, env[1:]) if b - a > .5) >= 4   # y sube de golpe en cada sílaba
    assert OB.envelope(np.zeros(16000, np.int16), 16000) == [0.0] * 30
    assert OB.envelope([], 16000) == [] and OB.from_wav_bytes(b"no es wav") is None
    stereo = np.stack([samples, samples], axis=1)
    assert OB.envelope(stereo, rate) == env


@pytest.mark.parametrize("frase,k", [("activa el orbe 3D", "3d_on"), ("pon el orbe en 3d", "3d_on"), ("Jarvis, usa el orbe tridimensional", "3d_on"),
                                     ("quita el orbe 3D", "3d_off"), ("vuelve al orbe normal", "3d_off"),
                                     ("que el orbe palpite con mi voz", "beat_on"), ("que el orbe se quede quieto", "beat_off"),
                                     ("¿qué es un orbe?", None), ("pon música 3D", None)])
def test_frases(jv, frase, k):
    assert OB.voice(jv.normalize(frase)) == k


def test_se_calcula_al_generar_y_se_manda_al_sonar(jv, monkeypatch, tmp_path):
    wav = _wav(tmp_path)
    monkeypatch.setattr(jv, "_synthesize", lambda item: (str(wav), False))
    sent = []
    monkeypatch.setattr(jv.socketio, "emit", lambda ev, data=None, *a, **k: sent.append((ev, data)))
    monkeypatch.setitem(jv.settings, "orb_beat", True)
    item = {"text": "hola", "gen": 0}
    assert jv.ob110_synth(item) == (str(wav), False) and len(item["env"]) == 60
    jv.ob110_play(item)
    assert sent and sent[-1][0] == "tts_env" and sent[-1][1]["fps"] == 30 and len(sent[-1][1]["v"]) == 60
    monkeypatch.setitem(jv.settings, "orb_beat", False)        # apagado: ni se calcula ni se manda
    item2 = {"text": "hola", "gen": 0}
    jv.ob110_synth(item2); sent.clear(); jv.ob110_play(item2)
    assert "env" not in item2 and not sent
    monkeypatch.setitem(jv.settings, "orb_beat", True)
    item3 = {"text": "¿sí?", "gen": 0, "prompt": True}         # las preguntas cortas de confirmación no
    jv.ob110_synth(item3)
    assert "env" not in item3


def test_la_cola_de_voz_usa_el_ritmo(jv):
    src = open(os.path.join(jv.APP_DIR, "nucleo", "voz.py"), encoding="utf-8").read()
    assert "J._synth_pool.submit(J.ob110_synth, item)" in src
    assert src.index("J.ob110_play(item)") < src.index("J._play_file(path)\n                        J._mix")


@pytest.mark.parametrize("frase,orb3d,beat", [("activa el orbe 3D", True, True), ("quita el orbe 3D", False, True),
                                              ("que el orbe no palpite", True, False)])
def test_por_voz(jv, ask, monkeypatch, frase, orb3d, beat):
    monkeypatch.setattr(jv, "save_settings_file", lambda *a, **k: None)
    monkeypatch.setitem(jv.settings, "orb_3d", not orb3d if frase.startswith("activa") else True)
    monkeypatch.setitem(jv.settings, "orb_beat", True)
    sent = []
    monkeypatch.setattr(jv.socketio, "emit", lambda ev, data=None, *a, **k: sent.append(ev))
    who, msg = ask(frase)
    assert jv.settings["orb_3d"] == orb3d and jv.settings["orb_beat"] == beat
    assert "settings_updated" in sent                          # el HUD cambia al instante


def test_paginas(jv, monkeypatch):
    c = jv.app.test_client()
    hud = c.get("/?size=compacto", environ_base={"REMOTE_ADDR": "127.0.0.1"}).get_data(as_text=True)
    assert "js/orbe3d.js" in hud and hud.index("js/orbe3d.js") < hud.index("js/hud.js")
    monkeypatch.setitem(jv.settings, "orb_3d", True)
    orb = c.get("/orbe", environ_base={"REMOTE_ADDR": "127.0.0.1"}).get_data(as_text=True)
    assert "js/orbe3d.js" in orb and "const ORB3D = true" in orb
    aj = c.get("/ajustes", environ_base={"REMOTE_ADDR": "127.0.0.1"}).get_data(as_text=True)
    assert 'data-key="orb_3d"' in aj and 'data-key="orb_beat"' in aj
    js = open(os.path.join(jv.APP_DIR, "static", "js", "orbe3d.js"), encoding="utf-8").read()
    assert "window.Orbe3D = { create }" in js and "prefers-reduced-motion" in js


def test_estilo_por_voz_avisa_al_hud(jv, ask, monkeypatch):
    monkeypatch.setattr(jv, "save_settings_file", lambda *a, **k: None)
    monkeypatch.setitem(jv.settings, "look", "clasico")
    sent = []
    monkeypatch.setattr(jv.socketio, "emit", lambda ev, data=None, *a, **k: sent.append(ev))
    ask("pon el estilo Stark")
    assert "settings_updated" in sent
