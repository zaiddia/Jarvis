"""12.141: pedirle imágenes a Antigravity: entender la petición y traer la imagen que deja en su carpeta interna."""
import os
import time

import pytest

import antigravity as GR
import test_12133 as A
from test_12128 import espera
from test_12133 import agy, avisos  # noqa: F401

PNG = b"\x89PNG\r\n\x1a\n" + b"x" * 9000
JPG = b"\xff\xd8\xff\xe0" + b"y" * 9000

FRASES = ["crea con Antigravity una imagen realista de un botánico dibujando una orquídea, y guárdala en la carpeta del trabajo", "pídele a Antigravity que cree una imagen realista de un cóndor",
          "dile a Antigravity que me haga una imagen realista de un colibrí", "solicítale a Antigravity que genere una imagen realista de un río", "Jarvis, por favor solicita a Antigravity crear una imagen realista de un tigre",
          "pide a antigravity que cree una imagen de un tigre", "quiero que le pidas a Antigravity que cree una imagen de un tigre", "¿puedes pedirle a Antigravity que genere una foto realista de un volcán?",
          "necesito que Antigravity cree una imagen realista de un gato", "genera con antigravity una foto de Cali", "pídele a antigraviti una imagen realista de un tigre", "pídele a antigravedad que cree una imagen de un río",
          "que Antigravity cree una imagen de un perro", "usa anti grabity para crear una imagen de un perro", "dígale a Antigravity que dibuje un cóndor"]


@pytest.mark.parametrize("s", FRASES)
def test_se_entiende_como_se_diga(s):
    o = GR.orden(s)
    assert o and o[0] == "haz" and GR.es_imagen(o[1]) and "gravi" not in GR.norm(o[1])


@pytest.mark.parametrize("s", ["¿qué es la antigravedad?", "escribe un cuento sobre la antigravedad", "crea un recordatorio para abrir Antigravity mañana", "crea una tarea de estudiar con Antigravity el lunes", "me gusta Antigravity",
                               "pregúntale a Antigravity qué hora es", "¿cómo le pido a Antigravity una imagen?", "crea una imagen realista de un cóndor"])
def test_lo_que_no_es_para_antigravity(s):
    assert GR.orden(s) is None


def test_una_imagen_no_es_un_juego_con_imagenes():
    assert not any(GR.es_imagen(x) for x in ("crea un juego con imágenes de animales", "crea una página de fotos", "crea un programa para editar fotos", "haz una presentación"))
    assert GR.orden("dile a Antigravity que pare") == ("para",)
    assert "SVG" in GR.prompt_imagen("crea una foto") and "no ejecutes comandos" in GR.prompt_imagen("x")


def test_solo_las_de_esta_conversacion(tmp_path):
    b = tmp_path / ".gemini" / "antigravity-cli" / "brain"
    for conv, n, d in (("conv-123456", "buena.png", JPG), ("conv-123456", "buena_thumb.png", PNG), ("conv-123456", "nota.png", b"<svg>" * 2000), ("conv-otra99", "ajena.png", PNG), ("conv-123456", "vieja.png", PNG)):
        (b / conv).mkdir(parents=True, exist_ok=True)
        (b / conv / n).write_bytes(d)
    os.utime(b / "conv-123456" / "vieja.png", (1, 1))
    r = GR.imagenes_de(str(tmp_path), "conv-123456", time.time() - 5)
    assert [(os.path.basename(p), e) for p, e in r] == [("buena.png", ".jpg")]           # la extensión, por lo que es y no por el nombre
    assert GR.imagenes_de(str(tmp_path), "../..", 0) == [] and GR.imagenes_de(str(tmp_path / "no"), "conv-123456", 0) == []


@pytest.fixture
def pinta(jv, agy, monkeypatch, tmp_path):  # noqa: F811
    """El Antigravity de mentira deja la imagen en su carpeta interna y no en la del trabajo, como el de verdad."""
    abiertos, casa = [], tmp_path / "casa"
    casa.mkdir()
    f = tmp_path / "agy.py"
    s = f.read_text(encoding="utf-8")
    s = s.replace('open("index.html", "a", encoding="utf-8").write("<h1>Fracciones ½</h1>"); open("juego.bat", "w").write("x")',
                  'd = os.path.join(os.environ["CASA"], ".gemini", "antigravity-cli", "brain", "conv-123456"); os.makedirs(d, exist_ok=True)\n'
                  'if modo != "sin": open(os.path.join(d, f"img_{time.time_ns()}.png"), "wb").write(b"\\xff\\xd8\\xff" + b"z" * 9000)')
    assert "CASA" in s
    f.write_text(s, encoding="utf-8")
    monkeypatch.setenv("CASA", str(casa))
    import nucleo.antigravity133 as M
    real = os.path.expanduser
    monkeypatch.setattr(M.os.path, "expanduser", lambda p: str(casa) if p == "~" else real(p))
    monkeypatch.setattr(jv, "_open_doc", lambda p: abiertos.append(p) or True)
    return agy, abiertos


def test_de_la_frase_a_la_imagen_y_un_cambio(jv, ask, pinta, avisos):  # noqa: F811
    visto, abiertos = pinta
    ask("solicítale a Antigravity que genere una imagen realista de un cóndor")
    assert espera(lambda: avisos and not jv.gy133["on"])
    assert "creó la imagen" in avisos[-1] and abiertos and abiertos[0].endswith(".jpg") and os.path.getsize(abiertos[0]) > 9000
    a = visto()[0]["args"]
    assert "--sandbox" in a and "accept-edits" in a and not any("skip-permissions" in x for x in a) and "generar imágenes" in a[a.index("-p") + 1]
    n = len(avisos)
    ask("Antigravity, ponle más luz")
    assert espera(lambda: len(avisos) > n and not jv.gy133["on"])
    assert len(abiertos) == 2 and abiertos[1] != abiertos[0] and os.path.dirname(abiertos[1]) == os.path.dirname(abiertos[0]) and "Edítala" in " ".join(visto()[-1]["args"])


def test_si_no_entrega_imagen_lo_dice(jv, ask, pinta, avisos, monkeypatch):  # noqa: F811
    monkeypatch.setenv("MODO", "sin")
    ask("pídele a Antigravity que cree una imagen realista de un cóndor")
    assert espera(lambda: avisos and not jv.gy133["on"])
    assert "no entregó ninguna imagen" in avisos[-1] and "mi propio generador" in avisos[-1] and not pinta[1]


@pytest.mark.parametrize("s", FRASES)
def test_nadie_se_lleva_la_frase_antes(jv, ask, monkeypatch, s):
    ido = []
    monkeypatch.setattr(jv, "antigravity133_voice", lambda text, t, o=None: bool(GR.orden(text)) and (ido.append(text) or True))
    ask(s)
    assert ido, "otra función se quedó con la frase"


assert A
