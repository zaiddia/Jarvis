# -*- coding: utf-8 -*-
"""12.153: Antigravity programa la animación y Jarvis la filma: sale un .mp4 con voz y subtítulos."""
import json
import os
import re
import wave

import pytest

import animar
import antigravity as GR
import cine
import filmapagina as FP
from test_12128 import espera
from test_12133 import agy, avisos  # noqa: F401

PAGINA = """<!DOCTYPE html><html><body style="margin:0;background:#113"><div id=b style="position:absolute;width:200px;height:200px;background:orange"></div><script>
window.DURACION = 2; const t0 = performance.now(); let n = 0; setTimeout(() => { document.body.style.background = "#a00"; }, 1000);
function d(t) { b.style.left = (t - t0) / 2 + "px"; requestAnimationFrame(d); } requestAnimationFrame(d);
fetch("http://example.com/x").then(() => { document.title = "salio"; }).catch(() => {}); </script></body></html>"""
GUION = json.dumps({"duracion": 2, "musica": "calma", "escenas": [{"inicio": 0, "fin": 1, "texto": "Así nace un volcán."}]})


def voz(texto, base):
    with wave.open(base + ".wav", "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(24000)
        w.writeframes(b"\x10\x05" * 24000)
    return base + ".wav"


@pytest.fixture(scope="module")
def navegador():
    pw = pytest.importorskip("playwright.sync_api")
    if not animar.ffmpeg_exe():
        pytest.skip("sin ffmpeg")
    try:
        with pw.sync_playwright() as p:
            FP._abre(p).close()
    except FP.NoSePudo:
        pytest.skip("sin navegador")


def cuadro(mp4, s, tmp):
    import subprocess

    from PIL import Image
    f = str(tmp / f"c{s}.png")
    subprocess.run([animar.ffmpeg_exe(), "-y", "-loglevel", "error", "-ss", str(s), "-i", mp4, "-frames:v", "1", f], check=True)
    return Image.open(f).convert("RGB")


def test_filma_con_el_tiempo_exacto(navegador, tmp_path):
    d = tmp_path / "a"
    d.mkdir()
    (d / "index.html").write_text(PAGINA, encoding="utf-8")
    r = FP.filma(str(d / "index.html"), str(tmp_path / "v.mp4"), tmp=str(tmp_path))
    dur, audio = cine.media_info(animar.ffmpeg_exe(), r["mp4"])
    assert 1.8 < dur < 2.3 and audio and r["voz"] == 0
    a, b = cuadro(r["mp4"], 0.5, tmp_path), cuadro(r["mp4"], 1.6, tmp_path)
    assert a.size == (1280, 720)
    assert a.getpixel((340, 100))[0] > 200 and a.getpixel((1200, 600))[0] < 60          # a los 0,5 s el cuadro va por 250 px y el fondo aún es azul
    assert b.getpixel((900, 100))[0] > 200 and b.getpixel((900, 100))[1] > 100 and b.getpixel((100, 600))[0] > 130


def test_una_pagina_quieta_lo_dice(navegador, tmp_path):
    (tmp_path / "index.html").write_text("<h1>Hola</h1><script>window.DURACION=1</script>", encoding="utf-8")
    with pytest.raises(FP.NoSePudo, match="no se mueve"):
        FP.filma(str(tmp_path / "index.html"), str(tmp_path / "v.mp4"), tmp=str(tmp_path))


def test_de_punta_a_punta_con_antigravity(navegador, jv, ask, agy, avisos, monkeypatch):  # noqa: F811
    for k, v in (("MODO", "video"), ("PAGINA", PAGINA), ("GUION", GUION)):
        monkeypatch.setenv(k, v)
    abiertos = []
    monkeypatch.setattr(jv, "_synth", voz)
    monkeypatch.setattr(jv, "_open_doc", lambda p: abiertos.append(p) or True)
    ask("crea un video de un volcán con Antigravity")
    assert espera(lambda: avisos, 90)
    assert len(abiertos) == 1 and abiertos[0].endswith(".mp4") and os.path.getsize(abiertos[0]) > 5000
    assert "cómo nace un volcán" in avisos[0] and "no cuento" not in avisos[0] and "mi voz, música y subtítulos" in avisos[0] and "index.html" not in avisos[0]
    assert "volcán" in open(abiertos[0][:-4] + ".srt", encoding="utf-8").read()
    txt = " ".join(agy()[-1]["args"])
    assert "guion.json" in txt and "window.DURACION" in txt and "no digas que no puedes" in txt
    avisos.clear()                                            # un cambio saca la versión siguiente
    ask("Antigravity, ponle más colores")
    assert espera(lambda: avisos, 90)
    assert len(abiertos) == 2 and re.search(r" v2\.mp4$", abiertos[1]) and jv.gy133_ultimo()["video"]


@pytest.mark.parametrize("f", ["conviértelo en video", "pásalo a mp4", "pasa la animación a mp4", "filma la animación", "graba la página que hizo Antigravity", "¿puedes convertir la animación en un video mp4?",
                               "quiero que lo conviertas en video", "haz el mp4 de la animación", "exporta la animación a video", "conviertelo en un archivo de video"])
def test_frases(jv, ask, monkeypatch, tmp_path, f):
    (tmp_path / "index.html").write_text(PAGINA, encoding="utf-8")
    monkeypatch.setattr(jv, "start_job", lambda *a, **k: None)
    monkeypatch.setattr(jv, "mu152_cual", lambda q: str(tmp_path / "index.html"))
    quien, dijo = ask(f)
    jv.fi153["on"] = False
    assert quien == "VIDEO" and "Filmo" in dijo, (quien, dijo)


@pytest.mark.parametrize("f", ["convierte 5 dólares en pesos", "pasa el taller a Word", "graba la reunión", "haz un video de fracciones", "dobla el video al español", "pasa el documental a horizontal", "graba la pantalla"])
def test_no_se_mete_en_lo_demas(jv, f):
    assert not jv.filma153_voice(f, jv.normalize(f))


def test_la_voz_larga_alarga_la_escena():
    e = [{"inicio": 1, "fin": 3, "texto": "a"}, {"inicio": 3, "fin": 5, "texto": "b"}]
    tr = FP.linea_de_tiempo(e, [3.65, 1], 6)
    assert [round(d, 2) for *_, d, _ in tr] == [1, 4, 2, 1]
    assert FP.momento(tr, 0.5) == 0.5 and FP.momento(tr, 3) == 2 and FP.momento(tr, 6) == 4 and FP.momento(tr, 99) == 6


def test_guion_raro(tmp_path):
    assert FP.guion(str(tmp_path))["escenas"] == []
    (tmp_path / "guion.json").write_text(json.dumps({"duracion": "x", "escenas": [3, {"inicio": 5, "fin": 2, "texto": "uno"}, {"inicio": 1, "texto": "se pisa"}, {"inicio": None, "texto": "z"}]}), encoding="utf-8")
    g = FP.guion(str(tmp_path))
    assert g["duracion"] == 0 and len(g["escenas"]) == 2 and g["escenas"][1]["inicio"] >= g["escenas"][0]["fin"]
    assert FP.segundos_pedidos("crea un video de 40 segundos del agua") == 40 and FP.segundos_pedidos("un video de un minuto y medio") == 90 and FP.segundos_pedidos("un video") == 0


def test_sin_navegador_deja_la_animacion(jv, monkeypatch, tmp_path):
    (tmp_path / "index.html").write_text(PAGINA, encoding="utf-8")

    def no(*a, **k):
        raise FP.NoSePudo("no pude abrir Edge ni Chrome para filmar la animación")
    monkeypatch.setattr(FP, "filma", no)
    fs, dicho = jv.fi153_de_antigravity(str(tmp_path), [str(tmp_path / "index.html")], "Es un volcán.", "crea un video de un volcán", lambda s: None)
    assert fs == [str(tmp_path / "index.html")] and "No pude pasarlo a .mp4" in dicho and "Te dejo la animación" in dicho


def test_lo_que_no_es_video_sigue_igual():
    assert "guion.json" not in GR.prompt("crea un juego de fracciones") and "guion.json" in GR.prompt("un video del agua", video=True)
