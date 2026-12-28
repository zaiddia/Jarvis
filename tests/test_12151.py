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
