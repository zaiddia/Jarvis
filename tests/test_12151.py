# -*- coding: utf-8 -*-
"""12.151: la píldora del HUD, delgada y sin borde."""
import os
import re
import sys


def _css(jv, f):
    return open(os.path.join(jv.APP_DIR, "static", "css", f), encoding="utf-8").read()


def test_delgada_y_sin_borde(jv):
    pildora = sys.modules["nucleo.pildora"]
    assert pildora.PILL_W <= 12 and pildora.PILL_H <= 80
    css = _css(jv, "hud.css")
    assert "border: 0;" in re.search(r"\n\.pill \{(.*?)\}", css, re.S).group(1)
    for regla in re.findall(r"[^\n}]*\.pill(?![-\w])[^{}]*\{[^}]*\}", css + _css(jv, "hud3.css")):
        assert "border-color" not in regla and "inset 0 0 0 1px" not in regla, regla


def test_la_franja_cubre_el_recorte(jv):
    """La lámina es algo más grande que el recorte: por el redondeo de la pantalla al 125 % no asoma el HUD."""
    pildora = sys.modules["nucleo.pildora"]
    m = re.search(r"body\.pill-strip #pill \{[^}]*width: (\d+)px; height: min\((\d+)px", _css(jv, "hud.css"))
    assert int(m[1]) > pildora.PILL_W and int(m[2]) > pildora.PILL_H


# ---------------------------------------------------------------- estilo «Cristal» en todas las ventanas
PROPIAS = {"hud", "graficadora", "datos95", "mapa137", "puntero100_grafica", "subtitulos131", "holograma95", "fractales94", "concurso95", "concurso95_movil",
           "internet96", "escena3d", "pizarra_movil", "orbe89", "rostro", "holograma95_plantilla", "tesoro95_tarjetas"}


def test_todas_las_ventanas_tienen_el_vidrio(jv):
    import glob
    for p in glob.glob(os.path.join(jv.APP_DIR, "templates", "*.html")):
        n = os.path.basename(p)[:-5]
        src = open(p, encoding="utf-8").read()
        assert ("data-win=" in src) != (n in PROPIAS), n           # una ventana nueva sin vidrio se nota aquí


def test_el_estilo_no_toca_los_otros(jv):
    css = re.sub(r"/\*.*?\*/", "", open(os.path.join(jv.APP_DIR, "templates", "_cristal.css"), encoding="utf-8").read(), flags=re.S)
    assert css.count("{") == css.count("}")
    for ln in css.splitlines():
        if "{" in ln and not ln.startswith(("@", " ")) and ln.strip() != ".tile .tic { display: none; }":
            assert ln.startswith('html[data-look="stark"]'), ln[:90]
    for t in jv.THEMES:
        assert t == "cyan" or f'[data-theme="{t}"]' in css, t      # cada color del tema cambia también el cristal


def test_cada_seccion_de_ajustes_tiene_color(jv):
    css = open(os.path.join(jv.APP_DIR, "templates", "_cristal.css"), encoding="utf-8").read()
    html = jv.app.test_client().get("/ajustes").get_data(as_text=True)
    for t in re.findall(r'data-tab="([a-z]+)"', html):
        assert f'[data-tab="{t}"]' in css, t
    assert "js/vidrio.js" in html


def test_el_estilo_por_voz(jv, ask, monkeypatch):
    monkeypatch.setitem(jv.settings, "look", "clasico")
    assert "Cristal" in ask("pon el estilo cristal")[1] and jv.settings["look"] == "stark"
    ask("pon el estilo clásico")
    assert jv.settings["look"] == "clasico"


def test_pedir_los_ajustes_con_un_dato_de_mas(jv):
    assert jv.socketio.test_client(jv.app).emit("get_settings", {}, callback=True)


def test_las_paginas_del_celular_abren_con_el_vidrio(jv):
    """El celular no sirve archivos de static: una plantilla compartida que los pida da error 500."""
    c = jv.mobile_app.test_client()
    for r in ("/s3d", "/holo"):
        assert c.get(r).status_code != 500, r
    with jv.mobile_app.test_request_context("/"):
        from flask import render_template
        assert "js/vidrio.js?" not in render_template("lab.html", lab="recta", labs={})
