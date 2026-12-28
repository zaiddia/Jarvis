"""12.145: la película hecha por la API de Gemini: pide permiso con el precio, respeta el tope, no cobra dos veces y arma sola."""
import base64
import io
import json
import os
import urllib.error

import pytest

import cinegemini as CG
import flowcine as FL
from test_12128 import espera
from test_12143 import video
from test_12144 import flow  # noqa: F401

PIDE = "crea un cortometraje sobre el ciclo del agua para quinto con Gemini"


@pytest.mark.parametrize("s,q,c", [("haz la película con Gemini", "hace", "720p"), ("haz la película con Gemini en 360p", "hace", "360p"), ("sigue la película con Gemini", "hace", "720p"), ("repite la escena tres con Gemini", "repite", "720p"), ("¿cuánto cuesta la película con Gemini?", "costo", "720p"),
                                   ("¿cuánto llevo gastado en videos?", "gasto", "720p"), ("pon el tope de video en 10 dólares", "tope", "720p"), ("cancela la película con Gemini", "para", "720p"), ("hazme un video de 8 segundos con Gemini de un colibrí", "clip", "720p"),
                                   ("usa Gemini", "", ""), ("lleva la película a Flow", "", ""), ("repite la escena 3", "", ""), ("hazme un video de un volcán", "", "")])
def test_frases(s, q, c):
    o = CG.orden(s)
    assert (o and (o["q"], o["cal"])) == ((q, c) if q else None)


def test_peticion_y_respuesta():
    b = CG.cuerpo("hola", 30, True, "360p", b"x")
    assert b["response_format"] == {"type": "video", "resolution": "360p", "duration": "10s", "aspect_ratio": "9:16", "delivery": "uri"} and [i["type"] for i in b["input"]] == ["text", "image"]
    r = lambda **k: {"steps": [{"type": "thought"}, {"type": "model_output", "content": [dict(type="video", **k)]}]}      # noqa: E731
    assert CG.saca(r(uri="https://generativelanguage.googleapis.com/v1beta/files/abc123:download?alt=media")) == ("file", "abc123") and CG.saca(r(data=base64.b64encode(b"v").decode())) == ("data", b"v")
    for malo in (r(uri="https://malo.com/v1beta/files/abc123"), r(uri="https://generativelanguage.googleapis.com.malo.co/v1beta/files/abc123"), {}, {"steps": None}):
        with pytest.raises(ValueError):
            CG.saca(malo)
    assert CG.modelo_nuevo(["models/gemini-omni-1.2-flash", "models/gemini-omni-1.10-flash", "models/gemini-omni-flash-preview"]) == "gemini-omni-1.10-flash" and CG.costo(48, "720p") == 4.8


class Google:
    """Los servidores de Google, de mentira."""

    def __init__(self, tmp):
        self.v = open(video(tmp / "g.mp4", 1), "rb").read()
        self.pide, self.falla = [], []

    def __call__(self, req, timeout=0):
        u = req.full_url
        assert u.startswith("https://generativelanguage.googleapis.com/v1beta/") and "clave" not in u and req.headers["X-goog-api-key"] == "clave-falsa"
        if u.endswith("/interactions"):
            self.pide.append(json.loads(req.data))
            f = self.falla.pop(0) if self.falla else None
            if isinstance(f, Exception):
                raise f
            if f:
                raise urllib.error.HTTPError(u, f, "x", {}, io.BytesIO(json.dumps({"error": {"message": "no"}}).encode()))
            return io.BytesIO(json.dumps({"status": "completed", "steps": [{"type": "model_output", "content": [{"type": "video", "uri": "https://generativelanguage.googleapis.com/v1beta/files/abc123"}]}]}).encode())
        if "/models?" in u:
            return io.BytesIO(json.dumps({"models": [{"name": "models/gemini-omni-2.0-flash"}]}).encode())
        return io.BytesIO(self.v if u.endswith("alt=media") else b'{"state": "ACTIVE"}')


