"""12.143: copiloto en vivo, tutoriales, doblaje, página de la clase, pódcast con ambiente y «Mi PC» en el celular."""
import base64
import io
import json
import os
import subprocess
import time
import wave

import numpy as np
import pytest

import ambiente as AB
import animar
import clasepagina as PG
import copiloto as CP3
import doblaje as DB
import pcremoto as PR
import silencios
import tutorial as TU
from test_12124 import Falso, _b
from test_12128 import espera
from test_12140 import estudio  # noqa: F401

ORDENES = {"copiloto": CP3, "pc": PR, "tutorial": TU, "doblaje": DB, "pagina": PG, "ambiente": AB}


@pytest.mark.parametrize("s,q", [("toma el control", "copiloto"), ("suelta el control", "copiloto"), ("modo copiloto", "copiloto"), ("activa mi PC en el celular", "pc"), ("quita mi PC del celular", "pc"), ("graba un tutorial de cómo subir notas", "tutorial"),
                                 ("termina el tutorial", "tutorial"), ("dobla el video al español", "doblaje"), ("hazme una página sobre las fracciones para 6A", "pagina"), ("crea una página web interactiva sobre el agua", "pagina"),
                                 ("haz un pódcast con ambiente sobre la célula", "ambiente"), ("haz una radionovela sobre la independencia", "ambiente"), ("haz un pódcast sobre fracciones", ""), ("haz un pódcast sobre el ambiente", ""),
                                 ("crea una página web de mi portafolio", ""), ("abre la página de fotos", ""), ("haz una página con Antigravity sobre el agua", ""), ("ponle subtítulos al video en español", ""), ("dale el control a Laura", ""), ("graba la reunión", "")])
def test_frases(s, q):
    assert [k for k, m in ORDENES.items() if m.orden(s) is not None] == ([q] if q else [])


# ============================================================================ COPILOTO
class Raton:
    def __init__(self):
        self.p, self.hecho, self.campo = (5, 5), [], ("Buscar", False, True)

    def pos(self):
        return self.p

    def mueve(self, x, y):
        self.p = (x, y)

    def clic(self, x, y, b="left", n=1):
        self.hecho.append(("clic", b, n))

    def rueda(self, n):
        self.hecho.append(("rueda", n))

    def foco(self):
        return self.campo

    def escribe(self, h, t):
        self.hecho.append(("escribe", t))


@pytest.fixture
def cop(jv, monkeypatch):
    f, r, av = Falso(), Raton(), []
    f.items, f.campos = [dict(i, w=40, h=20) for i in f.items], [dict(i, w=90, h=20) for i in f.campos]
    f.exe = lambda h: "winword.exe"
    f.abiertas = lambda: ["Carta - Word", "Clave del banco"]
    f.escanear = lambda h, tipos, *a: (f.items if "ButtonControl" in tipos else []) + (f.campos if "EditControl" in tipos else [])
    f.tecla = lambda h, k: f.hechos.append(tuple(k))
    monkeypatch.setitem(jv.mn124, "backend", f)
    monkeypatch.setitem(jv.cp143, "raton", r)
    monkeypatch.setattr(jv, "live_mode", lambda: "vivo")
    monkeypatch.setattr(jv, "lk_locked", lambda: False)
    monkeypatch.setattr(jv, "vz129_live_block", lambda: False)
    monkeypatch.setattr(jv, "notify", lambda t, o="", **k: av.append(t))
    f.raton, f.avisos = r, av
    yield f
    jv.cp143_off("")
    jv.cp143["espera"] = None


