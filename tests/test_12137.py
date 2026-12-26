"""12.137: guía en pantalla, encerrar y preguntar, concentración, posponer, temas, mapas, moléculas, recortes y vuelos."""
import datetime as dt
import json
import os
import subprocess
import sys
import threading
import time

import pytest

import adjuntos
import escena3d as E3
import foco as FO
import guiado as GD
import laminas as LM
import medios as MD
import temas as TM
from test_12128 import espera

WIN = sys.platform == "win32"


@pytest.fixture(autouse=True)
def _limpio137(jv, monkeypatch, tmp_path):
    monkeypatch.setitem(jv.settings, "output_dir", str(tmp_path / "docs"))
    monkeypatch.setitem(jv.fo137, "ult", None)
    monkeypatch.setitem(jv.fo137, "v", None)
    TM.configure(str(tmp_path))
    jv.gu137.update(on=False, stop=False, cmd="", haz="", vista=None, marca=None)
    yield
    jv.gu137.update(on=False, stop=True, vista=None, marca=None)
    TM.data["temas"] = []


# ============================================================================ GUÍA EN PANTALLA
class Vista:
    """Un Word de mentira: Insertar → Tabla → Filas."""
    def __init__(self):
        self.pant = 0
        self.click = None
        self.tecla = False
        b = lambda n, x, t="botón", **k: {"nombre": n, "tipo": t, "x": x, "y": 50, "w": 60, "h": 20, "activo": True, "clave": False, **k}      # noqa: E731
        self.pantallas = [[b("Archivo", 0), b("Insertar", 100), b("Vista", 200)], [b("Imagen", 0), b("Tabla", 100), b("Gráfico", 200)], [b("Aceptar", 0), b("Filas", 100, "campo"), b("Cancelar", 200)]]

    def frente(self):
        return 7, "Documento1 - Word"

    def guarda(self, h, t):
        pass

    def controles(self, h):
        return self.pantallas[min(self.pant, 2)]

    def raton(self):
        c, self.click = self.click, None
        return c is not None, c or (0, 0), self.tecla

    def pantalla(self):
        return 0, 0, 1920, 1080

    def escala(self):
        return 1.0


class Marca:
    def __init__(self):
        self.puesta, self.n, self.cerrada = None, 0, False

    def pon(self, img, x, y):
        self.puesta, self.n = (img.size, x, y), self.n + 1
        return True

    def quita(self):
        self.puesta = None

    def cierra(self):
        self.cerrada = True


@pytest.fixture
def guia(jv, monkeypatch):
    v, m = Vista(), Marca()
    jv.gu137.update(vista=v, marca=m)
    jv.g_dichos, jv.g_pide = [], []
    jv.g_sale = []

    def ia(msgs, **k):
        jv.g_pide.append(msgs[0]["content"])
        return json.dumps(jv.g_sale.pop(0))
    monkeypatch.setattr(jv, "ai_chat", ia)
    monkeypatch.setattr(jv, "notify", lambda t, o="": jv.g_dichos.append(t))
    return v, m


def test_guia_marca_espera_y_sigue(jv, ask, guia):
    v, m = guia
    jv.g_sale += [{"estado": "sigue", "n": 2, "haz": "Haz clic en Insertar"}, {"estado": "sigue", "n": 2, "haz": "Haz clic en Tabla"}, {"estado": "sigue", "n": 2, "haz": "Escribe cuántas filas"}, {"estado": "listo"}]
    assert "tú haces los clics" in ask("guíame para insertar una tabla en Word")[1]
    assert espera(lambda: m.puesta) and m.puesta[1] == 92                     # el recuadro quedó sobre «Insertar»
    time.sleep(.3)
    assert m.n == 1 and "Insertar" in ask("repite")[1]                        # sin clic, no avanza
    v.pant, v.click = 1, (130, 60)
    assert espera(lambda: m.n == 2)
    v.pant, v.click = 2, (130, 60)
    assert espera(lambda: m.n == 3)
    v.click = (130, 60)                                                       # un campo: espera a que termine de escribir
    assert espera(lambda: m.puesta is None)
    time.sleep(.2)
    assert not jv.g_dichos
    v.tecla = True
    assert espera(lambda: jv.g_dichos) and "Eso era todo: 3 pasos" in jv.g_dichos[0] and m.cerrada
    assert "clic en «Insertar»; clic en «Tabla»" in jv.g_pide[2] and "2. botón «Tabla»" in jv.g_pide[1]


