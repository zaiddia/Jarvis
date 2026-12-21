"""Pruebas de la 12.114: el orbe flotante nativo, con transparencia real por píxel (sin ningún recuadro)."""
import importlib
import types

import pytest

np = pytest.importorskip("numpy")
import orbenativo as ON
import orbeflot as OF


def _frame(style3d, mode="speaking", n=120, color="aurora", **kw):
    pa = ON.Painter(n, OF.COLORS[color], style3d)
    return np.frombuffer(pa.frame(1.3, mode, .4, .6, **kw), np.uint8).reshape(n, n, 4)


@pytest.mark.parametrize("style3d", [False, True])
def test_sin_recuadro_esquinas_transparentes(style3d):
    for mode in ON.MODES:
        f = _frame(style3d, mode)
        a = f[..., 3]
        assert a[0, 0] == a[0, -1] == a[-1, 0] == a[-1, -1] == 0           # las esquinas no existen
        assert (a[:3, :] == 0).all() and (a[:, :3] == 0).all()              # ni el borde de la ventana
        assert a[60, 60] > 200                                              # el centro: el orbe, bien visible
        assert (f[..., :3].max(-1) <= a).all()                              # alfa premultiplicado (lo que pide Windows)


def test_el_3d_no_es_gris_sobre_fondo_claro():
    f = _frame(True, "idle").astype(float)
    a = f[60, 40, 3] / 255
    rgb = f[60, 40, :3][::-1]                                               # BGRA → RGB (premultiplicado)
    over_white = rgb + 255 * (1 - a)
    assert over_white.max() < 120 or over_white.max() - over_white.min() > 40   # cristal oscuro o color, no un disco gris
    edge = f[60, 30].astype(float)                                          # cerca del borde de la esfera
    assert (edge[:3][::-1] + 255 * (1 - edge[3] / 255)).min() < 100


def test_late_con_la_voz_y_destella():
    quiet, loud = _frame(False, "speaking"), None
    pa = ON.Painter(120, OF.COLORS["aurora"], False)
    q = np.frombuffer(pa.frame(1.0, "speaking", 0, 0), np.uint8).reshape(120, 120, 4)
    loud = np.frombuffer(pa.frame(1.0, "speaking", 0, 1), np.uint8).reshape(120, 120, 4)
    assert (loud[..., 3] > 128).sum() > (q[..., 3] > 128).sum()             # con la voz, la esfera crece
    fl = np.frombuffer(pa.frame(1.0, "idle", 0, 0, .7), np.uint8).reshape(120, 120, 4)
    assert int(fl[..., 3].sum()) > int(np.frombuffer(pa.frame(1.0, "idle", 0, 0), np.uint8).reshape(120, 120, 4)[..., 3].sum())
    assert quiet.shape == (120, 120, 4)


def test_ritmo_y_cuadros_por_segundo():
    assert ON.env_at([.2, .8, .5], 100.0, 10, 100.15) == .8
    assert ON.env_at([.2], 100.0, 10, 105) == 0 and ON.env_at(None, None, 30, 1) == 0
    assert ON.fps_for("idle") == ON.FPS_IDLE and ON.fps_for("speaking") == ON.FPS_ACTIVE == ON.fps_for("idle", .3)
    assert ON.intensity("listening", 1) > ON.intensity("listening", 0) > ON.intensity("idle")


def test_fuera_de_windows_no_se_usa(jv, monkeypatch):
    monkeypatch.setattr(jv, "IS_WIN", False)
    assert jv.on114_supported() is False and jv.on114_open(0, 0) is None
    monkeypatch.setattr(jv, "IS_WIN", True)
    monkeypatch.setitem(jv.settings, "orb_native", False)
    assert jv.on114_supported() is False                                    # se puede volver al de página
    monkeypatch.setitem(jv.settings, "orb_native", True)
    assert jv.on114_supported() is True


