"""Pruebas de la 12.100: el puntero que mira (solo mira: nunca mueve el mouse ni hace clic)."""
import importlib
import json
import time

import pytest

import puntero as PT


def _M():
    return importlib.import_module("nucleo.puntero100")


def _wait(cond, secs=6):
    end = time.time() + secs
    while time.time() < end and not cond():
        time.sleep(.03)
    return cond()


@pytest.fixture()
def scr(jv, monkeypatch):
    """Pantalla, puntero e IA con visión simulados."""
    from PIL import Image, ImageGrab
    M = _M()
    st = {"cursor": (500, 400), "title": "Wikipedia - Google Chrome", "bbox": [], "prompts": [], "answer": "Es la torre Eiffel, en París.",
          "spoken": [], "opened": [], "hidden": []}
    monkeypatch.setattr(jv, "IS_WIN", True)
    monkeypatch.setattr(jv, "_pt_cursor", lambda: st["cursor"])
    monkeypatch.setattr(jv, "_pt_virtual", lambda: (0, 0, 1920, 1080))
    monkeypatch.setattr(jv, "_pt_title_at", lambda x, y: st["title"])
    monkeypatch.setattr(jv, "_foreground_title", lambda: st["title"])
    monkeypatch.setattr(jv, "_pt_hide_overlays", lambda h: st["hidden"].append(h))

    def grab(bbox=None, all_screens=False):
        st["bbox"].append((bbox, all_screens))
        return Image.new("RGB", (bbox[2] - bbox[0], bbox[3] - bbox[1]), (240, 240, 240))
    monkeypatch.setattr(ImageGrab, "grab", grab)
    monkeypatch.setattr(jv, "_vision_cfg", lambda: ({"kind": "nube"}, None))

    def chunks(cfg, prompt, path, history=()):
        st["prompts"].append(prompt)
        with Image.open(path) as im:
            st["img"] = im.copy()
        return iter([st["answer"][:10], st["answer"][10:]])
    monkeypatch.setattr(jv, "_vision_chunks", chunks)
    monkeypatch.setattr(jv, "speak", lambda text, *a, **k: st["spoken"].append(text))
    monkeypatch.setattr(jv, "open_window", lambda path, title="": st["opened"].append(path))
    monkeypatch.setattr(M.adjuntos, "recent", lambda seconds=1800, n=6: [])
    M.pt100.update(pending=None, charts={}, busy=False)
    yield {"M": M, "st": st}
    M.pt100.update(pending=None, busy=False)


# ─────────────────────────────────────────────── lógica pura
@pytest.mark.parametrize("frase,esperado", [
    ("¿qué es esto?", ("que_es", None)), ("mira esto", ("que_es", None)), ("qué es esta planta", ("que_es", None)),
    ("explícame esto", ("explicar", None)), ("qué significa esto", ("explicar", None)),
    ("tradúceme esto al inglés", ("traducir", "ingles")), ("traduce esto", ("traducir", None)), ("resume esto", ("resumir", None)),
    ("corrige esto", ("corregir", None)), ("qué dice aquí", ("que_dice", None)),
    ("hazme una gráfica con esta tabla", ("grafica", None)), ("convierte esta tabla en una gráfica", ("grafica", None)),
    ("¿cuánto es esto en pesos?", ("pesos", "pesos")), ("pásame esto a dólares", ("pesos", "dolares")),
    ("lee esto", None), ("ayúdame con esto", None), ("revisa este código", None), ("mira esto con la cámara", None),
    ("traduce este texto", None), ("resume este documento", None), ("explícame esta fórmula", ("explicar", None)), ("qué es eso", None), ("recuerda esto", None), ("qué hora es", None),
])
def test_frases(jv, frase, esperado):
    assert PT.pt_parse(jv.normalize(frase)) == esperado