def test_copiloto_pide_permiso_y_obedece(jv, cop, ask):
    assert "error" in jv.cp143_live({"accion": "pulsar", "objetivo": "Guardar"}) and cop.hechos == []
    ask("toma el control")
    assert not jv.cp143["on"]
    jv.cp143_dicho("¿y qué vas a hacer?")
    assert not jv.cp143["on"]
    jv.cp143_dicho("Sí, dale")
    assert espera(lambda: cop.avisos and "Tengo el control" in cop.avisos[-1]) and jv.cp143["on"]
    assert "Guardar" in jv.cp143_live({"accion": "ver"})["result"]
    r = jv.cp143_live({"accion": "pulsar", "objetivo": "guardar"})
    assert "Pulsé «Guardar»" in r.get("result", str(r)) and cop.hechos == ["Guardar"]
    assert "Escribí" in jv.cp143_live({"accion": "escribir", "texto": "hola"})["result"] and cop.raton.hecho[-1] == ("escribe", "hola")
    r = jv.cp143_live({"accion": "pulsar", "objetivo": "Enviar"})["result"]                 # lo que sale a otros espera el «sí» de tu voz
    assert "permiso" in r and cop.hechos == ["Guardar"]
    jv.cp143_dicho("sí")
    assert espera(lambda: cop.hechos == ["Guardar", "Enviar"])
    jv.cp143_dicho("para")
    assert not jv.cp143["on"] and "error" in jv.cp143_live({"accion": "ver"})


def test_copiloto_no_toca_claves_ni_pelea_por_el_raton(jv, cop, monkeypatch):
    jv.cp143_on()
    assert "error" in jv.cp143_live({"accion": "escribir", "objetivo": "Contraseña", "texto": "1234"})
    cop.raton.campo = ("Contraseña", True, True)
    assert "error" in jv.cp143_live({"accion": "escribir", "texto": "1234"})
    cop.items.append(_b("Pagar ahora", w=9, h=9))
    assert "error" in jv.cp143_live({"accion": "pulsar", "objetivo": "Pagar ahora"}) and cop.hechos == [] and cop.raton.hecho == []
    cop.exe = lambda h: "powershell.exe"
    assert "error" in jv.cp143_live({"accion": "tecla", "texto": "enter"})
    assert espera(lambda: jv.cp143["pos"])
    time.sleep(.5)
    cop.raton.p = (400, 300)                                  # lo mueve la persona
    assert espera(lambda: time.time() - jv.cp143["tuyo"] < 1)
    jv.cp143["hasta"] = 0
    assert espera(lambda: not jv.cp143["on"])


def test_copiloto_no_desde_el_celular(jv, cop, monkeypatch, ask):
    monkeypatch.setattr(jv._tl, "remote", True, raising=False)
    assert "frente al computador" in ask("toma el control")[1] and not jv.cp143["on"]


def test_enter_en_un_chat_espera(jv, cop):
    jv.cp143_on()
    cop.ventana = lambda n="": (7, "Laura - WhatsApp")
    assert "permiso" in jv.cp143_live({"accion": "tecla", "texto": "enter"})["result"] and cop.hechos == []


# ============================================================================ MI PC
class Pant:
    def __init__(self):
        self.t, self.h = "Carta - Word", []

    def foto(self):
        from PIL import Image
        return Image.new("RGB", (1920, 1080), (20, 90, 160))

    def titulo(self):
        return self.t

    def tam(self):
        return 1920, 1080

    def raton(self):
        return .5, .5

    def toque(self, *a):
        self.h.append(a)

    def texto(self, t):
        self.h.append(t)

    def tecla(self, k):
        self.h.append(k)


@pytest.fixture
def mipc(jv, monkeypatch):
    import candado as LK
    p = Pant()
    monkeypatch.setitem(jv.pr143, "raton", p)
    monkeypatch.setitem(jv.pr143, "puerta", PR.Puerta())
    monkeypatch.setitem(jv.settings, "phone_screen", True)
    monkeypatch.setitem(jv.settings, "lock_pin_hash", LK.make_hash("2468"))
    monkeypatch.setattr(jv, "notify", lambda *a, **k: None)
    monkeypatch.setattr(jv, "save_settings_file", lambda *a, **k: None)
    return p


