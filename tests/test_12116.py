"""Pruebas de la 12.116: las habilidades del orbe (avisos, temporizador, micrófono, red, batería, resultado, figuras,
tamaño, pantalla completa, menú radial y no molestar)."""
import importlib
import sys
import time
import types

import pytest

np = pytest.importorskip("numpy")
import orbenativo as ON
import orbeflot as OF

PAL = OF.COLORS["aurora"]


def _f(ex, style3d=True, n=120, mode="idle"):
    pa = ON.Painter(n, PAL, style3d)
    return np.frombuffer(pa.frame(1.3, mode, 0, 0, 0, ex), np.uint8).reshape(n, n, 4).astype(int)


def _rgb(f):
    return f[..., [2, 1, 0]]


def test_cada_extra_cambia_el_orbe_y_nunca_hay_recuadro():
    base = _f({})
    cases = [dict(notices=3), dict(timer=.6), dict(mic="off"), dict(mic="err"), dict(net_off=True), dict(battery_low=True),
             dict(result=("ok", .7)), dict(result=("err", .7)), dict(dim=True)]
    for ex in cases:
        f = _f(ex)
        assert np.abs(f - base).sum() > 2000, ex                                # se nota
        assert f[0, 0, 3] == f[-1, -1, 3] == 0 and (f[:2, :, 3] == 0).all()     # las esquinas, transparentes
        assert (f[..., :3].max(-1) <= f[..., 3]).all()                          # premultiplicado


def test_colores_de_cada_aviso():
    ok, err = _f(dict(result=("ok", .8))), _f(dict(result=("err", .8)))
    assert _rgb(ok)[..., 1].sum() > _rgb(err)[..., 1].sum() and _rgb(err)[..., 0].sum() > _rgb(ok)[..., 0].sum()
    off = _f(dict(mic="off"))
    rgb = _rgb(off)[60, 60]
    assert max(rgb) - min(rgb) < 30                                             # en pausa: gris
    red = _rgb(_f(dict(mic="err")))[60, 60]
    assert red[0] > red[2]                                                      # con falla: rojo
    assert _f(dict(dim=True))[..., 3].sum() < _f({})[..., 3].sum()             # no molestar: más tenue


def test_temporizador_anillo_y_color():
    full, low = _f(dict(timer=.95)), _f(dict(timer=.05))
    assert (full[..., 3] > 100).sum() > (low[..., 3] > 100).sum()               # se va vaciando
    assert ON.timer_color(.5) is None and ON.timer_color(.1) == ON.WARN and ON.timer_color(.02) == ON.RED


def test_figuras_con_particulas():
    pts = ON.shape_points(ON.shape_mask("text", "7:05"))
    assert pts.shape == (ON.SHAPE_POINTS, 2) and np.abs(pts).max() <= 1.01
    for icon in ("sol", "luna", "nube", "lluvia", "tormenta"):
        assert ON.shape_points(ON.shape_mask("icon", icon)) is not None
    sphere = _f({})
    fig = _f(dict(shape=(pts, 1.0)))
    assert np.abs(fig - sphere).sum() > 50000
    left = fig[:, 8:30, :3].sum()                                               # el texto sale de la esfera hacia los lados
    assert left > sphere[:, 8:30, :3].sum() * 1.15                            # (la letra cambia según el equipo)
    assert ON.shape_mix(0) == 0 and ON.shape_mix(ON.SHAPE_IN + 1) == 1 and ON.shape_mix(99) is None
    assert ON.weather_icon("En Cali hay 28 grados, lluvia ligera") == "lluvia" and ON.weather_icon("cielo despejado") == "sol"
    assert ON.weather_icon("tormenta eléctrica") == "tormenta" and ON.weather_icon("parcialmente nublado") == "nube"
    assert ON.weather_temp("En Cali hay 28 grados, nublado") == "28°" and ON.weather_temp("sin datos") == ""


def test_resultado_de_la_respuesta():
    assert ON.result_kind("Listo, apagué el wifi.") == "ok" and ON.result_kind("✅ Hecho.") == "ok"
    assert ON.result_kind("No pude abrir Word.") == "err" and ON.result_kind("Lo siento, no encontré eso") == "err"
    assert ON.result_kind("La capital de Francia es París.") is None