def test_puro():
    assert PT.pt_parse("y cuantos pisos tiene", pending=True) == ("pregunta", "y cuantos pisos tiene")
    assert PT.pt_parse("lee esto", pending=True) == ("pregunta", "lee esto")      # tras el atajo, cualquier pregunta es sobre lo señalado
    assert PT.crop_box(100, 50, 0, 0, 1920, 1080) == (0, 0, 1000, 640)
    assert PT.crop_box(960, 540, 0, 0, 1920, 1080) == (460, 220, 1460, 860)
    assert PT.crop_box(-100, 300, -1920, 0, 3840, 1080) == (-600, 0, 400, 640)             # monitor a la izquierda
    assert PT.crop_box(10, 10, 0, 0, 800, 600) == (0, 0, 800, 600)                  # pantalla más chica que el recuadro
    ch = PT.parse_chart('Aquí está: {"titulo": "Notas 9A", "tipo": "torta", "etiquetas": ["P1", "P2", "P3"], '
                        '"series": [{"nombre": "Prom", "valores": ["3,5", 4.1, "x"]}]}')
    assert ch == {"titulo": "Notas 9A", "tipo": "torta", "etiquetas": ["P1", "P2", "P3"], "series": [{"nombre": "Prom", "valores": [3.5, 4.1, None]}]}
    neg = PT.parse_chart('{"tipo": "torta", "etiquetas": ["a", "b"], "series": [{"nombre": "", "valores": [5, -2]}]}')
    assert neg["tipo"] == "barras" and neg["titulo"] == "Gráfica"
    assert PT.parse_chart('{"error": "no hay datos"}') is None and PT.parse_chart("nada") is None
    assert PT.parse_chart('{"etiquetas": ["a", "b"], "series": [{"valores": [1]}]}') is None       # no cuadran
    assert PT.parse_amount('{"monto": "1,299.99", "moneda": "usd", "que": "audífonos"}') == {"monto": 1299.99, "moneda": "USD", "que": "audífonos"}
    assert PT.parse_amount('{"error": "no hay monto"}') is None and PT.parse_amount('{"monto": 3, "moneda": "dólar"}') is None
    assert PT.convert(20, "USD", "COP", 4000, {}) == 80000
    assert round(PT.convert(18, "EUR", "COP", 4000, {"EUR": 0.9})) == 80000
    assert round(PT.convert(80000, "COP", "USD", 4000, {}), 2) == 20 and PT.convert(1, "XYZ", "COP", 4000, {}) is None
    assert PT.money(80000.4) == "$80.000 pesos" and PT.money(1299.5, "USD") == "1.299,50 dólares"
    assert "círculo rojo" in PT.pt_prompt("que_es") and "francés" in PT.pt_prompt("traducir", "frances")
    assert "«y cuántos pisos»" in PT.pt_prompt("pregunta", "y cuántos pisos")


# ─────────────────────────────────────────────── con la pantalla simulada
def test_que_es_esto(jv, ask, scr):
    st = scr["st"]
    rec = jv._rec
    ask("Jarvis, ¿qué es esto?")
    assert _wait(lambda: any("Eiffel" in s for s in st["spoken"]))
    assert st["bbox"][0] == ((0, 80, 1000, 720), True)                    # 1000×640 alrededor del puntero, todos los monitores
    assert st["hidden"] == [True, False]                                    # esconde el HUD y el orbe solo para la foto
    assert st["img"].getpixel((500 + 30, 320)) == (255, 30, 30)            # el círculo rojo marca lo señalado
    assert "círculo rojo" in st["prompts"][0]
    assert _wait(lambda: not scr["M"].pt100["busy"])
    assert jv.chat_history[-1]["content"].startswith("Es la torre Eiffel")
    assert not rec.replies or all("No pude" not in r for r, _ in rec.replies)


def test_ventana_privada(jv, ask, scr):
    scr["st"]["title"] = "Bancolombia - Sucursal Virtual Personas"
    who, msg = ask("explícame esto")
    assert "privada" in msg and scr["st"]["bbox"] == []