class FakeOrb:
    def __init__(self, on_closed):
        self.hwnd, self.scale, self.on_closed, self.calls = 4242, 1.25, on_closed, []

    def destroy(self): self.calls.append("destroy")
    def restore(self): self.calls.append("restore")
    def show(self): self.calls.append("show")
    def attention(self): self.calls.append("attention")
    def half(self): return 120 * self.scale / 2
    def hold_still(self): return False
    menu = None


def test_abre_el_nativo_y_no_la_pagina(jv, ask, monkeypatch):
    M = importlib.import_module("nucleo.orbe89")
    made = []

    class WV:
        @staticmethod
        def create_window(*a, **k):
            made.append("webview")
    monkeypatch.setattr(jv, "save_settings_file", lambda: None)
    monkeypatch.setitem(jv.settings, "orb_float", False)
    monkeypatch.setattr(jv, "webview", WV)
    monkeypatch.setitem(jv.hud, "window", object())
    monkeypatch.setattr(jv, "_work_area", lambda: (0, 0, 1920, 1040))
    monkeypatch.setattr(jv, "hud_hide", lambda: None)
    monkeypatch.setattr(jv, "on114_supported", lambda: True)
    opened = []
    monkeypatch.setattr(jv, "on114_open", lambda x, y, cb: opened.append((x, y)) or FakeOrb(cb))
    monkeypatch.setattr(M, "_of_style", lambda: None)
    monkeypatch.setattr(M.threading, "Thread", lambda *a, **k: types.SimpleNamespace(start=lambda: None, is_alive=lambda: True))
    try:
        who, msg = ask("muéstrame el orbe")
        orb = M.of89["native"]
        assert made == [] and opened == [(1920 - OF.ORB - 40, 1040 - OF.ORB - 40)] and isinstance(orb, FakeOrb)
        assert M.of89["win"] is orb and M.of89["hwnd"] == 4242 and M._of_scale(4242) == 1.25
        assert "tóquelo y le abro el panel" in msg
        assert M._of_win_pos((500, 400), "der", 1.25) == (500 - 75, 400 - 75)    # la ventana es solo el orbe
        M.hud_attention()
        assert "attention" in orb.calls
        orb.on_closed(orb)                                                  # se cerró la ventana: se olvida
        assert M.of89["win"] is None and M.of89["native"] is None
    finally:
        M.of89.update(win=None, native=None, hwnd=0)


def test_si_el_nativo_falla_queda_el_de_pagina(jv, monkeypatch):
    M = importlib.import_module("nucleo.orbe89")
    made = []

    class Ev:
        def __iadd__(self, f):
            return self

    class Win:
        events = type("E", (), {"shown": Ev(), "closed": Ev()})()

    class WV:
        @staticmethod
        def create_window(*a, **k):
            made.append("webview")
            return Win()
    monkeypatch.setattr(jv, "webview", WV)
    monkeypatch.setitem(jv.hud, "window", object())
    monkeypatch.setattr(jv, "IS_WIN", False)
    monkeypatch.setattr(jv, "on114_supported", lambda: True)
    monkeypatch.setattr(jv, "on114_open", lambda *a: None)
    try:
        assert M.of_start() is True and made == ["webview"] and M.of89["native"] is None
    finally:
        M.of89.update(win=None, native=None, hwnd=0)


