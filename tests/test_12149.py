# -*- coding: utf-8 -*-
"""12.149: Ajustes ordenados, «Claves de IA», «Imágenes y video» y el servicio de siempre para las películas."""
import re

import pytest

import cinegemini as CG


@pytest.fixture
def html(jv):
    return jv.app.test_client().get("/ajustes").get_data(as_text=True)


def test_cada_clave_de_la_nube_tiene_una_sola_casilla(jv, html):
    for pid, p in jv.PROVIDERS.items():
        if p["group"] == "cloud":
            assert html.count(f'data-key="{pid}_api_key"') == 1, pid
            assert f'data-ktest="{pid}"' in html and f'data-clear="{pid}_api_key"' in html
    keys = [k for k in re.findall(r'data-key="([^"]+)"', html)]
    pane = html[html.index('class="pane" data-pane="video"'):html.index('class="pane" data-pane="asistente"')]
    for k in ("video_service", "video_grok", "video_gemini", "gemini_video_cap", "flow_project", "image_provider"):
        assert keys.count(k) == 1 and f'data-key="{k}"' in pane, k
    ids = re.findall(r'\bid="([^"]+)"', html)
    assert len(ids) == len(set(ids))
    assert set(re.findall(r'data-mirror="([^"]+)"', html)) <= set(keys)


def test_los_saltos_llevan_a_secciones_que_existen(html):
    tabs = set(re.findall(r'data-tab="([a-z]+)"', html))
    js = open("static/js/settings.js", encoding="utf-8").read()
    assert set(re.findall(r'\bgo: "([a-z]+)"', js)) | set(re.findall(r'data-go="([a-z]+)"', html)) <= tabs
    salud = open("nucleo/salud.py", encoding="utf-8").read()
    assert set(re.findall(r'"ajustes:([a-z]+)"', salud)) <= tabs | {"integraciones", "google"}


def test_validacion(jv):
    v = jv._validate
    assert v("flow_project", "") == "" and "abc-1234567890" in v("flow_project", "https://flow.google.com/project/abc-1234567890")
    for k, x in (("flow_project", "https://malo.com/x"), ("video_service", "sora"), ("video_grok", "8k")):
        with pytest.raises(ValueError):
            v(k, x)
    assert v("gemini_video_cap", "12") == 12
    assert v("gemini_video_cap", "-3") == 0


def test_el_gasto_no_se_cambia_desde_la_ventana(jv, monkeypatch):
    monkeypatch.setitem(jv.settings, "gemini_video_spent", {"mes": "2026-12", "usd": 4})
    c = jv.socketio.test_client(jv.app)
    c.emit("save_settings", {"gemini_video_spent": {}}, callback=True)
    assert jv.settings["gemini_video_spent"]["usd"] == 4


def test_frases_sin_servicio():
    for t in ("haz la película", "jarvis hazme la pelicula", "sigue con la película", "genera el cortometraje"):
        assert CG.sin_servicio(t), t
    for t in ("arma la película", "haz la película con grok", "haz la película del agua", "haz la tarea"):
        assert not CG.sin_servicio(t), t
    assert CG.dijo_calidad("haz la pelicula con grok en 480p") and not CG.dijo_calidad("haz la pelicula con grok")


@pytest.mark.parametrize("servicio,cal_dicha,espera", [("grok", "", ("grok", "480p")), ("gemini", "", ("gemini", "360p")), ("agnes", "", ("agnes", None))])
def test_haz_la_pelicula_usa_el_servicio_de_ajustes(jv, monkeypatch, servicio, cal_dicha, espera):
    from nucleo import cinegemini145 as M
    visto = []
    for k, x in (("video_service", servicio), ("video_grok", "480p"), ("video_gemini", "360p")):
        monkeypatch.setitem(jv.settings, k, x)
    monkeypatch.setattr(jv, "cg145_pide", lambda cal, solo=0, ia="gemini": visto.append((ia, cal)), raising=False)
    monkeypatch.setattr(M, "cg145_pide", lambda cal, solo=0, ia="gemini": visto.append((ia, cal)))
    assert jv.cinegemini145_voice("haz la película", "haz la pelicula")
    assert visto[0][0] == espera[0] and espera[1] in (None, visto[0][1])
    if servicio == "grok":                                    # lo que se dice manda sobre lo guardado
        jv.cinegemini145_voice("", "haz la pelicula con grok en 720p")
        assert visto[-1] == ("grok", "720p")


@pytest.mark.parametrize("s", ["flow", "meta", "qwen"])
def test_haz_la_pelicula_en_una_pagina(jv, monkeypatch, s):
    from nucleo import flow144 as F
    visto = []
    monkeypatch.setitem(jv.settings, "video_service", s)
    monkeypatch.setattr(F, "fl144_empieza", lambda *a, **k: visto.append((a, k)) or True)
    assert jv.cinegemini145_voice("haz la película", "haz la pelicula")
    assert s in str(visto) or s == "flow" and visto


def test_la_pagina_puede_pedir_mucho_de_una_vez():
    from engineio.payload import Payload
    assert Payload.max_decode_packets >= 100


def test_de_punta_a_punta(ask, jv, monkeypatch):
    """La frase entera por el camino real, sin guion hecho: cada servicio contesta lo suyo y ninguno se va a la IA."""
    monkeypatch.setitem(jv.settings, "gemini_video_cap", 0)
    for s in ("flow", "agnes", "grok", "gemini", "qwen"):
        monkeypatch.setitem(jv.settings, "video_service", s)
        r = ask("haz la película")[1]
        print(s, r)
        assert re.search(r"pel[ií]cula|cortometraje|guion|clave", r, re.I), (s, r)
