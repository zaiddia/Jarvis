"""12.159: cristal con el fondo de escritorio, pista de qué usar y relevo entre las IA."""
import io
import time

import pytest

import consejero as CO
import cristal as CR

LISTAS = {"groq", "gemini", "anthropic"}
NOM = {"groq": "Groq", "gemini": "Gemini", "anthropic": "Claude"}


# ---------------------------------------------------------------- la pista
@pytest.mark.parametrize("d,k", [
    ("hazme una página web sobre los ecosistemas", "codigo"), ("crea un video sobre el agua", "video"), ("genera una imagen de un colibrí", "imagen"), ("me conviene comprar un portátil o una tablet", "decidir"),
    ("resuelve este problema de probabilidad", "razonar"), ("escribe un artículo sobre la escuela rural", "largo"), ("busca antecedentes sobre deserción escolar con fuentes", "investigar"),
    ("busca tres videos de células, haz un quiz y dime el dólar", "varias"), ("prepárame una presentación de la fotosíntesis", "documento"),
    ("hola, cómo estás hoy", ""), ("sube el volumen al 40", ""), ("abre el estudio de video", ""), ("pídele a antigravity que cree una imagen", ""), ("qué hora es en Madrid", ""), ("cuéntame del video de ayer", "")])
def test_trabajo(d, k):
    assert CO.trabajo(d) == k


def test_consejo():
    c = CO.consejo("hazme una página web sobre los ecosistemas", "groq", LISTAS, NOM)
    assert c["ia"] == {"id": "anthropic", "nombre": "Claude"} and c["util"]["orden"] == "abre el estudio de código"
    assert CO.consejo("hazme una página web sobre los ecosistemas", "anthropic", LISTAS, NOM)["ia"] is None      # la tuya ya es de las buenas
    assert CO.consejo("hazme una página web sobre los ecosistemas", "groq", LISTAS, NOM, calladas=("codigo",)) is None
    assert CO.consejo("genera una foto realista de un colibrí", "groq", LISTAS, NOM, True)["util"]["orden"].startswith("pídele a antigravity: genera una foto")
    assert CO.orden("no me sugieras qué usar") == ("no",) and CO.orden("sugiéreme qué usar") == ("si",) and CO.orden("¿qué IA me conviene para programar una página web?")[0] == "cual"


def test_pista_en_jarvis(jv, ask, monkeypatch):
    import nucleo.consejero159 as C
    monkeypatch.setattr(C, "_listas159", lambda texto="": set(LISTAS))
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    monkeypatch.setitem(jv.settings, "ai_provider", "groq")
    monkeypatch.setitem(jv.settings, "guide_mute", "")
    monkeypatch.setitem(jv.settings, "guide_on", True)
    jv.co159["no"].clear()
    t = "hazme una página web sobre los ecosistemas"
    assert jv.handle_consejo159({"texto": t})["k"] == "codigo"
    env = []
    monkeypatch.setattr(jv, "submit_command", lambda x, s="texto": env.append(x))
    assert jv.handle_consejo159_usa({"texto": t, "ia": "anthropic"})["ok"] and env == [t] and not jv.handle_consejo159_usa({"texto": t, "ia": "xai"})["ok"]
    jv.co159_empieza(t)
    monkeypatch.setitem(jv.settings, "anthropic_api_key", "k")
    assert jv.co159_cfg()["ai_provider"] == "anthropic" and jv._ai_cfg()["ai_provider"] == "anthropic"
    jv.co159_empieza("otra cosa")
    assert jv.co159_cfg() is None and jv.settings["ai_provider"] == "groq"           # solo esa vez
    assert not jv.handle_consejo159_no({"k": "codigo"}) and not jv.handle_consejo159_no({"k": "codigo"}) and "vuelvo" in jv.handle_consejo159_no({"k": "codigo"})["msg"]
    assert jv.handle_consejo159({"texto": t}) == {}
    ask("sugiéreme qué usar")
    assert jv.handle_consejo159({"texto": t})["k"] == "codigo"
    ask("no me sugieras qué usar")
    assert jv.handle_consejo159({"texto": t}) == {}
    assert "Claude" in ask("¿qué IA me conviene para programar una página web?")[1]


# ---------------------------------------------------------------- el relevo
@pytest.fixture
def relevo(jv, monkeypatch):
    import nucleo.relevo159 as R
    a, b = {"ai_provider": "groq", "label": "Groq", "model": "a", "kind": "openai", "spec": {}}, {"ai_provider": "gemini", "label": "Gemini", "model": "b", "kind": "gemini", "spec": {}}
    monkeypatch.setattr(R, "_otra159", lambda cfg, trab: b)
    monkeypatch.setattr(R, "_espera159", lambda cfg, trab: 0.1)
    vio = []
    monkeypatch.setattr(jv, "ia125_note", lambda c: (getattr(jv._tl, "ia159_cap", None) if getattr(jv._tl, "ia159_cap", None) is not None else vio).append(c))
    return a, b, vio


def _da(jv, cfg, v, seg=0.0, falla=None):
    def f(*_a):
        time.sleep(seg)
        if falla:
            raise jv.AIError(falla)
        jv.ia125_note(cfg)
        return v
    return f


