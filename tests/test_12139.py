"""12.139: gestos con la mano, el candado que reconoce al dueño, ventanas y volumen por nombre, y fondo por tema."""
import json
import os
import re
import sys
import threading
import time

import numpy as np
import pytest

import acomoda as AC
import aprobaciones
import candado as LK
import caraid as CI
import manosvista as MV
import puente as PU
from test_12128 import espera, si

WIN = sys.platform == "win32"
VIS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "recursos", "vision")


@pytest.fixture(autouse=True)
def _limpio139(jv, monkeypatch, tmp_path):
    antes = list(aprobaciones.items)
    aprobaciones.items[:] = []
    CI.configure(str(tmp_path))
    monkeypatch.setattr(jv, "apply_settings", lambda d: jv.settings.update(d))
    monkeypatch.setattr(jv, "save_settings_file", lambda: None)
    for k, v in (("lock_active", False), ("lock_pin_hash", ""), ("face_guard", False)):
        monkeypatch.setitem(jv.settings, k, v)
    jv.vs139.update(gestos=False, guardia=False, pausa=0.0, quiere=0.0, mio=False, abre=None)
    yield
    jv.vs139.update(gestos=False, guardia=False)
    if jv.vs139["th"]:
        jv.vs139["th"].join(5)
    jv.vs139.update(abre=None)
    jv.ac139["b"] = None
    CI.data["huellas"] = []
    aprobaciones.items[:] = antes


# ============================================================================ GESTOS
def mano(dedos=(1, 1, 1, 1), pulgar=1, x=0.5, y=0.5, alto=0.12, giro=0.0, pulgar_vertical=0):
    """Una mano de mentira: la muñeca abajo y los dedos hacia arriba. dedos: índice, medio, anular, meñique estirados o doblados."""
    m = np.zeros((21, 2))
    base = [(-.45, -.95), (0, -1.0), (.35, -.95), (.65, -.8)]
    for i, (bx, by) in enumerate(base):
        k = 5 + 4 * i
        m[k] = (bx, by)
        for j, q in enumerate((.45, .7, .95) if dedos[i] else (.3, .05, -.1)):
            m[k + 1 + j] = (bx, by - q)
    m[1], m[2], m[3], m[4] = (-.3, -.2), (-.6, -.45), (-.95, -.65), (-1.25, -.8)
    if not pulgar:
        m[3], m[4] = (-.4, -.6), (-.1, -.65)
    if pulgar_vertical:
        m[2], m[3], m[4] = (-.5, -.6), (-.5, -.6 - .5 * pulgar_vertical), (-.5, -.6 - 1.2 * pulgar_vertical)
        if pulgar_vertical > 0:
            m[4] = (-.5, -1.9)
        else:
            m[4], m[3] = (-.5, .8), (-.5, .2)
    c, s = np.cos(giro), np.sin(giro)
    return m @ np.array([[c, s], [-s, c]]) * alto + (x, y)


def test_poses():
    assert MV.pose(mano()) == "abierta" and MV.pose(mano(giro=.5)) == "abierta" and MV.pose(mano((0, 0, 0, 0), 0)) == "puno"
    assert MV.pose(mano((1, 1, 0, 0), 0)) == "dos" and MV.pose(mano((1, 0, 0, 0), 0)) == "" and MV.pose(mano(alto=.03)) == ""      # lejos: no cuenta


def pasa(lector, cuadros, t0=100.0, dt=.08):
    out = []
    for i, m in enumerate(cuadros):
        g = lector.ve(m, t0 + i * dt)
        if g:
            out.append(g)
    return out


def test_barrido_pasa_la_diapositiva_una_vez():
    ida = [mano(x=.3 + .08 * i) for i in range(6)]
    assert pasa(MV.Lector(), ida + [mano(x=.7)] * 3) == ["izquierda"] and pasa(MV.Lector(), ida[::-1]) == ["derecha"]
    assert pasa(MV.Lector(), ida + [mano(x=.7)] * 40) == ["izquierda"]                                  # dejar la mano ahí no es otro gesto
    assert pasa(MV.Lector(), [mano(x=.4 + .012 * i) for i in range(25)]) in ([], ["abierta"])           # despacio: no pasa nada
    assert pasa(MV.Lector(), [mano(x=.3 + .08 * i, y=.2 + .1 * i) for i in range(6)]) == [] and pasa(MV.Lector(), [mano((0, 0, 0, 0), 0, x=.3 + .08 * i) for i in range(6)]) == []