def test_guia_si_haces_clic_en_otra_parte_mira_de_nuevo(jv, ask, guia):
    v, m = guia
    jv.g_sale += [{"estado": "sigue", "n": 2, "haz": "Haz clic en Insertar"}, {"estado": "no", "porque": "Abre primero el documento"}]
    ask("guíame para insertar una tabla")
    assert espera(lambda: m.puesta)
    v.pant, v.click = 1, (900, 900)
    assert espera(lambda: jv.g_dichos) and jv.g_dichos == ["Hasta aquí te puedo guiar: Abre primero el documento."] and "clic en otra parte" in jv.g_pide[1]


def test_guia_no_lo_veo_usa_la_captura_y_se_puede_parar(jv, ask, guia, monkeypatch):
    v, m = guia
    jv.g_sale += [{"estado": "sigue", "n": 2, "haz": "Haz clic en Insertar"}]
    monkeypatch.setattr(jv, "gv_find", lambda meta: {"encontrado": True, "x": .5, "y": .5, "que": "Tabla", "imagen": "/no/existe", "nota": ""})
    monkeypatch.setattr(jv.skills, "pyautogui", type("P", (), {"size": staticmethod(lambda: (1920, 1080))}))
    ask("guíame para insertar una tabla")
    assert espera(lambda: m.puesta)
    assert "otra vez" in ask("no lo veo")[1]
    assert espera(lambda: m.n == 2) and m.puesta[1] == 960 - 30 - 8
    assert "quité la guía" in ask("para la guía")[1]
    assert espera(lambda: not jv.gu137["on"]) and not jv.g_dichos


def test_guia_no_marca_lo_que_no_existe_y_avisa_lo_delicado(jv, ask, guia):
    v, m = guia
    ctl = v.pantallas[0]
    assert GD.lee('{"estado":"sigue","n":99}', ctl)["estado"] == "no" and GD.lee("basura", ctl)["estado"] == "no" and GD.lee({"estado": "sigue", "n": "2"}, ctl)["n"] == 1
    assert GD.lee({"estado": "sigue", "n": 1}, [dict(ctl[0], activo=False)])["estado"] == "no"
    v.pantallas[0] = [*ctl[:2], dict(ctl[2], nombre="Enviar")]
    jv.g_sale += [{"estado": "sigue", "n": 3, "haz": "Haz clic en Enviar"}]
    ask("guíame para enviar el correo")
    assert espera(lambda: m.puesta) and "revisa antes" in jv.gu137["haz"]
    ask("para la guía")
    assert ask("guíame para cocinar arroz")[0] != "GUÍA"


def test_guia_desde_el_celular_no(jv, guia):
    jv._tl.remote = True
    try:
        jv._rec.clear()
        assert jv.guiado137_voice("guíame para insertar una tabla", "guiame para insertar una tabla") and "frente" in jv._rec.said()
    finally:
        jv._tl.remote = False


def test_el_recuadro_deja_ver_el_boton():
    img, dx, dy = GD.marco(100, 40, "1. Haz clic en Insertar", True)
    assert img.getpixel((dx + 50, dy + 20))[3] == 0 and img.getpixel((dx + 50, dy - 5))[3] > 200
    arriba, dx2, dy2 = GD.marco(100, 40, "1. Haz clic en Insertar", False)
    assert dy2 > dy and arriba.getpixel((dx2 + 50, dy2 + 20))[3] == 0


