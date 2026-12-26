"""12.131: subtítulos en vivo, el quiz de lo que se explicó y ordenar Descargas."""
import json
import os
import time

import pytest

import aprobaciones
import clasevoz as CV
import ordenar as OR
from test_12128 import espera, si


@pytest.fixture(autouse=True)
def _limpio(jv, monkeypatch, tmp_path):
    antes, d = list(aprobaciones.items), aprobaciones._dir
    aprobaciones.items[:] = []
    monkeypatch.setitem(jv.settings, "output_dir", str(tmp_path / "docs"))
    monkeypatch.setattr(jv, "CONFIG_DIR", str(tmp_path / "conf"))
    monkeypatch.setitem(jv.settings, "mic_enabled", True)
    monkeypatch.setitem(jv.settings, "mobile_enabled", True)
    monkeypatch.setattr(jv, "open_window", lambda *a: None)
    monkeypatch.setattr(jv, "parakeet_ready", lambda: False)
    for k in ("text", "notes", "kind"):
        monkeypatch.setitem(jv.tr_last, k, "")
    jv.tts_playing.clear()
    yield
    jv.sv131_stop()
    jv.sv131_borra()
    aprobaciones.items[:], aprobaciones._dir = antes, d


@pytest.fixture
def avisos(jv, monkeypatch):
    out = []
    monkeypatch.setattr(jv, "notify", lambda t, o="JARVIS": out.append(t))
    return out


# ============================================================================ SUBTÍTULOS
@pytest.mark.parametrize("s,o", [("pon subtitulos en vivo", ("pon",)), ("subtitula la clase", ("pon",)), ("subtitula el video", None), ("quita los subtitulos", ("quita",)), ("haz un quiz de esta clase", ("quiz", "quiz", 10)),
                                 ("haz un quiz de 5 preguntas de lo que acabo de explicar", ("quiz", "quiz", 5)), ("haz un quiz sobre la clase social", None), ("resume mi semana", None), ("resume la clase", ("resume",))])
def test_frases(s, o):
    assert CV.orden(s) == o


def test_frase_legible_y_recorte():
    assert CV.frase("la célula es la unidad de la vida") == "La célula es la unidad de la vida." and CV.frase("qué es una célula") == "¿Qué es una célula?"
    t = "".join(f"parte{i} " for i in range(5000))
    r = CV.recorte(t, 2000)
    assert len(r) < 2100 and r.startswith("parte0 ") and r.rstrip().endswith("parte4999")


class Rec:
    """Un reconocedor de mentira: cada trozo de audio es una palabra; el silencio cierra la frase."""
    def __init__(self):
        self.p = []

    def AcceptWaveform(self, d):
        if d == b"|":
            return True
        self.p.append(d.decode())
        return False

    def PartialResult(self):
        return json.dumps({"partial": " ".join(self.p)})

    def Result(self):
        t, self.p = " ".join(self.p), []
        return json.dumps({"text": t})
    FinalResult = Result


def dice(jv, t):
    for w in t.split():
        jv.sv131_feed(w.encode())
    jv.sv131_feed(b"|")


@pytest.fixture
def subt(jv, monkeypatch):
    monkeypatch.setitem(jv.sv131, "hacer", Rec)