def test_sostener_cuenta_una_vez_y_el_volumen_sigue():
    assert pasa(MV.Lector(), [mano()] * 60) == ["abierta"] and pasa(MV.Lector(), [mano()] * 6) == []
    assert pasa(MV.Lector(), [mano()] * 6 + [mano((0, 0, 0, 0), 0)] * 20) == ["puno"]
    assert pasa(MV.Lector(), [mano()] * 20 + [None] * 10 + [mano()] * 20) == ["abierta", "abierta"]
    arr = mano((0, 0, 0, 0), 1, pulgar_vertical=1)
    assert MV.pose(arr) == "arriba" and MV.pose(mano((0, 0, 0, 0), 1, pulgar_vertical=-1)) == "abajo"
    assert len(pasa(MV.Lector(), [arr] * 40)) >= 3


def test_los_gestos_hacen_lo_suyo(jv, monkeypatch):
    hecho = []
    sk = lambda n: type("S", (), {"run": lambda self, a: hecho.append((n, a["accion"]))})()      # noqa: E731
    for n in ("presentacion", "multimedia", "volumen"):
        monkeypatch.setitem(jv.skills.REGISTRY, n, sk(n))
    monkeypatch.setattr(jv, "stop_speech", lambda **k: hecho.append("callar"))
    monkeypatch.setattr(jv, "activate_listening", lambda *a, **k: hecho.append("oye"))
    monkeypatch.setattr(jv, "card", lambda *a, **k: None)
    for g in ("izquierda", "derecha", "abierta", "puno", "dos", "arriba"):
        jv.vs139_gesto(g)
    assert hecho == [("presentacion", "siguiente"), ("presentacion", "anterior"), ("multimedia", "pausar"), ("presentacion", "negro"), "oye", ("volumen", "subir")]
    hecho.clear()
    jv.tts_playing.set()
    try:
        jv.vs139_gesto("abierta")
    finally:
        jv.tts_playing.clear()
    monkeypatch.setitem(jv.alto124, "on", True)
    jv.vs139_gesto("izquierda")
    assert hecho == ["callar"]


class Cam:
    """Una cámara de mentira: entrega siempre la misma imagen y anota si la soltaron."""
    abiertas = 0

    def __init__(self, img=None):
        self.img = np.zeros((480, 640, 3), np.uint8) if img is None else img
        Cam.abiertas += 1

    def read(self):
        return True, self.img

    def release(self):
        Cam.abiertas -= 1


def test_prender_apagar_y_ceder_la_camara(jv, ask, monkeypatch):
    Cam.abiertas = 0
    vistos = []
    monkeypatch.setattr(MV, "cargar", lambda d: None)
    monkeypatch.setattr(MV, "mira", lambda img, **k: vistos.append(1))
    jv.vs139["abre"] = Cam
    assert "siguiente diapositiva" in ask("¿qué gestos entiendes?")[1] and "encendidos" in ask("activa los gestos")[1]
    assert espera(lambda: vistos and Cam.abiertas == 1)
    jv.vs139_cede(1)
    assert Cam.abiertas == 0                                                 # la soltó antes de volver
    assert espera(lambda: Cam.abiertas == 1)
    assert "apagué" in ask("apaga los gestos")[1] and espera(lambda: Cam.abiertas == 0)
    assert "no estaban" in ask("apaga los gestos")[1]


def test_los_modelos_de_verdad_cargan_y_no_ven_manos_donde_no_hay():
    MV.cargar(VIS)
    assert MV._anclas().shape == (2016, 2)
    rng = np.random.default_rng(1)
    assert MV.mira(rng.integers(0, 255, (480, 640, 3), np.uint8)) is None and MV.mira(np.full((360, 640, 3), 200, np.uint8)) is None
    r = MV.mano(np.full((480, 640, 3), 120, np.uint8), (np.array([200., 200, 300, 300]), np.array([[250., 300], [220, 220], [250, 210], [270, 215], [290, 225], [215, 280], [205, 260]])), 0.0)
    assert r.shape == (21, 2)
    CI.cargar(VIS)
    assert CI.caras(np.full((480, 640, 3), 90, np.uint8)) == []


# ============================================================================ LA CARA
def huella(sem, ruido=0.0, de=None):
    r = np.random.default_rng(sem)
    v = (de if de is not None else 0) + r.normal(size=128) * (ruido if de is not None else 1)
    return (v / np.linalg.norm(v)).astype(np.float32)


YO = huella(1)