@pytest.mark.skipif(not WIN, reason="ventanas de Windows")
def test_ventanas_de_verdad_en_windows():
    import ctypes
    from nucleo.capa137 import Marca137, capa137_encierra
    u = ctypes.windll.user32
    m = Marca137()
    img, _dx, _dy = GD.marco(120, 40, "1. Prueba")
    assert m.pon(img, 40, 40) and m.hwnd
    assert u.GetWindowLongW(m.hwnd, -20) & 0x20                               # deja pasar los clics
    assert m.pon(img, 80, 80)
    h = m.hwnd
    m.cierra()
    assert espera(lambda: not u.IsWindow(h))
    out = []
    th = threading.Thread(target=lambda: out.append(capa137_encierra((0, 0, 400, 300), segundos=6)))
    th.start()
    from nucleo import capa137 as C
    hw = []
    assert espera(lambda: hw.append(u.FindWindowW(f"JarvisCapa137_{C._n137['n']}", None)) or hw[-1])
    lp = lambda x, y: (y << 16) | x                                           # noqa: E731
    time.sleep(.3)
    u.PostMessageW(hw[-1], 0x0201, 1, lp(50, 50))
    for x, y in ((150, 50), (150, 120), (50, 120)):
        u.PostMessageW(hw[-1], 0x0200, 1, lp(x, y))
    u.PostMessageW(hw[-1], 0x0202, 0, lp(50, 55))
    th.join(8)
    assert out and out[0][0] == (50, 50) and (150, 120) in out[0] and GD.caja(out[0], (0, 0, 400, 300)) == (36, 36, 164, 134)


def test_encerrar_y_preguntar(jv, ask, monkeypatch, tmp_path):
    from PIL import Image, ImageGrab
    vistos = {}
    monkeypatch.setattr(jv, "_pt_virtual", lambda: (0, 0, 800, 600))
    monkeypatch.setattr(jv, "capa137_encierra", lambda pan: [(100, 100), (300, 100), (300, 200), (100, 200)])
    monkeypatch.setattr(jv, "_pt_title_at", lambda x, y: vistos.get("titulo", "Libro de física"))
    monkeypatch.setattr(jv, "_foreground_title", lambda: "Libro")
    monkeypatch.setattr(jv, "_pt_hide_overlays", lambda h: None)
    monkeypatch.setattr(ImageGrab, "grab", lambda bbox, all_screens: vistos.update(box=bbox) or Image.new("RGB", (bbox[2] - bbox[0], bbox[3] - bbox[1]), "white"))
    monkeypatch.setattr(jv, "_pt_wait", lambda cap: vistos.update(cap=cap))
    assert jv.en137_encierra() and vistos["box"] == (86, 86, 314, 214) and vistos["cap"]["encerrado"]
    img = Image.open(vistos["cap"]["ruta"])
    assert img.getpixel((114, 14))[0] > 200 and img.getpixel((114, 14))[1] < 90                      # se ve el trazo
    os.remove(vistos["cap"]["ruta"])
    vistos["titulo"] = "Banco de Bogotá - Iniciar sesión - contraseña"
    jv._rec.clear()
    assert not jv.en137_encierra() and "privada" in jv._rec.said()
    import puntero as PT
    p = PT.encerrado(PT.pt_prompt("pregunta", "¿qué es?"))
    assert "trazo rojo" in p and "¿qué es?" in p and "puntero del mouse" not in p
    assert GD.caja([(5, 5), (6, 6)], (0, 0, 800, 600)) is None


# ============================================================================ CONCENTRACIÓN Y POSPONER
def test_toque_solo_si_te_quedas(jv, monkeypatch):
    v = FO.Vigia(["youtube", "x.com"], 1500)
    assert v.mira("Video - YouTube - Chrome", 0) == "" and v.mira("Notas.xlsx", 20) == ""             # una ojeada no cuenta
    assert v.mira("YouTube", 40) == "" and v.mira("YouTube", 60) == "youtube" and v.mira("YouTube", 80) == "" and v.mira("YouTube", 250) == "youtube"
    assert "1 vez" in v.resumen() and FO.Vigia([], 1).resumen() == " No te distrajiste ni una vez."
    assert not FO.distraccion("netflix.com", ["x.com"]) and FO.distraccion("Inicio / x.com", ["x.com"]) == "x.com"
    dichos, tit = [], ["YouTube"]
    monkeypatch.setattr(jv, "notify", lambda t, o="": dichos.append(t))
    monkeypatch.setattr(jv, "_foreground_title", lambda: tit[0])
    monkeypatch.setitem(jv.pc_state, "focus_until", time.time() + 900)
    w = jv.fo137["v"] = FO.Vigia(["youtube"], time.time() + 900)
    jv.fo137_mira(w)
    jv.fo137_mira(w)
    assert len(dichos) == 1 and "youtube" in dichos[0].lower() and "minutos" in dichos[0]
    assert "no cuenta como distracción" in (jv._rec.clear() or jv.process_command("permite YouTube por ahora") or jv._rec.said())
    w.ultimo = 0
    jv.fo137_mira(w)
    jv.fo137_mira(w)
    assert len(dichos) == 1