@pytest.fixture
def gem(jv, flow, monkeypatch, tmp_path):                      # noqa: F811
    g = Google(tmp_path)
    monkeypatch.setitem(jv.cg145, "abre", g)
    monkeypatch.setitem(jv.cg145, "modelo", "")
    monkeypatch.setitem(jv.cg145, "aid", "")
    monkeypatch.setitem(jv.settings, "gemini_video_spent", {})
    monkeypatch.setitem(jv.settings, "gemini_video_cap", 5)
    monkeypatch.setitem(jv.settings, "gemini_api_key", "clave-falsa")
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    g.av = flow.av
    g.si = lambda ok=True: jv.resolve_approval(jv.cg145["aid"], ok)
    g.fin = lambda x: espera(lambda: any(x in a for a in g.av), 40)
    yield g
    if jv.cg145["aid"]:
        jv.resolve_approval(jv.cg145["aid"], False)
    jv.cg145.update(busy=False, stop=False)


def test_pregunta_genera_y_arma(jv, gem, ask):
    ask(PIDE)
    assert jv.cg145["aid"] and gem.pide == [] and "hasta 1,60 dólares" in jv._rec.said()              # 16 segundos: nada sale sin el «sí»
    gem.si()
    assert gem.fin("Lista la película"), gem.av
    a, b = gem.pide
    assert a["model"] == CG.MODELO and isinstance(a["input"], str) and "sin voz en off" in a["input"].lower() and a["response_format"]["duration"] == "10s"
    assert b["input"][1]["type"] == "image" and base64.b64decode(b["input"][1]["data"])[:2] == b"\xff\xd8"            # la segunda ve un cuadro de la primera
    assert jv.settings["gemini_video_spent"]["usd"] == pytest.approx(1.6) and sorted(os.listdir(os.path.join(jv.cine_last_project(), "clips"))) == ["escena 1.mp4", "escena 2.mp4"]


def test_no_y_tope(jv, gem, ask):
    ask(PIDE)
    gem.si(False)
    assert espera(lambda: "no se cobra" in jv._rec.said()) and gem.pide == []
    ask("pon el tope de video en 1 dólares")
    assert "tope" in ask("haz la película con Gemini")[1] and not jv.cg145["aid"] and gem.pide == []
    assert "hasta 0,56" in ask("haz la película con Gemini en 360p")[1]
    assert "0,00" in ask("¿cuánto llevo gastado en videos?")[1]


def test_no_cobra_dos_veces(jv, gem, ask):
    gem.falla = [TimeoutError("lento")]
    ask(PIDE)
    gem.si()
    assert gem.fin("se cortó la conexión") and len(gem.pide) == 1                                 # pudo haberse generado: ni se repite ni sigue
    assert jv.settings["gemini_video_spent"]["usd"] == pytest.approx(1.0)
    ask("sigue la película con Gemini")
    gem.si()
    assert gem.fin("Lista la película")


def test_sin_facturacion_y_modelo_retirado(jv, gem, ask):
    gem.falla = [429]
    ask(PIDE)
    gem.si()
    assert gem.fin("no tiene nivel gratis") and jv.settings["gemini_video_spent"] == {}
    gem.falla = [404, None, 400]                               # retiraron el modelo; y luego no quiere la imagen de referencia
    ask("haz la película con Gemini")
    gem.si()
    assert gem.fin("Lista la película") and [p["model"] for p in gem.pide[1:]] == [CG.MODELO] + ["gemini-omni-2.0-flash"] * 3 and isinstance(gem.pide[-1]["input"], str)


def test_repetir_una_y_clip_suelto(jv, gem, ask):
    ask("crea una película sobre el ciclo del agua")
    f = jv.cine_last_project()
    video(os.path.join(f, "clips", "escena 1.mov"), 1)
    video(os.path.join(f, "clips", "escena 2.mp4"), 1)
    ask("repite la escena 1 con Gemini")
    gem.si()
    assert gem.fin("Lista la escena. Gasto") and FL.hechas(f)[1].endswith("escena 1.mp4") and len(gem.pide) == 1 and not os.path.exists(os.path.join(f, "clips", "escena 1.mov"))
    assert gem.fin(".mp4")                                     # que no siga armando cuando empiece otra prueba
    ask("hazme un video de 8 segundos con Gemini de un colibrí en la selva")
    gem.si()
    assert gem.fin("Listo el video de «un colibrí en la selva»") and gem.pide[-1]["response_format"]["duration"] == "8s"