def test_solo_reconoce_al_dueno_y_solo_guarda_numeros(tmp_path):
    CI.guarda([huella(10 + i, .03, YO) for i in range(12)])
    assert CI.parecido(huella(50, .04, YO)) > .8 and all(CI.parecido(huella(s)) < CI.UMBRAL for s in range(100, 160))
    t = (tmp_path / "mi_cara.json").read_text()
    assert set(json.loads(t)) == {"huellas"}
    CI.configure(str(tmp_path))
    assert CI.hay() and CI.parecido(YO) > .8 and CI.borra() and not CI.hay() and CI.parecido(YO) == -1
    assert CI.sirve(YO, []) and not CI.sirve(YO, [YO]) and not CI.sirve(huella(7), [YO, huella(3, .03, YO)])


def test_guardia_con_calma():
    g = CI.Guardia(60)
    assert [g.mira(True, 0), g.mira(True, 2), g.mira(True, 4)] == ["", "eres", ""]
    assert g.mira(False, 6) == "" and g.mira(False, 60) == "" and g.mira(False, 65) == "ausente" and g.mira(False, 70) == ""


def test_candado_se_cierra_solo_y_solo_abre_lo_suyo(jv, monkeypatch):
    monkeypatch.setattr(jv, "card", lambda *a, **k: None)
    jv.vs139_presencia("ausente")
    assert not jv.lk_locked()                                                # sin PIN no se encierra a nadie
    jv.settings["lock_pin_hash"] = LK.make_hash("2468")
    jv.vs139_presencia("ausente")
    assert jv.lk_locked()
    jv.vs139_presencia("eres")
    assert not jv.lk_locked()
    jv.lk_set(True, "por voz")
    jv.vs139_presencia("eres")
    assert jv.lk_locked()                                                    # lo cerraste tú: la cara no lo abre sola
    jv.lk_set(False)
    jv.vs139_presencia("ausente")
    jv.lk_auto("proyector")
    jv.vs139_presencia("eres")
    assert jv.lk_locked()                                                    # y con el proyector abierto, tampoco


def test_aprender_la_cara_pide_el_pin(jv, ask, monkeypatch):
    dichos, abiertas, vista = [], [], [YO]
    monkeypatch.setattr(jv, "open_window", lambda p, t: abiertas.append(p))
    monkeypatch.setattr(jv, "notify", lambda t, o="": dichos.append(t))
    monkeypatch.setattr(CI, "cargar", lambda d: None)
    n = [0]

    def caras(img):
        n[0] += 1
        return [(huella(1000 + n[0], .03, vista[0]), 200.0)]
    monkeypatch.setattr(CI, "caras", caras)
    jv.vs139["abre"] = Cam
    assert "crea tu PIN" in ask("aprende mi cara")[1] and abiertas == ["/candado?nuevo=1"]
    jv.settings["lock_pin_hash"] = LK.make_hash("2468")
    assert "Primero necesito conocerte" in ask("bloquéate cuando no me veas")[1]
    assert "Escribe tu PIN" in ask("aprende mi cara")[1] and jv.lk_locked() and not CI.hay()
    assert not jv.lk_try("1111")[0] and not CI.hay()
    assert jv.lk_try("2468")[0] and espera(CI.hay, 12) and espera(lambda: any("ya reconozco" in d for d in dichos))
    jv.lk_set(True, "por voz")
    assert "Primero desbloquea" in ask("aprende mi cara")[1] and "Primero desbloquea" in ask("borra mi cara")[1]      # otra persona no puede cambiarla
    vista[0] = huella(77)
    ask("desbloquea Jarvis")
    assert espera(lambda: any("No te reconocí" in d for d in dichos), 8) and jv.lk_locked() and abiertas[-1] == "/candado"
    vista[0] = YO
    ask("desbloquea Jarvis")
    assert espera(lambda: not jv.lk_locked(), 8)
    assert "60 segundos" in ask("bloquéate cuando no me veas")[1] and jv.settings["face_guard"]
    assert "ya no me bloqueo" in ask("no te bloquees más solo")[1] and not jv.settings["face_guard"] and "borré" in ask("borra mi cara")[1]


def test_desde_ajustes_no_se_apaga_el_candado():
    import inspect
    import nucleo.web as W
    assert '"face_guard")}' in inspect.getsource(W)


# ============================================================================ VENTANAS
@pytest.mark.parametrize("s,o", [("minimiza Spotify", ("minimiza", ["spotify"])), ("pon Word a la izquierda y Chrome a la derecha", ("dos", ["word", "chrome"])), ("pasa Excel al otro monitor", ("monitor", ["excel"])),
                                 ("cierra todo menos Word y Chrome", ("menos", ["word", "chrome"])), ("silencia Chrome", ("sonido", ["chrome"])), ("minimiza esta ventana", None), ("minimiza todo", None), ("baja el volumen", None),
                                 ("pon el volumen al 30", None), ("silencia las notificaciones", None), ("cierra todas las ventanas", None), ("pon la ventana a la izquierda", None), ("sube el volumen de la tele", None)])