def test_posponer_lo_que_sono(jv, ask, monkeypatch):
    puestas = []
    monkeypatch.setattr(jv, "trigger_alarm", lambda s, lab="": puestas.append((s, lab)))
    antes = ask("posponlo")[1]
    assert not puestas and "No ha sonado ningún aviso" in antes                   # nada sonó: no inventa
    jv.windows_toast("Atención: Llamar a la coordinadora.", "ALARMA")
    assert "en 10 minutos: llamar a la coordinadora" in ask("posponlo 10 minutos")[1] and puestas == [(600, "llamar a la coordinadora")]
    jv.windows_toast("Atención: Llamar a la coordinadora.", "ALARMA")
    dado = []
    real = jv.process_command
    monkeypatch.setattr(jv, "process_command", lambda s: dado.append(s))
    real("recuérdamelo mañana a las 7 de la mañana")
    assert dado == ["recuérdame mañana a las 7 de la mañana llamar a la coordinadora"]
    jv.windows_toast("Investigación lista", "INVESTIGA")
    assert jv.fo137["ult"] is None



@pytest.mark.parametrize("s,r", [("posponlo", {"seg": 600}), ("recuérdamelo en media hora", {"seg": 1800}), ("recuérdamelo más tarde", {"seg": 3600}), ("recuérdamelo mañana", {"cuando": "mañana a las 3:30 de la tarde"}),
                                 ("recuérdamelo en una hora y media", {"seg": 5400}), ("avísame en 10 minutos", None), ("recuérdame en 10 minutos sacar la ropa", None), ("posponlo un siglo", None)])
def test_frases_de_posponer(s, r):
    assert FO.pospone(s, dt.datetime(2026, 12, 26, 15, 30)) == r


# ============================================================================ TEMAS Y VUELOS
def test_seguir_un_tema(jv, ask, monkeypatch):
    n = lambda *ts: [{"titulo": t, "fuente": "El País", "fecha": "", "link": ""} for t in ts]      # noqa: E731
    hay = [n("Abren inscripciones del concurso docente 2027")]
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    monkeypatch.setattr(jv, "_news_items", lambda q="": hay[0])
    assert "Miro una vez al día" in ask("avísame cuando haya novedades sobre el Concurso Docente")[1]
    assert espera(lambda: TM.data["temas"][0]["t"]) and TM.data["temas"][0]["q"] == "Concurso Docente"
    assert "ya lo sigo" in ask("sigue el tema del concurso docente")[1]
    assert jv.tm137_revisa(True) == []                                        # lo que ya estaba no es novedad
    hay[0] = n("Abren las inscripciones del concurso docente para 2027", "Publican resultados de la prueba de aptitudes", "Resultados publicados: prueba de aptitudes")
    assert "Hay 1 novedad sobre Concurso Docente: Publican resultados" in ask("¿hay novedades de mis temas?")[1]
    hay[0] = []
    t = TM.data["temas"][0]["t"]
    assert jv.tm137_revisa(True) == [] and TM.data["temas"][0]["t"] == t      # sin respuesta, no lo da por visto
    x = TM.data["temas"][0]
    base = dt.datetime.fromisoformat(t).replace(hour=10)
    x["t"] = base.isoformat(timespec="minutes")
    assert not TM.toca(x, base + dt.timedelta(hours=3)) and TM.toca(x, base + dt.timedelta(hours=24)) and not TM.toca(x, base + dt.timedelta(hours=36))
    TM.configure(os.path.dirname(TM._est["ruta"]))
    assert "Concurso Docente" in ask("¿qué temas sigues?")[1] and "dejo de seguir" in ask("deja de seguir el concurso")[1] and not TM.data["temas"]