def test_subtitulos_en_el_proyector_y_el_celular(jv, ask, subt):
    assert "Subtítulos puestos" in ask("pon subtítulos en vivo")[1]
    dice(jv, "la célula es la unidad de la vida")
    dice(jv, "jarvis siguiente diapositiva")
    dice(jv, "qué es el núcleo")
    jv.sv131_feed("las".encode())
    assert espera(lambda: jv.sv131["parcial"] == "las")
    c = jv.app.test_client()
    d = c.get("/subtitulos/datos").get_json()
    assert [x["t"] for x in d["lineas"]] == ["La célula es la unidad de la vida.", "¿Qué es el núcleo?"] and d["parcial"] == "las" and d["on"]      # la orden a Jarvis no se proyecta
    dice(jv, "plantas")
    assert espera(lambda: len(jv.sv131["lineas"]) == 3)
    assert [x["t"] for x in c.get(f"/subtitulos/datos?v={d['v']}").get_json()["lineas"]] == ["Las plantas."]      # solo lo nuevo
    m, code = jv.mobile_app.test_client(), jv.sv131["code"]
    assert m.get(f"/s/{code}").status_code == 200 and m.get("/s/otro99").status_code == 404
    assert len(m.get(f"/s/{code}/datos").get_json()["lineas"]) == 3 and m.get("/s/otro99/datos").get_json()["lineas"] == []
    assert c.get("/subtitulos").status_code == 200 and c.get("/subtitulos-qr.png").status_code == 200
    ask("quita los subtítulos")
    assert not jv.sv131["on"] and m.get(f"/s/{code}/datos").get_json() == {"on": False, "clase": 0, "v": 0, "lineas": [], "parcial": ""}      # al terminar, el enlace muere
    jv._sv_vence = jv.sv131["fin"]
    import nucleo.clasevoz131 as M
    M._sv_vence131(jv.sv131["fin"])
    assert jv.sv131_texto() == ""


def test_lo_que_dice_jarvis_no_es_la_clase(jv, subt):
    jv.sv131_start()
    jv.tts_playing.set()
    dice(jv, "hola soy jarvis")
    jv.tts_playing.clear()
    dice(jv, "buenos días")
    assert espera(lambda: jv.sv131["lineas"]) and [x["t"] for x in jv.sv131["lineas"]] == ["Buenos días."]


def test_parakeet_corrige_la_linea(jv, subt, monkeypatch):
    monkeypatch.setattr(jv, "parakeet_ready", lambda: True)
    monkeypatch.setattr(jv, "_parakeet_transcribe", lambda raw: "La célula, ¿qué es?")
    jv.sv131_start()
    for _ in range(3):
        jv.sv131_feed(b"x" * 8000)
    jv.sv131_feed(b"|")
    assert espera(lambda: jv.sv131["lineas"] and jv.sv131["lineas"][0]["t"] == "La célula, ¿qué es?")


def test_quiz_con_lo_que_se_explico(jv, ask, subt, monkeypatch):
    pedidos = []
    monkeypatch.setattr(jv, "generate_material", lambda *a, **k: pedidos.append((a, k)))
    assert "Todavía no tengo el texto" in ask("haz un quiz de esta clase")[1] and not pedidos
    jv.sv131_start()
    dice(jv, "hoy vimos poco")
    assert espera(lambda: jv.sv131["lineas"])
    assert "apenas 3 palabras" in ask("haz un quiz de esta clase")[1]
    for i in range(12):
        dice(jv, f"la mitocondria número {i} produce energía")
    assert espera(lambda: len(jv.sv131["lineas"]) == 13)
    ask("haz un quiz de 5 preguntas de lo que acabo de explicar")
    assert "mitocondria" in pedidos[0][0][0] and pedidos[0][0][1:] == ("quiz", 5)
    jv.sv131_borra()
    jv.tr_last.update(text="la fotosíntesis ocurre en las hojas " * 20, kind="acta")
    ask("haz un quiz de esta clase")                    # también con la clase grabada desde el celular
    assert "fotosíntesis" in pedidos[1][0][0]


def test_guardar_y_resumir(jv, ask, subt, monkeypatch, avisos):
    monkeypatch.setattr(jv, "ai_chat", lambda m, **k: "Vimos la mitocondria." if "mitocondria" in m[0]["content"] else "mal")
    jv.sv131_start()
    for i in range(12):
        dice(jv, f"la mitocondria número {i} produce energía")
    assert espera(lambda: len(jv.sv131["lineas"]) == 12)
    ask("resume la clase")
    assert espera(lambda: avisos == ["Vimos la mitocondria."])
    assert "Quedó en Transcripciones" in ask("guarda el texto de la clase")[1]