def test_frases_de_ventanas(s, o):
    x = AC.orden(s)
    assert (x and (x["op"], x["apps"])) == o


def test_ninguna_orden_de_siempre_se_confunde_con_un_programa(jv):
    """En Linux estas órdenes no llegan a Windows: aquí se comprueba que la frase no la tome lo nuevo."""
    import frasesnl
    malas = []
    for ln in open(frasesnl.__file__, encoding="utf-8"):
        if "=>" in ln:
            malas += [p.strip() for p in re.split(r"=>|\|", ln) if AC.orden(p)]
    for grupo, ej in jv.CAPABILITIES:
        malas += [] if "12.139" in grupo else [e for e in ej if AC.orden(e)]
    assert not malas
    assert not any(AC.orden(s) for s in ("minimiza todas las ventanas", "minimizar todo", "maximiza la ventana", "cierra todas las ventanas", "pon todo a la izquierda", "silencia todos los programas"))


class Vol:
    def __init__(self):
        self.v, self.m = .8, 0

    def SetMute(self, m, _c):
        self.m = m

    def SetMasterVolume(self, v, _c):
        self.v = v

    def GetMasterVolume(self):
        return self.v


class Escritorio:
    """Dos monitores y tres programas."""
    def __init__(self):
        self.w = [{"hwnd": 1, "title": "Taller - Word", "proc": "winword.exe"}, {"hwnd": 2, "title": "Google Chrome", "proc": "chrome.exe"}, {"hwnd": 3, "title": "Spotify", "proc": "spotify.exe"}]
        self.r = {1: (100, 100, 900, 700), 2: (50, 50, 1000, 800), 3: (10, 10, 500, 500)}
        self.e = {1: "max", 2: "normal", 3: "normal"}
        self.vol, self.terca, self.adelante = Vol(), False, []

    def abiertas(self):
        return list(self.w)

    def de(self, app):
        return [w for w in self.w if app in AC.norm(w["title"])]

    def monitores(self):
        return [((0, 0, 1920, 1040), True), ((1920, 0, 3200, 984), False)]

    def rect(self, h):
        return self.r[h]

    def estado(self, h):
        return self.e[h]

    def muestra(self, h, m):
        if not self.terca:
            self.e[h] = m

    def pon(self, h, r):
        self.e[h] = "normal"
        if not self.terca:
            self.r[h] = tuple(r)

    def frente(self, h):
        self.adelante.append(h)

    def cierra(self, h):
        if h != 2:
            self.w = [w for w in self.w if w["hwnd"] != h]

    def procesos(self, app):
        return {w["proc"] for w in self.de(app)}

    def sonidos(self, ps):
        return [self.vol] if "spotify.exe" in ps else []


def test_ventanas_por_nombre(jv, ask):
    b = jv.ac139["b"] = Escritorio()
    assert "Word a la izquierda y Chrome a la derecha" in ask("pon Word a la izquierda y Chrome a la derecha")[1] and b.r[1] == (0, 0, 960, 1040) and b.r[2] == (960, 0, 1920, 1040)
    b.e[1] = "max"
    assert "al monitor 2" in ask("pasa Word al otro monitor")[1] and b.r[1][0] >= 1920 and b.e[1] == "max" and b.r[1][2] <= 3200
    assert "No hay monitor 4" in ask("manda Chrome al monitor 4")[1] and "Minimicé Spotify" in ask("minimiza Spotify")[1] and b.e[3] == "min"
    b.terca = True
    assert "no veo que la ventana haya cambiado" in ask("maximiza Spotify")[1] and "No veo ninguna ventana abierta de Photoshop" in ask("minimiza Photoshop")[1]


def test_cierra_todo_menos_pide_permiso(jv, ask):
    b = jv.ac139["b"] = Escritorio()
    assert "no cerré nada" in ask("cierra todo menos PowerPoint")[1] and not aprobaciones.pending()
    ask("cierra todo menos Word")
    p = aprobaciones.pending()
    assert len(p) == 1 and "Spotify" in p[0]["detalle"] and "Word" not in p[0]["detalle"] and len(b.w) == 3
    jv._rec.clear()
    si(jv)
    assert espera(lambda: "Cerré 1 ventana" in jv._rec.said()) and "Google Chrome" in jv._rec.said() and [w["hwnd"] for w in b.w] == [1, 2]


