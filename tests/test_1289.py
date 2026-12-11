"""Pruebas de la 12.89: el orbe flotante."""
import importlib
import math

import orbeflot as OF

AREA = (0, 0, 1920, 1040)


def _of():
    return importlib.import_module("nucleo.orbe89")


def test_frases():
    assert OF.parse("modo orbe") == ("on",) and OF.parse("activa el orbe flotante") == ("on",)
    assert OF.parse("muestrame el orbe") == ("on",) and OF.parse("conviertete en orbe") == ("on",)
    assert OF.parse("quita el orbe") == ("off",) and OF.parse("desactiva el modo orbe") == ("off",)
    assert OF.parse("orbe sigueme") == ("modo", "sigue") and OF.parse("que el orbe me siga") == ("modo", "sigue")
    assert OF.parse("orbe quieto") == ("modo", "fijo") and OF.parse("deja el orbe fijo") == ("modo", "fijo")
    assert OF.parse("orbe al borde") == ("modo", "borde")
    assert OF.parse("orbe violeta") == ("color", "violeta") and OF.parse("pon el orbe de color verde") == ("color", "esmeralda")
    assert OF.parse("cambia el color del orbe a dorado") == ("color", "dorado")
    # «sígueme» o «deja de seguirme» a secas solo si el orbe está encendido
    assert OF.parse("sigueme") is None and OF.parse("sigueme", True) == ("modo", "sigue")
    assert OF.parse("deja de seguirme") is None and OF.parse("deja de seguirme", True) == ("modo", "fijo")
    for t in ("vuelve al orbe", "orbe", "que es un orbe", "orbe azulado lindo", "quedate quieto", "orbe pizza"):
        assert OF.parse(t, True) is None, t


def test_forma_y_lados():
    r = OF.regions("der", 100, False)
    assert len(r) == 1 and r[0][0] == "elipse" and r[0][1] == 0
    r = OF.regions("izq", 100, True, 1.25)
    assert r[0][1] == round((OF.PANEL_W + OF.GAP) * 1.25) and r[1][0] == "redondeado" and r[1][1] == 0
    l, t, rr, b = OF.panel_local("der", 2000)                  # nunca más alto que la ventana
    assert t == 0 and b == OF.WIN_H and l == OF.ORB + OF.GAP
    assert OF.choose_side(200, AREA) == "der" and OF.choose_side(1880, AREA) == "izq"
    assert OF.choose_side(960, AREA, current="izq") == "izq"     # si cabe donde está, no salta
    x, y = OF.win_pos(500, 500, "izq", 1.5)                      # el centro del orbe queda donde se pidió
    ox, oy = OF.orb_local("izq")
    assert math.dist((x + (ox + OF.ORB / 2) * 1.5, y + (oy + OF.ORB / 2) * 1.5), (500, 500)) <= 1


def test_seguir_sin_estorbar():
    c = (1000, 500)
    assert OF.follow_target((1100, 550), c, AREA) == c         # cerca: no se mueve (se le puede hacer clic)
    tx, ty = OF.follow_target((300, 200), c, AREA)
    assert (tx, ty) == (300 + OF.OFFSET, 200 + OF.OFFSET)
    tx, ty = OF.follow_target((1910, 1030), (200, 200), AREA)   # en la esquina: va al otro lado y no se sale
    assert tx < 1910 and ty < 1030 and tx <= AREA[2] - OF.ORB / 2 and ty <= AREA[3] - OF.ORB / 2
    pos, chase = (200.0, 200.0), False                          # se acerca suave y llega (no se queda a medio camino)
    for _ in range(200):
        pos, chase = OF.next_center(pos, (1500, 800), AREA, 1, "sigue", False, False, None, chase)
    assert math.dist(pos, (1500 + OF.OFFSET, 800 + OF.OFFSET)) < 2 and not chase
    pos2, _ = OF.next_center(pos, (1520, 790), AREA, 1, "sigue", False, False)   # ya cerca: quieto para el clic
    assert pos2 == pos
    assert OF.next_center((300, 300), (1500, 800), AREA, 1, "sigue", False, True) == ((300, 300), False)   # con el panel abierto, quieto


def test_fijo_y_borde():
    p = (500.0, 500.0)
    for _ in range(200):
        p, _ = OF.next_center(p, (0, 0), AREA, 1, "fijo", False, False, (900, 300))
    assert math.dist(p, (900, 300)) < 1
    hid = OF.edge_center(AREA, 400)
    out = OF.edge_center(AREA, 400, out=True)
    assert hid[0] > AREA[2] - OF.ORB / 2 and out[0] + OF.ORB / 2 <= AREA[2]
    p = (1800.0, 400.0)
    for _ in range(200):
        p, _ = OF.next_center(p, (0, 0), AREA, 1, "borde", True, False)
    assert math.dist(p, out) < 1
    assert OF.start_center(AREA)[0] < AREA[2] and OF.parse_pos("12,-30") == (12, -30) and OF.parse_pos("x") is None


