"""Pruebas de la 12.103: stickers y recortables sin fondo, «quítale el fondo» y GIF animados."""
import os

import numpy as np
import pytest
from PIL import Image, ImageDraw

import recorte as RC


def _drawing(bg=(250, 250, 250), size=(800, 600)):
    im = Image.new("RGB", size, bg)
    d = ImageDraw.Draw(im)
    d.ellipse((50, 50, 250, 250), fill=(200, 50, 50), outline=(0, 0, 0), width=6)
    d.ellipse((120, 110, 160, 150), fill=(255, 255, 255))                     # el ojo blanco: no es fondo
    d.rectangle((400, 300, 600, 500), fill=(40, 120, 220), outline=(0, 0, 0), width=6)
    d.ellipse((620, 60, 700, 140), fill=(30, 200, 30), outline=(0, 0, 0), width=5)
    d.ellipse((705, 95, 720, 110), fill=(30, 200, 30))                         # una pieza pegada: va con su figura
    return im


# ─────────────────────────────────────────────── lógica pura
def test_quita_el_fondo_y_respeta_lo_blanco_de_adentro():
    a = np.asarray(RC.remove_background(_drawing()))[:, :, 3]
    assert a[10, 10] == 0 and a[580, 790] == 0
    assert a[130, 140] == 255 and a[150, 60] == 255 and a[400, 500] == 255
    assert RC.remove_background(_drawing(bg=(0, 200, 0))) is not None             # cualquier fondo liso
    ruido = Image.fromarray((np.random.default_rng(1).random((300, 300, 3)) * 255).astype(np.uint8))
    assert RC.remove_background(ruido) is None                                    # una foto: no así


def test_si_ya_es_transparente_se_deja():
    im = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((20, 20, 80, 80), fill=(255, 0, 0, 255))
    out = RC.remove_background(im)
    assert out.getpixel((50, 50))[3] == 255 and out.getpixel((2, 2))[3] == 0


def test_separa_figuras_y_arma_la_hoja():
    pieces = RC.split_pieces(RC.remove_background(_drawing()))
    assert len(pieces) == 3
    sheet = RC.cut_sheet(pieces)
    assert sheet.size == RC.LETTER and sheet.mode == "RGB"
    arr = np.asarray(sheet)
    assert (np.abs(arr.astype(int) - [150, 150, 150]).max(axis=2) < 30).sum() > 500     # la línea punteada para recortar
    assert RC.cut_sheet([]).size == RC.LETTER


@pytest.mark.parametrize("frase,hoja,tema", [
    ("hazme stickers de los planetas", True, "los planetas"),
    ("crea recortables de los animales de la granja", True, "los animales de la granja"),
    ("Jarvis, dibuja un perro con fondo transparente", False, "un perro"),
    ("hazme una imagen del sol sin fondo", False, "el sol"),
    ("hazme 6 pegatinas de frutas en acuarela", True, "frutas en acuarela"),
])
def test_pedidos_de_stickers(jv, frase, hoja, tema):
    t = jv.normalize(frase)
    assert RC.sticker_request(t) == (True, hoja)
    assert RC.sticker_subject(frase).lower() == tema


@pytest.mark.parametrize("frase", ["¿qué son los stickers?", "el carro está sin fondo de ahorro", "hazme una imagen del sol"])
def test_no_son_stickers(jv, frase):
    assert not RC.sticker_request(jv.normalize(frase))[0]


@pytest.mark.parametrize("frase,esperado", [
    ("hazme un gif del ciclo del agua", ("el ciclo del agua", 4)),
    ("crea una animación corta de la mitosis en 6 pasos", ("la mitosis", 6)),
    ("hazme un gif animado de una semilla que crece en tres etapas", ("una semilla que crece", 3)),
    ("hazme un gif", None),
    ("busca un gif de gatos", None),
])
def test_pedidos_de_gif(jv, frase, esperado):
    assert RC.gif_request(jv.normalize(frase)) == esperado


@pytest.mark.parametrize("frase,si", [("quítale el fondo", True), ("Jarvis, quita el fondo a esta foto", True),
                                     ("recorta esta imagen", True), ("quita el fondo de pantalla", False),
                                     ("cámbiale el fondo a azul", False)])
def test_quitar_fondo_frases(jv, frase, si):
    assert bool(RC.CUTOUT_RX.search(jv.normalize(frase))) == si