def test_volumen_de_un_programa(jv, ask):
    b = jv.ac139["b"] = Escritorio()
    assert "Spotify, al 20 %" in ask("baja el volumen de Spotify a 20")[1] and b.vol.v == .2
    assert "al 40 %" in ask("sube el volumen de Spotify")[1] and "en silencio" in ask("silencia Spotify")[1] and b.vol.m == 1
    assert "no está sonando" in ask("silencia Chrome")[1]


def test_en_otro_monitor_cabe():
    assert AC.en_monitor((0, 0, 1920, 1040), (1920, 0, 3200, 984), (0, 0, 1920, 1040)) == (1920, 0, 3200, 984)
    assert AC.en_monitor((0, 0, 1920, 1040), (1920, 0, 3200, 984), (1520, 0, 1920, 300)) == (2800, 0, 3200, 300)


@pytest.mark.skipif(not WIN, reason="ventanas de Windows")
def test_una_ventana_de_verdad_en_windows(jv):
    import subprocess
    p = subprocess.Popen([sys.executable, "-c", "import tkinter as t; r=t.Tk(); r.title('ZetaVentana139'); r.geometry('500x300+60+60'); r.after(40000, r.destroy); r.mainloop()"])
    try:
        b = jv.ac139["b"] = jv.Win139()
        assert espera(lambda: b.de("zetaventana139"), 15)
        h = b.de("zetaventana139")[0]["hwnd"]
        assert "a la izquierda" in jv.ac139_hace({"op": "lado", "apps": ["zetaventana139"], "lado": "izquierda"})
        assert AC.quedo(AC.mitad(b.monitores()[0][0], "izquierda"), b.rect(h), 12)
        assert "Minimicé" in jv.ac139_hace({"op": "minimiza", "apps": ["zetaventana139"]}) and b.estado(h) == "min"
        assert "Maximicé" in jv.ac139_hace({"op": "maximiza", "apps": ["zetaventana139"]}) and b.estado(h) == "max"
        b.cierra(h)
        assert espera(lambda: not b.de("zetaventana139"))
    finally:
        p.kill()
    try:
        b.sonidos({"nada.exe"})                                              # el mezclador contesta (o el equipo no tiene sonido)
    except RuntimeError as e:
        assert "parlantes" in str(e)


# ============================================================================ FONDO
def test_fondo_del_tema_que_pidas(jv, ask, monkeypatch):
    assert PU.wall_tema("pon de fondo unas montanas nevadas") == "montanas nevadas" and PU.wall_tema("ponme una foto de cali de fondo de pantalla") == "cali"
    assert not any(PU.wall_tema(s) for s in ("cambiame el fondo de pantalla", "pon el fondo del dia", "pon musica de fondo", "pon de fondo musica suave", "pon de fondo la foto del dia", "cambia el fondo por la foto de la nasa"))
    i = lambda t, w, h, k, m="image/jpeg": {"title": f"File:{t}.jpg", "index": k, "imageinfo": [{"thumburl": f"https://upload.wikimedia.org/{t}.jpg", "width": w, "height": h, "mime": m, "extmetadata": {"Artist": {"value": "<a>Ana</a>"}, "LicenseShortName": {"value": "CC BY 4.0"}}}]}      # noqa: E731
    d = {"query": {"pages": {"1": i("Vertical", 2000, 3000, 1), "2": i("Mapa", 3000, 1700, 2, "image/svg+xml"), "3": i("Nevado_del_Ruiz", 4000, 2300, 3), "4": i("Otra", 4000, 2300, 4)}}}
    r = PU.parse_commons(d)
    assert r["titulo"] == "Nevado del Ruiz" and r["credito"] == "Ana · CC BY 4.0" and PU.parse_commons(d, [r["id"]])["titulo"] == "Otra" and PU.parse_commons({}) is None
    hecho = []
    monkeypatch.setattr(jv, "IS_WIN", True)
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    monkeypatch.setattr(jv, "wall96_change", lambda src="", **k: hecho.append(src) or "Listo")
    assert "Montañas Nevadas" in ask("pon de fondo unas Montañas Nevadas")[1] and espera(lambda: hecho == ["tema:Montañas Nevadas"])


def test_el_zip_lleva_los_modelos():
    fs = os.listdir(VIS)
    assert sum(f.endswith(".onnx") for f in fs) >= 4 and "LICENCIAS.txt" in fs
    assert "recursos/vision/" in open(os.path.join(os.path.dirname(os.path.dirname(VIS)), "empaquetar_version.py"), encoding="utf-8").read()