def test_raton_mantener_tocar_arrastrar(jv, monkeypatch):
    N = importlib.import_module("nucleo.orbenativo114")
    u_calls = []

    class U:
        def __getattr__(self, name):
            return lambda *a: u_calls.append(name) or 1

    import ctypes
    monkeypatch.setattr(ctypes, "windll", types.SimpleNamespace(user32=U(), gdi32=U(), kernel32=U()), raising=False)
    orb = N.NativeOrb()
    orb.hwnd, orb.scale = 7, 2.0
    pts = iter([(100, 100), (100, 100), (130, 100), (160, 120)])
    monkeypatch.setattr(orb, "_cursor", lambda: next(pts))
    ptt, drags, shown = [], [], []
    monkeypatch.setattr(jv, "ptt_set", lambda on: ptt.append(on))
    monkeypatch.setattr(jv, "of_on_drag", lambda d: drags.append((d["phase"], d["x"], d["y"])))
    monkeypatch.setattr(jv, "hud_show", lambda *a, **k: shown.append(1))
    monkeypatch.setattr(N.threading, "Thread", lambda target, daemon: types.SimpleNamespace(start=target))
    # mantener presionado → hablar
    orb._wndproc(7, 0x0201, 0, 0)
    orb._wndproc(7, 0x0113, 2, 0)
    orb._wndproc(7, 0x0202, 0, 0)
    assert ptt == [True, False]
    # arrastrar → mueve (coordenadas de página = físicas / escala)
    orb._wndproc(7, 0x0201, 0, 0)
    orb._wndproc(7, 0x0200, 0, 0)
    orb._wndproc(7, 0x0202, 0, 0)
    assert [d[0] for d in drags] == ["start", "move", "end"] and drags[1] == ("move", 65.0, 50.0)
    # un toque → el panel con la respuesta; si está hablando, se calla
    pts2 = iter([(5, 5)] * 4)
    monkeypatch.setattr(orb, "_cursor", lambda: next(pts2))
    monkeypatch.setitem(jv.state, "mode", "idle")
    orb._wndproc(7, 0x0201, 0, 0)
    orb._wndproc(7, 0x0202, 0, 0)
    assert shown == [1]
    stopped = []
    monkeypatch.setattr(jv, "stop_speech", lambda: stopped.append(1))
    monkeypatch.setitem(jv.state, "mode", "speaking")
    orb._wndproc(7, 0x0201, 0, 0)
    orb._wndproc(7, 0x0202, 0, 0)
    assert stopped == [1] and shown == [1]
    assert orb._wndproc(7, 0x0021, 0, 0) == 3                              # nunca le quita el foco a su ventana


def test_la_voz_alimenta_el_ritmo(jv, monkeypatch):
    N = importlib.import_module("nucleo.orbenativo114")
    monkeypatch.setitem(jv.settings, "orb_beat", True)
    monkeypatch.setattr(jv.socketio, "emit", lambda *a, **k: None)
    jv.ob110_play({"env": [.1, .9]})
    assert N.on114["env"] == [.1, .9] and N.on114["env_t0"] is not None


@pytest.mark.skipif(not __import__("sys").platform.startswith("win"), reason="la ventana de verdad solo existe en Windows")
def test_ventana_de_verdad_en_windows(jv, monkeypatch):
    """En Windows (la verificación de GitHub): crea el orbe nativo de verdad, lo pinta y lo cierra."""
    import ctypes
    import time as _t
    N = importlib.import_module("nucleo.orbenativo114")
    monkeypatch.setitem(jv.settings, "orb_native", True)
    monkeypatch.setitem(jv.settings, "orb_3d", True)
    closed = []
    orb = jv.on114_open(200, 200, lambda o: closed.append(o))
    assert orb is not None and orb.hwnd
    _t.sleep(.6)                                                            # unos cuadros
    u = ctypes.windll.user32
    ex = u.GetWindowLongW(orb.hwnd, -20)
    assert ex & 0x00080000 and ex & 0x08000000 and ex & 0x80               # LAYERED, NOACTIVATE, TOOLWINDOW
    from ctypes import wintypes
    r = wintypes.RECT()
    u.GetWindowRect(orb.hwnd, ctypes.byref(r))
    n = round(OF.ORB * orb.scale)
    assert (r.right - r.left, r.bottom - r.top) == (n, n)                   # solo el orbe, nada más
    assert orb.painter is not None and orb.painter.style3d
    orb.destroy()
    orb.thread.join(5)
    assert closed == [orb] and not orb.thread.is_alive()
    assert N.on114["n"] >= 1