def test_relevo(jv, relevo):
    a, b, vio = relevo
    assert jv.carrera159(a, "charla", _da(jv, a, "A"), _da(jv, b, "B")) == "A" and vio[-1] is a      # a tiempo: solo la tuya
    n = jv.re159["veces"]
    assert jv.carrera159(a, "charla", _da(jv, a, "A", 1.5), _da(jv, b, "B")) == "B" and vio[-1] is b and jv.re159["veces"] == n + 1
    assert jv.carrera159(a, "charla", _da(jv, a, "A", 0.4), _da(jv, b, "B", falla="sin cupo")) == "A"      # la segunda falló: se espera a la tuya
    with pytest.raises(jv.AIError, match="uno"):
        jv.carrera159(a, "charla", _da(jv, a, "", 0.3, "uno"), _da(jv, b, "", 0.3, "dos"))
    assert getattr(jv._tl, "ia159_cap", None) is None


def test_relevo_no_aplica(jv, monkeypatch):
    import nucleo.relevo159 as R
    c = {"ai_provider": "groq", "label": "Groq", "model": "a", "kind": "openai", "spec": {}}
    monkeypatch.setattr(R.A155, "_nube155", lambda *a, **k: ["groq", "gemini"])
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    monkeypatch.setitem(jv.settings, "gemini_api_key", "k")
    monkeypatch.setitem(jv.settings, "gemini_model", "m")
    assert R._otra159(c, "charla")["ai_provider"] == "gemini"
    assert R._otra159({**c, "code": True}, "charla") is None and R._otra159({**c, "spec": {"thinks": True}}, "charla") is None
    monkeypatch.setitem(jv.settings, "ai_backup_provider", "off")
    assert R._otra159(c, "charla") is None


def test_salud(jv, monkeypatch):
    monkeypatch.setattr(jv, "c73_keys", lambda: {"groq", "gemini"})
    monkeypatch.setitem(jv.c73["down"], "gemini", time.time() + 400)
    monkeypatch.setitem(jv.c73["why"], "gemini", "quota")
    s = jv.co159_salud()
    assert s["nube:groq"]["e"] == "lista" and "sin cupo · vuelve en 7 min" == s["nube:gemini"]["t"]


# ---------------------------------------------------------------- el cristal
def test_cristal_se_lee_siempre():
    from PIL import Image, ImageStat
    for c in ((255, 255, 255), (255, 200, 60), (10, 10, 10)):
        v = CR.vidrio(CR.acomoda(Image.new("RGB", (800, 600), c), 1920, 1080))
        assert v.size == (960, 540) and ImageStat.Stat(v.convert("L")).mean[0] < 90       # texto blanco: contraste de sobra
    im = CR.acomoda(Image.new("RGB", (100, 100), (255, 0, 0)), 1920, 1080, "6", (0, 0, 255))
    assert im.getpixel((5, 270))[2] == 255 and im.getpixel((480, 270))[0] == 255


@pytest.mark.parametrize("d,o", [("pon el cristal más transparente", ("nivel", 20)), ("cristal menos transparente", ("nivel", -20)), ("pon las ventanas más opacas", ("nivel", -20)),
                                 ("quita el fondo de escritorio del cristal", ("escritorio", False)), ("muestra mi fondo de escritorio en las ventanas", ("escritorio", True)), ("cambia el fondo de escritorio", None), ("abre las ventanas", None)])
def test_cristal_orden(d, o):
    assert CR.orden(d) == o


def test_cristal_rutas(jv, ask, monkeypatch, tmp_path):
    from PIL import Image
    f = tmp_path / "f.png"
    Image.new("RGB", (640, 360), (40, 160, 200)).save(f)
    monkeypatch.setattr(jv, "_cr_lee159", lambda: (str(f), "10", (0, 0, 0), (1920, 1080)))
    monkeypatch.setitem(jv.settings, "look", "stark")
    monkeypatch.setitem(jv.settings, "glass_desktop", True)
    monkeypatch.setitem(jv.settings, "glass_level", 60)
    c = jv.app.test_client()
    d = c.get("/cristal159").get_json()
    assert d["fondo"] and d["nivel"] == 60
    r = c.get("/cristal159/fondo.jpg")
    assert Image.open(io.BytesIO(r.data)).size == (960, 540)
    assert c.get("/cristal159/fondo.jpg", environ_base={"REMOTE_ADDR": "192.168.1.9"}).status_code == 403      # tu fondo no sale de este equipo
    ask("pon el cristal más transparente")
    assert jv.settings["glass_level"] == 80
    f.write_bytes(b"no es una imagen")
    jv.cr159["k"] = None
    assert c.get("/cristal159/fondo.jpg").status_code == 404
    ask("quita el fondo de escritorio del cristal")
    assert c.get("/cristal159").get_json()["fondo"] == ""


def test_cristal_en_las_ventanas(jv):
    c = jv.app.test_client()
    h = c.get("/?size=expandido").get_data(as_text=True)
    assert "js/cristal.js" in h and "js/consejero.js" in h and "html.lq" in h
    assert "js/vidrio.js" in c.get("/ajustes").get_data(as_text=True)


def test_el_cristal_no_toca_los_otros_estilos(jv):
    import os
    import re
    css = re.sub(r"/\*.*?\*/", "", open(os.path.join(jv.APP_DIR, "templates", "_liquido.css"), encoding="utf-8").read(), flags=re.S)
    assert css.count("{") == css.count("}") and "{{" not in css and "{%" not in css
    for s in re.findall(r"(?m)^([^\s@}][^{]*)\{", css):
        assert s.startswith(("html.lq", ".crz", ".guia159", ".ap-salud", '[data-size="orbe"] .guia159')), s[:80]