def test_un_tema_agregado_de_noche_se_aprende_ya():
    noche = dt.datetime(2026, 12, 26, 23, 50)
    assert TM.toca({"t": ""}, noche) and not TM.toca({"t": "2026-12-20T10:00"}, noche)


def test_vuelos(jv, ask, monkeypatch):
    abiertas = []
    monkeypatch.setattr(jv.webbrowser, "open", lambda u: abiertas.append(u))
    d = ask("busca vuelos de Cali a Bogotá el 15 de enero con regreso el 20 de enero")[1]
    assert "de Cali a Bogotá, ida el 15/1/" in d and "regreso el 20/1/" in d and abiertas[0].startswith("https://www.google.com/travel/flights?q=Vuelos+desde+Cali")
    assert TM.vuelo("busca vuelos a Cartagena y luego hazme un presupuesto") is None and TM.vuelo("quiero un vuelo tranquilo") is None
    assert TM.vuelo("busca vuelos a Pasto el 31 de febrero") is None


# ============================================================================ MAPAS Y MOLÉCULAS
@pytest.mark.parametrize("s,base,res", [("Muéstrame en el mapa Perú, Chile y Bolivia", "paises", ["PE", "CL", "BO"]), ("mapa de Colombia con Nariño y Valle del Cauca", "departamentos", ["CO-NAR", "CO-VAC"]),
                                        ("¿dónde queda Nepal en el mapa?", "paises", ["NP"]), ("mapa de Guinea Ecuatorial", "paises", ["GQ"]), ("mapa del eje cafetero", "departamentos", ["CO-CAL", "CO-RIS", "CO-QUI"])])
def test_mapas(s, base, res):
    m = LM.mapa(s)
    assert m["base"] == base and m["resaltar"] == res and {x["id"] for x in LM.datos()[base]} >= set(res)


@pytest.mark.parametrize("s", ["mapa conceptual de fracciones", "muéstrame el mapa de Jarvis", "haz un mapa mental del agua", "abre el mapa", "mapa de la casa", "¿cuál es el mapa de errores de 9A?"])
def test_lo_que_no_es_un_mapa(s):
    assert LM.mapa(s) is None


def test_mapa_se_abre_y_la_ia_solo_marca_lugares_que_existen(jv, ask, monkeypatch):
    abiertas, dichos = [], []
    monkeypatch.setattr(jv, "open_window", lambda p, t: abiertas.append((p, t)))
    monkeypatch.setattr(jv, "notify", lambda t, o="": dichos.append(t))
    assert "Suramérica" in ask("mapa mudo de Suramérica")[1]
    r = jv.app.test_client().get(abiertas[0][0])
    assert r.status_code == 200 and b'"mudo": true' in r.data.replace(b'"mudo":true', b'"mudo": true')
    monkeypatch.setattr(jv, "ai_chat", lambda *a, **k: '{"nombres": ["Brasil", "Portugal", "Narnia"]}')
    ask("mapa de los países que hablan portugués")
    assert espera(lambda: dichos) and "Marqué 2: Brasil, Portugal" in dichos[0] and "revísala" in dichos[0]
    assert all(len(x["p"]) and x["n"] for b in ("paises", "departamentos") for x in LM.datos()[b]) and len(LM.datos()["departamentos"]) == 33


CAFE = {"PC_Compounds": [{"atoms": {"aid": [1, 2, 3, 4], "element": [8, 6, 1, 1]}, "bonds": {"aid1": [1, 2, 2], "aid2": [2, 3, 4], "order": [2, 1, 1]},
                          "coords": [{"aid": [2, 1, 3, 4], "conformers": [{"x": [0, 1.2, -.6, -.6], "y": [0, 0, .9, -.9], "z": [0, 0, 0, 0]}]}]}]}