def test_texto_del_panel():
    assert OF.bubble_text("**Hola**, profesor.") == "Hola, profesor."
    txt = OF.bubble_text("Uno dos. " * 100, 120)
    assert len(txt) <= 125 and txt.endswith("…")
    assert "```" not in OF.bubble_text("Mire:\n```visual\n{\"tipo\":\"x\"}\n```\nListo.")


def test_por_voz_sin_ventana(jv, ask, monkeypatch):
    M = _of()
    monkeypatch.setattr(jv, "save_settings_file", lambda: None)
    monkeypatch.setitem(jv.settings, "orb_float", False)
    monkeypatch.setitem(jv.settings, "orb_mode", "sigue")
    monkeypatch.setitem(jv.settings, "orb_color", "aurora")
    monkeypatch.setattr(jv, "webview", None)
    who, msg = ask("Jarvis, modo orbe")
    assert "navegador" in msg and jv.settings["orb_float"] is True and M.of89["win"] is None
    ask("orbe violeta")
    assert jv.settings["orb_color"] == "violeta"
    ask("orbe al borde")
    assert jv.settings["orb_mode"] == "borde"
    who, msg = ask("quita el orbe")
    assert "quité el orbe" in msg and jv.settings["orb_float"] is False
    assert ask("sígueme")[1] != "" and jv.settings["orb_mode"] == "borde"   # apagado: «sígueme» no es del orbe


def test_abre_la_ventana(jv, ask, monkeypatch):
    M = _of()
    made = []

    class Ev:
        def __iadd__(self, f):
            return self

    class Win:
        events = type("E", (), {"shown": Ev(), "closed": Ev()})()

        def destroy(self):
            made.append("destroy")

    class WV:
        @staticmethod
        def create_window(title, url, **k):
            made.append((title, url, k.get("on_top"), k.get("focus")))
            return Win()
    monkeypatch.setattr(jv, "save_settings_file", lambda: None)
    monkeypatch.setitem(jv.settings, "orb_float", False)
    monkeypatch.setattr(jv, "webview", WV)
    monkeypatch.setitem(jv.hud, "window", object())
    hidden = []
    monkeypatch.setattr(jv, "hud_hide", lambda: hidden.append(1))
    monkeypatch.setattr(jv, "hud_show", lambda *a, **k: hidden.append(0))
    try:
        who, msg = ask("activa el orbe flotante")
        assert made and made[0][0] == M.OF_TITLE and "/orbe" in made[0][1] and made[0][2] is True and made[0][3] is False
        assert "Manténgalo presionado" in msg and hidden == [1]
        ask("modo orbe")                                       # ya abierto: no abre otro
        assert len([m for m in made if m != "destroy"]) == 1
        ask("quita el orbe")
        assert "destroy" in made and M.of89["win"] is None and hidden[-1] == 0
    finally:
        M.of_close()


def test_pagina_y_eventos(jv, monkeypatch):
    M = _of()
    c = jv.app.test_client()
    html = c.get("/orbe?solid=1").get_data(as_text=True)
    assert 'id="orb"' in html and "orb_panel" in html and "ptt" in html and "#04090f" in html
    assert c.get("/orbe", environ_base={"REMOTE_ADDR": "10.0.0.8"}).status_code == 403
    shaped = []
    monkeypatch.setattr(M, "_of_shape", lambda: shaped.append(dict(M.of89)))
    M.of_on_panel({"show": True, "h": "140"})
    assert M.of89["panel"] and M.of89["panel_h"] == 140 and shaped
    M.of_on_panel({"show": False, "h": "x"})
    assert not M.of89["panel"] and M.of89["panel_h"] == 120
    monkeypatch.setattr(jv, "chat_buffer", [{"role": "jarvis", "text": "**Mañana** hay clase."}, {"role": "user", "text": "gracias"}])
    assert M.of_on_do({"op": "text"}) == {"text": "Mañana hay clase."}


def test_ajustes(jv):
    assert jv.DEFAULT_SETTINGS["orb_float"] is False and jv.DEFAULT_SETTINGS["orb_mode"] == "sigue"
    for k, ok, bad in (("orb_mode", "borde", "volando"), ("orb_color", "fuego", "negro")):
        assert jv._validate(k, ok) == ok
        try:
            jv._validate(k, bad)
            raise AssertionError(k)
        except ValueError:
            pass


