"""Pruebas de la 12.92: el HUD (y el orbe) sin botón en la barra de tareas."""
import ctypes
import importlib


class _U32:
    def __init__(self, ex=0x40000, visible=True):
        self.ex, self.visible, self.calls = ex, visible, []

    def GetWindowLongW(self, h, i):
        return self.ex

    def SetWindowLongW(self, h, i, v):
        self.ex = v
        self.calls.append(("style", v))

    def SetWindowPos(self, *a):
        self.calls.append(("pos", a[-1]))

    def IsWindowVisible(self, h):
        return self.visible

    def ShowWindow(self, h, n):
        self.calls.append(("show", n))

    def FindWindowW(self, cls, title):
        return 77


def _fake(monkeypatch, u32):
    monkeypatch.setattr(ctypes, "windll", type("W", (), {"user32": u32})(), raising=False)


def test_quita_el_boton_al_instante(jv, monkeypatch):
    V = importlib.import_module("nucleo.ventanas")
    u = _U32()
    _fake(monkeypatch, u)
    asked = []
    monkeypatch.setattr(jv, "_taskbar_tab", lambda h, show: asked.append((h, show)) or True)
    jv.set_no_taskbar(77, True)
    assert u.ex & 0x80 and not u.ex & 0x40000                   # ventana de herramienta, sin «app window»
    assert asked == [(77, False)]                               # y se le pide a Windows quitar el botón ya
    assert not any(c[0] == "show" for c in u.calls)
    assert V.set_no_taskbar is jv.set_no_taskbar


def test_si_windows_no_deja_esconde_y_muestra(jv, monkeypatch):
    u = _U32()
    _fake(monkeypatch, u)
    monkeypatch.setattr(jv, "_taskbar_tab", lambda h, show: False)
    jv.set_no_taskbar(77, True)
    assert [c[1] for c in u.calls if c[0] == "show"] == [0, 8]  # esconder y mostrar sin quitar el foco


def test_apagarlo_devuelve_el_boton(jv, monkeypatch):
    u = _U32(ex=0x80)
    _fake(monkeypatch, u)
    asked = []
    monkeypatch.setattr(jv, "_taskbar_tab", lambda h, show: asked.append(show) or True)
    jv.set_no_taskbar(77, False)
    assert not u.ex & 0x80 and asked == [True]


def test_hud_y_ajuste(jv, monkeypatch):
    u = _U32()
    _fake(monkeypatch, u)
    monkeypatch.setattr(jv, "IS_WIN", True)
    got = []
    monkeypatch.setattr(jv, "set_no_taskbar", lambda h, on=True: got.append((h, on)))
    monkeypatch.setitem(jv.settings, "hud_hide_taskbar", True)
    jv._apply_tool_window(again=False)
    assert got == [(77, True)]
    calls = []
    monkeypatch.setattr(jv, "_apply_tool_window", lambda *a, **k: calls.append(1))
    monkeypatch.setattr(jv, "save_settings_file", lambda: None)
    jv.apply_settings({"hud_hide_taskbar": False})
    assert calls == [1]


def test_el_orbe_tambien(jv, monkeypatch):
    M = importlib.import_module("nucleo.orbe89")
    u = _U32()
    _fake(monkeypatch, u)
    monkeypatch.setattr(M, "_of_hwnd", lambda: 5)
    got = []
    monkeypatch.setattr(jv, "set_no_taskbar", lambda h, on=True: got.append((h, on)))
    M._of_style()
    assert got == [(5, True)] and u.ex & 0x08000000