def test_moleculas(jv, ask, monkeypatch, tmp_path):
    for q in LM._LOCAL:
        m = LM.local(q)
        assert LM.formula(m["atomos"]) in (m["formula"], {"NH₃": "H₃N", "HCl": "ClH"}.get(m["formula"], "")) and not [p for p in E3.check(LM.escena(m))[1] if "pasos" not in p]
    import math
    a = LM.local("h2o")["pos"]
    ang = math.degrees(math.acos((a[1][0] * a[2][0] + a[1][1] * a[2][1]) / (math.dist(a[0], a[1]) * math.dist(a[0], a[2]))))
    assert abs(ang - 104.5) < .3
    abiertas, dichos, urls = [], [], []
    monkeypatch.setattr(jv, "open_window", lambda p, t: abiertas.append(t))
    monkeypatch.setattr(jv, "notify", lambda t, o="": dichos.append(t))
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    monkeypatch.setattr(jv, "_get_text", lambda u: urls.append(u) or json.dumps(CAFE))
    ask("muéstrame la molécula de agua")
    assert espera(lambda: dichos) and "H 2 O" in dichos[0] and not urls and "Agua" in abiertas[0]
    ask("muéstrame la molécula del formaldehído")
    assert espera(lambda: len(dichos) == 2) and "formaldehyde/record" in urls[0] and "Formaldehído · CH₂O" in abiertas[1]
    with pytest.raises(ValueError):
        LM.pubchem('{"Fault": {}}', "x")
    with pytest.raises(ValueError):
        LM.escena({"nombre": "X", "formula": "", "atomos": [6] * 200, "pos": [(i, 0, 0) for i in range(200)], "enlaces": []})
    monkeypatch.setattr(jv, "_get_text", lambda u: (_ for _ in ()).throw(OSError("404")))
    monkeypatch.setattr(jv, "ai_chat", lambda *a, **k: '{"en": ""}')
    ask("muéstrame la molécula del plastilino")
    assert espera(lambda: len(dichos) == 3) and "no encontré" in dichos[2]


# ============================================================================ VIDEO Y AUDIO
@pytest.mark.parametrize("s,op,de,a", [("recorta el video del 1:20 al 3:05", "corta", 80, 185), ("recorta el video del minuto 1 al 3", "corta", 60, 180), ("corta el audio desde el segundo 10 hasta el 45", "corta", 10, 45),
                                       ("recorta el video del minuto 2 al final", "corta", 120, None), ("sácale el audio al video", "audio", 0, None), ("saca una foto del video en el minuto 2", "foto", 120, None),
                                       ("recorta el video del 3:00 al 1:00", "mal", 180, 60)])
def test_frases_de_video(s, op, de, a):
    o = MD.orden(s)
    assert (o["op"], o["de"], o["a"]) == (op, de, a)


def test_frases_que_no_son_de_video():
    assert not any(MD.orden(s) for s in ("recorta la imagen", "saca el audio de la reunión", "corta el temporizador", "baja el volumen del video", "corta la música"))


def test_recorta_un_video_de_verdad(jv, ask, monkeypatch, tmp_path):
    ff = jv._ffmpeg()
    if not ff:
        pytest.skip("sin ffmpeg")
    src = tmp_path / "clase.7A.mp4"
    subprocess.run([ff, "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=321x241:d=6:r=10", "-f", "lavfi", "-i", "sine=d=6", "-c:v", "mpeg4", "-shortest", str(src)], check=True, timeout=60)
    antes = src.read_bytes()
    it = {"id": "a", "nombre": "clase.7A.mp4", "tipo": "video", "ruta": str(src), "ext": ".mp4", "t": time.time(), "bytes": len(antes)}
    monkeypatch.setattr(adjuntos, "items", [])
    assert "Sube primero" in ask("sácale el audio al video")[1]
    adjuntos.items.append(it)
    dichos = []
    monkeypatch.setattr(jv, "notify", lambda t, o="": dichos.append(t))
    ask("recorta el video del segundo 1 al 3")
    assert espera(lambda: dichos, 60) and "Listo el recorte" in dichos[0] and "clase.7A (0-01 a 0-03).mp4" in dichos[0]
    import cine
    seg, audio = cine.media_info(ff, jv.ar124["hits"][0])
    assert 1.8 < seg < 2.4 and audio and src.read_bytes() == antes
    for o, ext in (({"op": "audio", "de": 0, "a": None}, ".mp3"), ({"op": "foto", "de": 2, "a": None}, ".jpg"), ({"op": "peso", "de": 0, "a": None}, ".mp4")):
        assert jv.md137_hace(o, it).endswith(ext)
    with pytest.raises(RuntimeError):
        jv.md137_hace({"op": "foto", "de": 900, "a": None}, it)
