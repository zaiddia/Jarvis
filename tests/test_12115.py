"""Pruebas de la 12.115: píldora con los colores del HUD y un HUD que aparece más rápido."""
import os
import re
import subprocess
import sys


def _read(jv, *p):
    return open(os.path.join(jv.APP_DIR, *p), encoding="utf-8").read()


def test_pildora_con_los_colores_del_hud(jv):
    css = _read(jv, "static", "css", "hud.css")
    pill = re.search(r"\n\.pill \{(.*?)\}", css, re.S).group(1)
    assert "rgba(var(--a-rgb)" in pill and "rgba(var(--a2-rgb)" in pill        # toma el color del tema del HUD
    assert "#0d2a3a" not in pill                                               # ya no el azul fijo de antes
    assert ".pill::before" in css and "pillFlow" in css and ".pill::after" in css
    assert 'html[data-look="stark"] .pill' in _read(jv, "static", "css", "hud3.css")


def test_escondido_no_anima_nada(jv):
    css = _read(jv, "static", "css", "hud.css")
    assert "body.pill-mode *:not(#pill):not(.pill-dot)" in css and "animation-play-state: paused !important" in css
    assert 'document.body.classList.contains("pill-mode")' in _read(jv, "static", "js", "orbe3d.js")


def test_stark_mas_liviano(jv):
    css = _read(jv, "static", "css", "hud3.css")
    assert "animation-play-state: paused;" in css and 'body:not([data-state="idle"]) .shell::before { animation-play-state: running; }' in css
    reactor = re.search(r'html\[data-look="stark"\] \.reactor \{([^}]*)\}', css).group(1)
    assert "drop-shadow" not in reactor
    assert "blur(16px)" in css and "blur(22px)" not in css


def test_la_pildora_abre_antes(jv):
    js = _read(jv, "static", "js", "pildora.js")
    assert "const HOVER_MS = 90;" in js and "Date.now() - dockedAt > 450" in js


def test_numpy_no_frena_el_arranque(jv):
    code = "import sys; sys.path.insert(0, '.'); import orbe110; print('numpy' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], cwd=jv.APP_DIR, capture_output=True, text=True, timeout=60)
    assert out.stdout.strip() == "False"