def test_no_le_quita_frases_a_otros(jv, scr, monkeypatch):
    M = scr["M"]
    assert M.puntero100_voice("traduce esto al inglés: hola", jv.normalize("traduce esto al ingles: hola")) is False
    monkeypatch.setattr(M.adjuntos, "recent", lambda seconds=1800, n=6: [{"nombre": "foto.jpg"}])
    assert M.puntero100_voice("¿qué es esto?", "que es esto") is False     # acaba de subir un archivo: es sobre el archivo
    assert scr["st"]["bbox"] == []


def test_grafica_de_una_tabla(jv, ask, scr):
    st = scr["st"]
    st["answer"] = json.dumps({"titulo": "Asistencia por curso", "tipo": "barras", "etiquetas": ["6A", "6B", "7A"],
                               "series": [{"nombre": "Asistencia", "valores": [92, 88, 95]}]})
    rec = jv._rec
    ask("hazme una gráfica con esta tabla")
    assert _wait(lambda: any("Asistencia por curso" in r for r, _ in rec.replies))
    assert st["opened"] and st["opened"][0].startswith("/puntero/grafica/") and st["spoken"] == []
    html = jv.app.test_client().get(st["opened"][0]).get_data(as_text=True)
    assert "Asistencia por curso" in html and '"etiquetas": ["6A", "6B", "7A"]' in html
    assert jv.app.test_client().get(st["opened"][0], environ_base={"REMOTE_ADDR": "10.0.0.2"}).status_code == 403
    st["answer"] = '{"error": "no hay datos"}'
    rec.clear()
    ask("hazme una gráfica con estos datos")
    assert _wait(lambda: any("No encontré una tabla" in r for r, _ in rec.replies))


def test_cuanto_es_en_pesos(jv, ask, scr, monkeypatch):
    st = scr["st"]
    st["answer"] = '{"monto": 20, "moneda": "USD", "que": "una suscripción"}'
    monkeypatch.setattr(jv, "fx_rates", lambda need_crypto=False: ((4000.0, "2026-12-15", ""), {"COP": 4010.0, "EUR": 0.9}, {}))
    rec = jv._rec
    ask("¿cuánto es esto en pesos?")
    assert _wait(lambda: any("unos $80.000 pesos" in r for r, _ in rec.replies))
    assert any("20,00 dólares (una suscripción)" in r for r, _ in rec.replies)


def test_atajo_y_pregunta(jv, ask, scr, monkeypatch):
    st, M = scr["st"], scr["M"]
    listened = []
    monkeypatch.setattr(jv, "activate_listening", lambda allow_live=True: listened.append(allow_live))
    monkeypatch.setitem(jv.settings, "wake_window", 30)
    jv.pt_hotkey()                                                          # Ctrl+Alt+P: mira YA, con el puntero aquí
    assert listened == [False] and M.pt100["pending"] and st["bbox"][0][0] == (0, 80, 1000, 720)
    st["cursor"] = (1800, 1000)                                             # luego mueve el mouse: la foto ya se tomó
    st["answer"] = "Se construyó entre 1887 y 1889."
    ask("y en qué año la construyeron")
    assert _wait(lambda: any("1887" in s for s in st["spoken"]))
    assert len(st["bbox"]) == 1 and "«y en que ano la construyeron»" in st["prompts"][0] and M.pt100["pending"] is None


def test_atajo_sin_decir_nada(jv, scr, monkeypatch):
    st, M = scr["st"], scr["M"]
    monkeypatch.setattr(jv, "activate_listening", lambda allow_live=True: None)
    monkeypatch.setitem(jv.settings, "wake_window", 0)
    jv.pt_hotkey()
    assert _wait(lambda: any("Eiffel" in s for s in st["spoken"]), 8)       # no dijo nada: explica qué es
    assert "Di qué es lo que señala" in st["prompts"][0]


def test_atajo_cancelar(jv, ask, scr, monkeypatch):
    monkeypatch.setattr(jv, "activate_listening", lambda allow_live=True: None)
    monkeypatch.setitem(jv.settings, "wake_window", 30)
    jv.pt_hotkey()
    who, msg = ask("cancela")
    assert msg == "Listo." and scr["M"].pt100["pending"] is None