def test_mi_pc_con_pin(jv, mipc):
    from PIL import Image
    r = jv.pr143_recibe
    assert r({"op": "ver", "s": ""})["cerrada"] and r({"op": "entrar", "pin": "1111"})["cerrada"]
    s = r({"op": "entrar", "pin": "2468"})["s"]
    v = r({"op": "ver", "s": s, "ancho": 800})
    assert Image.open(io.BytesIO(base64.b64decode(v["img"]))).size == (800, 450) == (v["w"], v["a"])
    assert "img" not in r({"op": "ver", "s": s, "ancho": 800, "h": v["h"]})                # nada cambió: no se manda otra vez
    assert r({"op": "toque", "s": s, "tipo": "clic", "x": .5, "y": 1})["ok"] and mipc.h[-1][:3] == ("clic", 959, 1079)
    assert "error" in r({"op": "toque", "s": s, "tipo": "clic", "x": 3, "y": 1}) and "error" in r({"op": "tecla", "s": s, "k": "win+r"})
    n = len(mipc.h)
    mipc.t = "Bitwarden - Contraseñas"
    assert r({"op": "ver", "s": s})["privada"] and "error" in r({"op": "texto", "s": s, "t": "x"}) and len(mipc.h) == n
    jv.settings["phone_screen"] = False
    assert r({"op": "ver", "s": s})["cerrada"]


def test_el_pin_no_se_adivina():
    t = [0]
    p = PR.Puerta(lambda: t[0])
    for _ in range(5):
        assert not p.entra(lambda: False)[0]
    assert not p.entra(lambda: True)[0]
    t[0] = 301
    s = p.entra(lambda: True)[0]
    assert p.vale(s) and not p.vale("otra") and not p.vale("ñ") and not p.vale(None)
    t[0] += PR.SESION + 1
    assert not p.vale(s)


def test_mi_pc_no_se_enciende_a_distancia(jv, mipc, monkeypatch, ask):
    jv.settings["phone_screen"] = False
    monkeypatch.setattr(jv._tl, "remote", True, raising=False)
    ask("activa mi PC en el celular")
    assert not jv.settings["phone_screen"]
    monkeypatch.setattr(jv._tl, "remote", False, raising=False)
    ask("activa mi PC en el celular")
    assert jv.settings["phone_screen"]
    ask("quita mi PC del celular")
    assert not jv.settings["phone_screen"]