def test_menu_radial():
    lay = ON.menu_layout(150, 1.25)
    M, btns = lay
    assert len(btns) == len(ON.MENU) and M > 150 * 1.8
    for i, (x, y, r) in enumerate(btns):
        assert ON.menu_hit(lay, x, y) == i and r < M / 2
    assert ON.menu_hit(lay, M / 2, M / 2) is None                               # el centro (el orbe) no es un botón
    layer = ON.menu_layer(M, btns, 1.25, PAL, hover=1)
    assert layer.shape == (M, M, 4) and layer[..., 3].max() > .9 and layer[0, 0, 3] == 0
    orb = ON.Painter(150, PAL, True).frame(1, "idle")
    out = np.frombuffer(ON.compose_menu(orb, 150, layer), np.uint8).reshape(M, M, 4)
    assert out[M // 2, M // 2, 3] > 200 and out[0, 0, 3] == 0


def test_frases():
    p = OF.parse
    assert p("muestrame la hora en el orbe") == ("figura", "hora") and p("el clima en el orbe") == ("figura", "clima")
    assert p("orbe mas grande") == ("tamano", 1) and p("achica el orbe") == ("tamano", -1) and p("orbe tamano normal") == ("tamano", 0)
    assert p("que hora es") is None and p("como esta el clima") is None
    assert OF.next_size(1.0, 1) == 1.2 and OF.next_size(1.8, 1) == 1.8 and OF.next_size(.6, -1) == .6 and OF.next_size(1.4, 0) == 1.0


def test_voz_tamano_y_figura(jv, ask, monkeypatch):
    M = importlib.import_module("nucleo.orbe89")
    monkeypatch.setattr(jv, "save_settings_file", lambda: None)
    monkeypatch.setitem(jv.settings, "orb_size", 1.0)
    ask("orbe más grande")
    assert jv.settings["orb_size"] == 1.2
    ask("orbe tamaño normal")
    assert jv.settings["orb_size"] == 1.0
    monkeypatch.setitem(jv.settings, "orb_float", False)
    who, msg = ask("muéstrame la hora en el orbe")
    assert "muéstrame el orbe" in msg
    shown = []
    orb = types.SimpleNamespace(show_shapes=lambda s: shown.append(len(s)), half=lambda: 75, menu=None, hold_still=lambda: False)
    monkeypatch.setitem(M.of89, "native", orb)
    try:
        who, msg = ask("muéstrame la hora en el orbe")
        assert shown == [1] and msg.startswith("Son las")
        monkeypatch.setattr(jv, "weather_text", lambda *a, **k: "En Cali hay 27 grados, lluvia ligera.")
        who, msg = ask("el clima en el orbe")
        assert shown == [1, 2] and "27 grados" in msg
    finally:
        M.of89["native"] = None


def _native(jv, monkeypatch):
    N = importlib.import_module("nucleo.orbenativo114")
    orb = N.NativeOrb()
    orb.hwnd, orb.scale = 7, 1.0
    return N, orb


def test_extras_del_estado(jv, monkeypatch):
    N, orb = _native(jv, monkeypatch)
    monkeypatch.setattr(jv, "notices_unread", lambda: 4)
    monkeypatch.setitem(jv.settings, "mic_enabled", False)
    monkeypatch.setitem(jv.state, "net", "offline")
    monkeypatch.setattr(jv, "dnd_reason", lambda: "clase")
    monkeypatch.setattr(N, "_battery_low", lambda: True)
    monkeypatch.setattr(N, "on116_fullscreen", lambda: False)
    now = time.time()
    with jv.timers_lock:
        jv.timers["zz"] = {"label": "prueba", "end": now + 30, "total": 120}
    try:
        ex = orb._extras(now, "idle")
    finally:
        with jv.timers_lock:
            jv.timers.pop("zz", None)
    assert ex["notices"] == 4 and ex["mic"] == "off" and ex["net_off"] and ex["battery_low"] and ex["dim"]
    assert abs(ex["timer"] - .25) < .02 and orb.hold_still() is True
    orb.show_shapes([ON.shape_points(ON.shape_mask("text", "1:00"))])
    assert "shape" in orb._extras(time.time() + .3, "idle")


def test_resultado_y_menu_con_el_raton(jv, monkeypatch):
    N, orb = _native(jv, monkeypatch)
    jv.orb_feed.update(seq=jv.orb_feed["seq"] + 1, msg="No pude abrir eso.", role="assistant")
    orb._state()
    assert orb.result and orb.result[0] == "err"

    class U:
        def __getattr__(self, name):
            return lambda *a: 1
    import ctypes
    monkeypatch.setattr(ctypes, "windll", types.SimpleNamespace(user32=U(), gdi32=U(), kernel32=U()), raising=False)
    orb._wndproc(7, 0x0205, 0, 0)                                               # clic derecho: abre el menú
    assert orb.menu is not None
    lay = ON.menu_layout(120, 1.0)
    orb.menu["layout"] = lay
    done = []
    monkeypatch.setattr(N, "on116_menu_action", lambda name, o=None: done.append(name))
    x, y, _ = lay[1][3]                                                         # «Hora»
    orb._wndproc(7, 0x0201, 0, (int(y) << 16) | int(x))
    assert done == ["hora"] and orb.menu is None
    orb._wndproc(7, 0x0205, 0, 0)
    orb.menu["layout"] = lay
    orb._wndproc(7, 0x0201, 0, (int(lay[0] / 2) << 16) | int(lay[0] / 2))       # clic en el centro: cierra sin hacer nada
    assert done == ["hora"] and orb.menu is None
    orb.win_n = 0
    assert orb.half() == 60


def test_acciones_del_menu(jv, monkeypatch):
    N = importlib.import_module("nucleo.orbenativo114")
    calls = []
    monkeypatch.setattr(N.threading, "Thread", lambda target, daemon, name: types.SimpleNamespace(start=target))
    monkeypatch.setattr(jv, "hud_show", lambda *a, **k: calls.append("panel"))
    monkeypatch.setattr(jv, "toggle_mic", lambda src: calls.append(("mic", src)))
    monkeypatch.setattr(jv, "submit_command", lambda text, src: calls.append((text, src)))
    monkeypatch.setattr(jv, "of_close", lambda: calls.append("close"))
    monkeypatch.setattr(jv, "save_settings_file", lambda: None)
    monkeypatch.setitem(jv.settings, "orb_float", True)
    for name in ("panel", "mic", "captura", "quitar"):
        N.on116_menu_action(name, None)
    assert calls == ["panel", ("mic", "orbe"), ("toma una captura de pantalla", "orbe"), "close", "panel"]
    assert jv.settings["orb_float"] is False


@pytest.mark.skipif(not sys.platform.startswith("win"), reason="la ventana de verdad solo existe en Windows")
def test_menu_y_tamano_de_verdad_en_windows(jv, monkeypatch):
    import ctypes
    from ctypes import wintypes
    monkeypatch.setitem(jv.settings, "orb_native", True)
    monkeypatch.setitem(jv.settings, "orb_size", 1.4)
    orb = jv.on114_open(300, 300)
    assert orb is not None
    try:
        time.sleep(.5)
        u = ctypes.windll.user32
        r = wintypes.RECT()
        u.GetWindowRect(orb.hwnd, ctypes.byref(r))
        n = round(OF.ORB * orb.scale * 1.4)
        assert r.right - r.left == n
        cx = r.left + n / 2
        u.PostMessageW(orb.hwnd, 0x0205, 0, 0)                                  # clic derecho: el menú
        time.sleep(.6)
        u.GetWindowRect(orb.hwnd, ctypes.byref(r))
        M = ON.menu_layout(n, orb.scale)[0]
        assert r.right - r.left == M and abs((r.left + M / 2) - cx) <= 1       # creció alrededor del mismo centro
        orb.show_shapes([ON.shape_points(ON.shape_mask("text", "9:41"))])
        time.sleep(.4)
        assert isinstance(jv.on116_fullscreen(), bool)
    finally:
        orb.destroy()
        orb.thread.join(5)