def test_monitor_que_manda():
    """«sigue»: el del puntero (pasa de pantalla con usted). «borde»: el de la parte que asoma, no la que queda fuera."""
    cur, center = (2500, 400), (1900, 300)
    assert OF.area_anchor("sigue", cur, center, None) == cur
    assert OF.area_anchor("fijo", cur, center, (800, 200)) == (800, 200)
    assert OF.area_anchor("fijo", cur, center, None) == center
    edge = OF.edge_center(AREA, 300)                           # asomado: el centro queda pasado el borde
    assert edge[0] > AREA[2] and OF.area_anchor("borde", cur, edge, None)[0] < AREA[2]
    assert OF.area_anchor("borde", cur, None, None) == cur


def test_avisos_van_al_orbe(jv, monkeypatch):
    M = _of()
    shown, sent = [], []
    monkeypatch.setattr(jv, "hud_show", lambda *a, **k: shown.append(1))
    monkeypatch.setattr(jv.socketio, "emit", lambda ev, *a, **k: sent.append(ev))
    monkeypatch.setitem(M.of89, "win", None)
    jv.hud_attention()
    assert shown == [1] and "orb_attention" not in sent         # sin orbe: el HUD, como siempre
    monkeypatch.setitem(M.of89, "win", object())
    jv.hud_attention()
    assert shown == [1] and "orb_attention" in sent             # con orbe: destella el orbe, el HUD no salta


def test_ningun_aviso_automatico_abre_el_hud():
    """Las alarmas, temporizadores, calendario, notas y mensajes proactivos pasan por hud_attention."""
    import os
    import re
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    checks = {"jarvis.py": r"alarm_last\[\"t\"\] = time.time\(\)\s+hud_attention\(\)",
              "nucleo/temporizadores.py": r"for d in due:\s+J.hud_attention\(\)",
              "nucleo/funciones70.py": r"proactivo.said\(.*\)\s+J.hud_attention\(\)",
              "nucleo/personal.py": r"due_alerts\(before_min=J.settings\[\"calendar_notice_min\"\]\):\s+J.hud_attention\(\)"}
    for f, rx in checks.items():
        with open(os.path.join(root, f), encoding="utf-8") as fh:
            assert re.search(rx, fh.read()), f


def test_arranque(jv, monkeypatch):
    M = _of()
    hid = []
    monkeypatch.setattr(jv, "hud_hide", lambda: hid.append(1))
    monkeypatch.setitem(jv.settings, "orb_float", True)
    monkeypatch.setattr(M, "of_start", lambda: False)         # si el orbe no abre, el HUD se queda
    M.of_boot()
    assert hid == []
    monkeypatch.setattr(M, "of_start", lambda: True)
    M.of_boot()
    assert hid == [1]


def test_movimiento_con_dos_monitores(jv, monkeypatch):
    """Simula Windows: dos monitores (el segundo a la derecha, 125 %). En «sigue» el orbe pasa al monitor del puntero;
    en «borde» se queda en el borde del suyo (la parte escondida no lo hace saltar al otro monitor)."""
    import threading
    import time
    M = _of()
    A, B = (0, 0, 1920, 1040), (1920, 0, 3840, 1040)
    st = {"cur": (3000, 500), "pos": None}
    monkeypatch.setattr(jv, "IS_WIN", True)
    monkeypatch.setattr(M, "_of_hwnd", lambda: 1)
    monkeypatch.setattr(M, "_of_cursor", lambda: st["cur"])
    monkeypatch.setattr(M, "_of_area", lambda p: A if p[0] < 1920 else B)
    monkeypatch.setattr(M, "_of_rect", lambda h: (0, 0, round(OF.WIN_W * 1.25), round(OF.WIN_H * 1.25)))
    monkeypatch.setattr(M, "_of_move", lambda x, y: st.update(pos=(x, y)))
    monkeypatch.setattr(M, "_of_shape", lambda: None)
    monkeypatch.setattr(jv.socketio, "emit", lambda *a, **k: None)
    monkeypatch.setitem(jv.settings, "orb_pos", "")

    def run(mode, secs):
        monkeypatch.setitem(jv.settings, "orb_mode", mode)
        M.of89["stop"].clear()
        th = threading.Thread(target=M._of_loop, daemon=True)
        th.start()
        time.sleep(secs)
        M.of89["stop"].set()
        th.join(2)

    M.of89.update(center=(500.0, 500.0), side="der", panel=False, drag=None, chase=False, last_pos=None)
    run("sigue", 1.6)
    cx, cy = M.of89["center"]
    assert 1920 < cx < 3840 and abs(cx - (3000 + OF.OFFSET * 1.25)) < 6, M.of89["center"]
    assert abs(M.of89["scale"] - 1.25) < .01 and st["pos"] is not None
    M.of89.update(center=(1700.0, 500.0), chase=False)
    run("borde", 1.6)
    cx, _ = M.of89["center"]
    assert abs(cx - OF.edge_center(A, 500, 1.25)[0]) < 3, M.of89["center"]   # en el borde de SU monitor