# ============================================================================ VIDEO
def video(ruta, dura=6, voz=True, fuente="testsrc2=s=640x360:r=20"):
    ff = animar.ffmpeg_exe()
    subprocess.run([ff, "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"{fuente}:d={dura}"] + (["-f", "lavfi", "-i", f"sine=f=300:d={dura}", "-shortest"] if voz else []) + ["-pix_fmt", "yuv420p", str(ruta)], check=True)
    return str(ruta)


def tono(ruta, dura, f=500):
    t = np.arange(int(dura * 44100)) / 44100
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(44100)
        w.writeframes((np.sin(2 * np.pi * f * t) * 20000).astype("<i2").tobytes())
    return str(ruta)


def nivel(ruta, f, a, b):
    r = subprocess.run([animar.ffmpeg_exe(), "-loglevel", "error", "-i", ruta, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True, check=True)
    x = np.frombuffer(r.stdout, np.int16).astype(float)[int(a * 8000):int(b * 8000)]
    q = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    k = int(f * len(x) / 8000)
    return q[k - 3:k + 4].max() / len(x)


SRT = "1\n00:00:00,500 --> 00:00:02,000\nWater falls\n\n2\n00:00:02,200 --> 00:00:03,000\nas rain.\n\n3\n00:00:04,000 --> 00:00:05,500\nThen it rises.\n"


def test_doblar_un_video(jv, monkeypatch, tmp_path):
    v = video(tmp_path / "clase.mp4", 7)
    antes = open(v, "rb").read()
    monkeypatch.setitem(jv.settings, "output_dir", str(tmp_path))
    monkeypatch.setitem(jv.alto124, "on", False)
    monkeypatch.setitem(jv.db143, "stop", False)
    monkeypatch.setattr(jv, "subtitle_media", lambda it, progress=None, idioma="es": (SRT, 3, "x", True, None))
    monkeypatch.setattr(jv, "ai_chat", lambda m, **k: json.dumps({"idioma": "en", "frases": {"1": "El agua cae como lluvia.", "2": "Luego sube."}}))
    monkeypatch.setattr(jv, "_synth", lambda t, base: tono(base + ".wav", 4.2 if "lluvia" in t else 1, 900))
    r = jv.db143_hace(v, "clase.mp4")
    assert r["frases"] == 2 and r["idioma"] == "en" and open(v, "rb").read() == antes
    assert abs(silencios.info(animar.ffmpeg_exe(), r["mp4"])["secs"] - 7) < .3
    assert nivel(r["mp4"], 900, 1, 2.5) > 10 * nivel(r["mp4"], 300, 1, 2.5)                 # habla Jarvis y el original baja
    assert nivel(r["mp4"], 300, 6.2, 6.8) > 3 * nivel(r["mp4"], 300, 1.5, 2.5)              # y vuelve a subir
    assert "Luego sube." in open(r["mp4"][:-4] + ".srt", encoding="utf-8").read()
    monkeypatch.setattr(jv, "ai_chat", lambda m, **k: json.dumps({"idioma": "es", "frases": {"1": "a", "2": "b"}}))
    with pytest.raises(ValueError, match="ya está en español"):
        jv.db143_hace(v, "clase.mp4")


def test_doblaje_no_se_atropella():
    p = DB.acomoda([(0, 2, ""), (2, 4, ""), (9, 10, "")], [5, 1, 1], 12)
    assert p[0][1] == DB.MAX_VEL and p[1][0] >= 5 / DB.MAX_VEL and p[2] == (9, 1.0)
    with pytest.raises(ValueError):
        DB.lee({"frases": {"1": "a"}}, [(1, 1, ""), (2, 1, ""), (3, 1, "")])


class Fuente:
    """Una pantalla, un ratón y un micrófono de mentira."""

    def __init__(self, tmp):
        self.t, self.tmp = time.time(), tmp

    def video(self, salida):
        self.t = time.time()
        return subprocess.Popen([animar.ffmpeg_exe(), "-y", "-loglevel", "error", "-re", "-f", "lavfi", "-i", "testsrc2=s=1920x1080:r=10", "-c:v", "libx264", "-preset", "ultrafast", salida], stdin=subprocess.PIPE)

    def raton(self):
        return 1.5 < time.time() - self.t < 1.6, (.8, .3)

    def voz(self, path, stop):
        t0 = time.time()
        stop.wait()
        d = time.time() - t0
        t = np.arange(int(d * 44100)) / 44100
        x = np.sin(2 * np.pi * 220 * t) * ((t < d - 1.4) | (t > d - .6)) * .4                # habla, pausa y «termina el tutorial»
        with wave.open(path, "wb") as f:
            f.setnchannels(1), f.setsampwidth(2), f.setframerate(44100)
            f.writeframes((x * 32767).astype("<i2").tobytes())
        return time.time()


def test_tutorial_de_principio_a_fin(jv, monkeypatch, tmp_path, ask):
    av = []
    monkeypatch.setitem(jv.settings, "output_dir", str(tmp_path))
    monkeypatch.setitem(jv.tu143, "fuente", Fuente(tmp_path))
    monkeypatch.setattr(jv, "notify", lambda t, *a, **k: av.append(t))
    monkeypatch.setattr(jv, "_open_doc", lambda p: av.append("ABRE " + p))
    monkeypatch.setattr(jv, "subtitle_media", lambda it, progress=None, idioma="es": (SRT, 3, "x", True, None))
    ask("graba un tutorial de cómo subir notas")
    assert jv.tu143["on"] and espera(lambda: jv.tu143["vivo"]) and "Grabando la pantalla" in jv.jobs_list()[0]["t"]
    time.sleep(5)
    ask("termina el tutorial")
    assert espera(lambda: any("Listo el tutorial" in a or "No pude" in a for a in av), 60), av
    a = next(x for x in av if x.startswith("ABRE"))[5:]
    assert "1 acercamientos" in av[-1] or "acercamiento" in av[-1]
    inf = silencios.info(animar.ffmpeg_exe(), a)
    assert os.path.basename(a).startswith("Subir notas") and 3 < inf["secs"] < 5.6 and os.path.exists(a[:-4] + ".srt")     # sin la orden final
    ask("graba un tutorial")
    ask("cancela el tutorial")
    assert not jv.tu143["on"] and espera(lambda: not os.path.exists(jv.tu143["tmp"]), 30)


def test_camara_se_acerca_y_no_se_sale():
    tr = TU.tramos([(5, .95, .05), (6, .5, .5), (20, .1, .9)])
    assert len(tr) == 2 and TU.camara(0, tr)[0] == 1 and TU.camara(5.2, tr)[0] == pytest.approx(TU.ZOOM, abs=.01) and TU.camara(14, tr)[0] == 1
    for t in np.arange(0, 25, .05):
        l, a, w, h = TU.recorte(*TU.camara(t, tr), 1920, 1080)
        assert l >= 0 and a >= 0 and l + w <= 1920.01 and a + h <= 1080.01
    zs = [TU.camara(t, tr) for t in np.arange(4, 10, .05)]
    assert max(abs(p[1] - q[1]) for p, q in zip(zs, zs[1:]) if q[0] > 1.05) < .2                # sin saltos


# ============================================================================ PÁGINA
def contenido(**k):
    return dict({"titulo": "La parábola", "intro": "¿Por qué?", "color": "verde", "secciones": [
        {"tipo": "texto", "titulo": "Qué es", "parrafos": ["**Una** curva. 3*4 = 12 </script><img src=x onerror=alert(1)>"]},
        {"tipo": "foto", "busca": "puente colgante", "pie": "Un puente"},
        {"tipo": "simulador", "titulo": "Mueve", "controles": [{"id": "a", "etiqueta": "a", "min": -3, "max": 3, "paso": .5, "valor": 1}], "resultados": [{"etiqueta": "y", "formula": "a*4", "decimales": 1}],
         "grafica": {"formula": "a*x^2", "desde": -5, "hasta": 5}},
        {"tipo": "simulador", "titulo": "Malo", "controles": [], "resultados": [{"etiqueta": "y", "formula": "fetch(1)"}]},
        {"tipo": "script", "codigo": "x"},
        {"tipo": "quiz", "titulo": "Quiz", "preguntas": [{"pregunta": "¿2+2?", "opciones": ["4", "5"], "correcta": 0, "porque": "Sí"}, {"pregunta": "mala", "opciones": ["a", "b"], "correcta": 7}]}]}, **k)


def test_pagina_valida_lo_de_la_ia():
    d = PG.limpia(contenido())
    assert [s["tipo"] for s in d["secciones"]] == ["texto", "foto", "simulador", "quiz"] and len(d["secciones"][3]["preguntas"]) == 1
    assert d["secciones"][2]["grafica"]["formula"] == "a*x^2" and d["secciones"][0]["parrafos"][0].startswith("Una curva. 3*4 = 12")
    h = PG.html("<title>__TITULO__</title><script>__DATOS__</script>", d)
    assert h.count("</script>") == 1 and "<img" not in h
    assert json.loads(h.split("<script>")[1].split("</script>")[0])["secciones"][0]["parrafos"][0].endswith("onerror=alert(1)>")
    with pytest.raises(ValueError):
        PG.limpia({"secciones": []})


def test_pagina_de_principio_a_fin(jv, estudio, monkeypatch, ask):          # noqa: F811
    monkeypatch.setattr(jv, "ai_chat", lambda m, **k: json.dumps(contenido()))
    monkeypatch.setitem(jv.mobile, "server", object())
    monkeypatch.setattr(jv, "_open_projector", lambda: None)
    ask("hazme una página sobre la parábola para 8B")
    code, p = list(jv.pg143["publicas"].items())[-1]
    h = open(p, encoding="utf-8").read()
    assert "data:image/jpeg;base64," in h and "Wikimedia Commons" in h and "http" not in h.split('id="d"')[0].replace("http-equiv", "")
    c = jv.mobile_app.test_client()
    assert c.get(f"/w/{code}").status_code == 200 and c.get("/w/otra").status_code == 404
    assert jv.app.test_client().get("/pagina-qr.png?c=" + code).mimetype == "image/png"


# ============================================================================ PÓDCAST
def guion_audio():
    return {"titulo": "El viaje de la gota", "personajes": [{"nombre": "Lucía", "voz": "mujer", "edad": "nina"}, {"nombre": "Don José", "voz": "hombre", "edad": "mayor"}],
            "escenas": [{"ambiente": a, "musica": m, "lineas": [{"quien": q, "texto": "(ríe) Mira cómo sube el agua del río hasta las nubes y después vuelve a caer en la montaña.", "como": c, "efecto": e}
                                                              for q, c, e in (("Narradora", "normal", ""), ("lucia", "normal", "trueno"), ("Don José", "radio", "explosion"))]} for a, m in (("lluvia", "calma"), ("volcán", "rock"))]}


def test_guion_del_podcast():
    g = AB.limpia(guion_audio())
    ls = [x for e in g["escenas"] for x in e["lineas"]]
    assert ls[0]["texto"] == AB.AVISO and len({x["p"]["voz"] for x in ls}) == 3 and "(" not in ls[1]["texto"]
    assert g["escenas"][1]["ambiente"] == "ninguno" and g["escenas"][1]["musica"] == "ninguna" and ls[3]["efecto"] == ""
    with pytest.raises(ValueError):
        AB.limpia({"escenas": []})


def test_sonidos_sanos():
    for a in AB.AMBIENTES[:-1]:
        x = AB.fondo(a)
        assert x.shape[1] == 2 and np.isfinite(x).all() and .03 < np.sqrt((x ** 2).mean()) < .4
        assert abs(x[0] - x[-1]).max() < max(.05, 1.5 * np.abs(np.diff(x[:44100], axis=0)).max()), a           # la unión no suena
    for a in AB.EFECTOS:
        assert np.isfinite(AB.efecto(a)).all() and AB.efecto(a).max() <= 1


def test_podcast_de_principio_a_fin(jv, estudio, monkeypatch, tmp_path, ask):   # noqa: F811
    monkeypatch.setattr(jv, "ai_chat", lambda m, **k: json.dumps(guion_audio()))
    monkeypatch.setitem(jv.am143, "voz", lambda t, p, dst: tono(dst + ".wav", 1.5, 300 if p["nombre"] == "Lucía" else 700))
    antes = set(jv.guiaviva.data["podcasts"])
    ask("haz un pódcast con ambiente sobre la Expedición Botánica para 8B")
    code = (set(jv.guiaviva.data["podcasts"]) - antes).pop()
    p = jv.guiaviva.data["podcasts"].pop(code)
    jv.guiaviva.save()
    assert os.path.getsize(p["mp3"]) > 100000 and p["guion"]["lineas"][-1]["quien"] == "Fuente"
    assert silencios.info(animar.ffmpeg_exe(), p["mp3"])["secs"] > 12


def test_parada_de_emergencia_y_trabajos(jv, monkeypatch):
    monkeypatch.setitem(jv.db143, "busy", True), monkeypatch.setitem(jv.db143, "stop", False), monkeypatch.setitem(jv.am143, "busy", True), monkeypatch.setitem(jv.am143, "stop", False)
    monkeypatch.setitem(jv.alto124, "on", False)
    jv.alto124_go()
    jv.alto124["on"] = False
    assert jv.db143["stop"] and jv.am143["stop"]
    assert isinstance(jv.jobs_list(), list)
