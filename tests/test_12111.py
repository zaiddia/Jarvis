"""Pruebas de la 12.111: sin esquinas negras en el HUD ni en el orbe."""
import os
import re


def _css(jv, name):
    return open(os.path.join(jv.APP_DIR, "static", "css", name), encoding="utf-8").read()


def test_stark_en_ventana_solida_llena_el_rectangulo(jv):
    css = _css(jv, "hud3.css")
    m = re.search(r'html\[data-look="stark"\] body\.solid \.shell, html\[data-look="stark"\] body\.solid\[data-size="orbe"\] \.shell \{([^}]*)\}', css)
    assert m and "border-radius: 0" in m.group(1) and "inset: 0" in m.group(1)
    shell = re.search(r'html\[data-look="stark"\] \.shell \{([^}]*)\}', css.split("/* las luces")[0]).group(1)
    assert "rgba(0, 0, 0" not in shell                          # sin sombra negra hacia afuera


def test_forma_de_la_ventana_solo_en_windows(jv, monkeypatch):
    monkeypatch.setattr(jv, "IS_WIN", False)
    assert jv.hud_round(0) is None                              # fuera de Windows no hace nada (ni falla)
    src = open(os.path.join(jv.APP_DIR, "nucleo", "ventanas.py"), encoding="utf-8").read()
    assert "DwmSetWindowAttribute" in src and "CreateEllipticRgn" in src
    assert src.count("J.hud_round()") >= 2                      # al mostrarse y al cambiar de tamaño
    pil = open(os.path.join(jv.APP_DIR, "nucleo", "pildora.py"), encoding="utf-8").read()
    assert pil.count("J.hud_round(0)") == 2                     # al salir de la píldora vuelve la forma del HUD


def test_hud_round_llama_a_windows(jv, monkeypatch):
    calls = []

    class Fn:
        def __init__(self, name): self.name = name
        def __call__(self, *a): calls.append(self.name); return 1

    class Lib:
        def __getattr__(self, name): return Fn(name)

    class Windll:
        dwmapi = Lib(); gdi32 = Lib(); user32 = Lib()

    import ctypes
    monkeypatch.setattr(ctypes, "windll", Windll(), raising=False)
    monkeypatch.setattr(jv, "IS_WIN", True)
    monkeypatch.setitem(jv.hud, "window", object())
    monkeypatch.setattr(jv, "pill_docked", lambda: False)
    monkeypatch.setattr(jv, "_win_rect", lambda: (123, 0, 0, 96, 96))
    monkeypatch.setitem(jv.hud, "solid", True)
    monkeypatch.setitem(jv.hud, "size", "orbe")
    jv.hud_round(0)
    assert calls == ["DwmSetWindowAttribute", "CreateEllipticRgn", "SetWindowRgn"]
    calls.clear()
    monkeypatch.setitem(jv.hud, "size", "compacto")
    jv.hud_round(0)
    assert calls == ["DwmSetWindowAttribute", "SetWindowRgn"]      # sin recorte: esquinas de Windows
    calls.clear()
    monkeypatch.setattr(jv, "pill_docked", lambda: True)
    jv.hud_round(0)
    assert calls == []                                          # con la píldora manda la píldora


def test_orbe_flotante_3d_con_su_fondo(jv, monkeypatch):
    monkeypatch.setitem(jv.settings, "orb_3d", True)
    page = jv.app.test_client().get("/orbe?solid=1", environ_base={"REMOTE_ADDR": "127.0.0.1"}).get_data(as_text=True)
    assert "backdrop: true" not in page          # 12.113: sin el disco gris (el orbe solo)
    js = open(os.path.join(jv.APP_DIR, "static", "js", "orbe3d.js"), encoding="utf-8").read()
    assert "if (opts.backdrop)" in js