def test_la_escucha_no_se_frena(jv, subt):
    jv.sv131_start()
    q = jv.sv131["q"]
    t = time.time()
    for _ in range(2000):
        jv.sv131_feed(b"x")
    assert time.time() - t < 1 and q.qsize() <= 240


# ============================================================================ ORDENAR
@pytest.mark.parametrize("n,c", [("Notas 7A.xlsx", "7A"), ("taller_7-a.docx", "7A"), ("Foto 17A.png", ""), ("Plan 7 a 8.docx", ""), ("Lista 7A y 7B.pdf", ""), ("GRADO 7°B final.pdf", "7B")])
def test_curso_en_el_nombre(n, c):
    assert OR.curso_de(n, ["7A", "7B", "11A"]) == c


@pytest.fixture
def desc(jv, monkeypatch, tmp_path):
    b = tmp_path / "Descargas"
    b.mkdir()
    fs = {"Notas 7A.xlsx": "a", "circular.pdf": "b", "circular (1).pdf": "b", "foto.jpg": "c", "Juego.exe": "d", "bajando.crdownload": "e", "taller Matemáticas.docx": "f", "raro.xyz": "g"}
    for i, (n, t) in enumerate(fs.items()):
        (b / n).write_text(t)
        os.utime(b / n, (time.time() - 9999 + i, time.time() - 9999 + i))
    (b / "recien.pdf").write_text("z")                   # acaba de llegar: puede seguir bajando
    (b / "Mi carpeta").mkdir()
    (b / "Mi carpeta" / "x.pdf").write_text("no tocar")
    monkeypatch.setitem(jv.or131, "base", str(b))
    import aula
    monkeypatch.setitem(aula.data, "cursos", {"7A": ["Ana"]})
    monkeypatch.setattr(jv, "subject_choices", lambda: ["Matemáticas", "Ciencias Naturales"])
    return b


def test_ordenar_pide_permiso_y_se_devuelve(jv, ask, desc, avisos):
    antes = sorted(p.name for p in desc.iterdir())
    ask("ordena mis descargas")
    assert espera(lambda: aprobaciones.pending())
    time.sleep(0.1)
    assert sorted(p.name for p in desc.iterdir()) == antes      # nada se mueve sin tu «sí»
    p = aprobaciones.pending()[0]
    assert "7 archivos" in p["titulo"] and "circular (1).pdf → Repetidos" in p["detalle"]
    si(jv)
    assert espera(lambda: avisos)
    ok = {"Cursos/7A/Notas 7A.xlsx", "PDF/circular.pdf", "Repetidos/circular (1).pdf", "Imágenes/foto.jpg", "Instaladores/Juego.exe", "Materias/Matemáticas/taller Matemáticas.docx", "Otros/raro.xyz"}
    assert all((desc / x).is_file() for x in ok) and (desc / "bajando.crdownload").exists() and (desc / "recien.pdf").exists() and (desc / "Mi carpeta" / "x.pdf").exists()
    (desc / "foto.jpg").write_text("otra")              # llegó otra con el mismo nombre: no se pisa
    assert "Devolví 7 archivos" in ask("devuelve los archivos")[1]
    assert (desc / "foto.jpg").read_text() == "otra" and (desc / "foto (2).jpg").read_text() == "c"
    assert not (desc / "Cursos").exists() and not (desc / "Repetidos").exists() and (desc / "Mi carpeta" / "x.pdf").exists()
    assert "No tengo nada que devolver" in ask("devuelve los archivos")[1]


def test_deshaz_lo_ultimo_tambien_sirve(jv, ask, desc, avisos):
    jv.or131_go(str(desc), jv.or131_plan(str(desc)))
    assert not (desc / "foto.jpg").exists()
    ask("deshaz lo último")
    assert (desc / "foto.jpg").exists()


def test_nada_que_ordenar(jv, ask, monkeypatch, tmp_path, avisos):
    monkeypatch.setitem(jv.or131, "base", str(tmp_path))
    ask("ordena el escritorio")
    assert espera(lambda: avisos) and "ya está en orden" in avisos[0] and not aprobaciones.pending()