def test_plan_y_gif():
    assert RC.gif_plan_parse({"escena": "una planta", "cuadros": ["semilla", "brote", "flor"]}, 4) == ("una planta", ["semilla", "brote", "flor"])
    assert RC.gif_plan_parse({"escena": "x", "cuadros": ["uno"]}, 4) is None
    assert RC.gif_plan_parse("nada", 4) is None
    im = _drawing()
    data = RC.make_gif([im, im.transpose(Image.FLIP_LEFT_RIGHT), im.resize((500, 500))])
    assert data[:6] == b"GIF89a"
    import io
    g = Image.open(io.BytesIO(data))
    assert g.n_frames == 3 and g.size == (640, 480) and g.info.get("loop") == 0


# ─────────────────────────────────────────────── en Jarvis
@pytest.fixture()
def gen(jv, monkeypatch, tmp_path):
    """Un generador falso: dibuja figuras sobre blanco; si es una edición, la misma imagen corrida."""
    calls = []
    monkeypatch.setitem(jv.settings, "output_dir", str(tmp_path))
    monkeypatch.setattr(jv, "image_backend", lambda allow_cn=True: ("gemini", {}))
    monkeypatch.setattr(jv, "_open_doc", lambda p: True)
    monkeypatch.setattr(jv, "start_job", lambda label, fn, name="": fn())
    monkeypatch.setattr(jv, "notify", lambda text, origin="": jv._rec.replies.append((str(text), origin)))

    def fake(tema, estilo="", formato="", n=1, folder=None, src=None, instruccion=""):
        calls.append({"tema": tema, "src": src, "instr": instruccion, "folder": folder})
        folder = folder or os.path.join(str(tmp_path), "Imágenes")
        os.makedirs(folder, exist_ok=True)
        p = os.path.join(folder, f"img{len(calls)}.png")
        (Image.open(src).rotate(10, fillcolor=(250, 250, 250)) if src and "fondo por blanco" not in instruccion else _drawing()).save(p)
        return [p]
    monkeypatch.setattr(jv, "studio_generate", fake)
    return calls


def test_stickers_por_voz(jv, ask, gen, tmp_path):
    who, msg = ask("Jarvis, hazme stickers de los planetas")
    assert "planetas" in msg
    said = jv._rec.said()
    assert "Listos 3 stickers" in said
    folder = os.path.join(str(tmp_path), "Imágenes", "Stickers de los planetas")
    assert os.path.exists(os.path.join(folder, "hoja para recortar.pdf")) and os.path.exists(os.path.join(folder, "sticker 3.png"))
    assert Image.open(os.path.join(folder, "sticker 1.png")).mode == "RGBA"
    assert "fondo blanco liso" in gen[0]["tema"].lower()


def test_quitale_el_fondo_a_una_foto(jv, ask, gen, tmp_path, monkeypatch):
    foto = tmp_path / "foto.png"
    Image.fromarray((np.random.default_rng(2).random((300, 300, 3)) * 255).astype(np.uint8)).save(foto)
    monkeypatch.setattr(jv, "_studio_source", lambda *a: {"path": str(foto), "tema": "", "estilo": "", "formato": "",
                                                          "t": __import__("time").time(), "studio": False})
    who, msg = ask("quítale el fondo a esta foto")
    assert "quito el fondo" in msg
    assert gen and gen[0]["src"] == str(foto) and "blanco" in gen[0]["instr"]      # la foto: el generador le pone fondo blanco
    assert "sin fondo (PNG transparente)" in jv._rec.said()


def test_gif_por_voz(jv, ask, gen, tmp_path, monkeypatch):
    monkeypatch.setattr(jv, "ai_chat", lambda *a, **k: '{"escena": "una gota de agua", "cuadros": ["mar", "nube", "lluvia"]}')
    who, msg = ask("hazme un gif del ciclo del agua en 3 pasos")
    assert "3 cuadros" in msg
    assert "Lista la animación de 3 cuadros" in jv._rec.said()
    assert gen[1]["src"] == gen[0]["folder"] + os.sep + "img1.png" and "nube" in gen[1]["instr"]   # cada cuadro sale del anterior
    gifs = [f for f in os.listdir(os.path.join(str(tmp_path), "Imágenes")) if f.endswith(".gif")]
    assert len(gifs) == 1
