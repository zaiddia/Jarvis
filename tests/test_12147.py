"""12.147: videos y películas con Grok Imagine Video 1.5: mismo permiso y tope que Gemini, y la clave no sale de xAI."""
import base64
import io
import json
import urllib.error

import pytest

import cinegemini as CG
from test_12128 import espera
from test_12143 import video
from test_12144 import flow  # noqa: F401

PIDE = "crea un cortometraje sobre el ciclo del agua para quinto con Grok"
BASE = "https://api.grok.com/v1"


@pytest.mark.parametrize("s,q,ia,c", [("haz la película con Grok", "hace", "grok", "720p"), ("haz la película con Grok en calidad alta", "hace", "grok", "alta"), ("haz la película con Grok 1.5 en calidad baja", "hace", "grok", "480p"), ("haz la película con Gemini en calidad alta", "hace", "gemini", "720p"),
                                      ("repite la escena 2 con Grok", "repite", "grok", "720p"), ("¿cuánto cuesta la película con Grok?", "costo", "grok", "720p"), ("cancela el video con Grok", "para", "grok", "720p"), ("cancela la película con Gemini", "para", "gemini", "720p"),
                                      ("hazme un video de 6 segundos con Grok de un colibrí", "clip", "grok", "720p"), ("usa Grok", "", "", "")])
def test_frases(s, q, ia, c):
    o = CG.orden(s)
    assert (o and (o["q"], o["ia"], o["cal"])) == ((q, ia, c) if q else None)


def test_peticion_precio_y_respuesta():
    b = CG.cuerpo_grok("hola", 6, True, "720p", b"x")
    assert b == {"model": "grok-imagine-video-1.5-lite", "prompt": "hola", "duration": 6, "aspect_ratio": "9:16", "resolution": "720p"}          # el Lite no recibe referencias
    a = CG.cuerpo_grok("hola", 6, False, "alta", b"x")
    assert a["model"] == "grok-imagine-video-1.5" and "<IMAGE_0>" in a["prompt"] and a["reference_images"][0]["url"].startswith("data:image/jpeg;base64,")
    assert (CG.costo(48, "720p", "grok"), CG.costo(48, "480p", "grok"), CG.costo(48, "alta", "grok", 8), CG.costo(48, "720p")) == (1.44, .96, 6.8, 4.8)
    assert CG.costo_real({"usage": {"cost_in_usd_ticks": 500000000}}) == .05 and CG.costo_real({}) is None and CG.costo_real({"usage": {"cost_in_usd_ticks": "9"}}) is None
    assert CG.saca_grok({"video": {"url": "https://vidgen.x.ai/a.mp4"}}).endswith("a.mp4")
    for malo in ({"video": {"url": "https://vidgen.x.ai.malo.co/a.mp4"}}, {"video": {"url": "http://vidgen.x.ai/a.mp4"}}, {"video": {"url": "https://malox.ai/a.mp4"}}, {"video": {"url": "https://vidgen.x.ai/a", "respect_moderation": False}}, {}):
        with pytest.raises(ValueError):
            CG.saca_grok(malo)


class Xai:
    """Los servidores de xAI, de mentira: aceptan, tardan y entregan."""

    def __init__(self, tmp):
        self.v, self.pide, self.falla, self.mira, self.ticks = open(video(tmp / "x.mp4", 1), "rb").read(), [], [], [], None

    def __call__(self, req, timeout=0):
        u, cl = req.full_url, req.headers.get("Authorization")
        if u == "https://vidgen.x.ai/v.mp4":
            assert cl is None                                 # la clave no viaja con la descarga
            return io.BytesIO(self.v)
        assert u.startswith(BASE + "/videos/") and cl == "Bearer xai-falsa"
        if u.endswith("/generations"):
            self.pide.append(json.loads(req.data))
            f = self.falla.pop(0) if self.falla else None
            if isinstance(f, Exception):
                raise f
            if f:
                raise urllib.error.HTTPError(u, f[0], "x", {}, io.BytesIO(json.dumps({"error": f[1]}).encode()))
            return io.BytesIO(b'{"request_id": "pedido-123"}')
        d = self.mira.pop(0) if self.mira else {"status": "done", "video": {"url": "https://vidgen.x.ai/v.mp4", "respect_moderation": True}}
        if isinstance(d, Exception):
            raise d
        if self.ticks is not None and d["status"] == "done":
            d["usage"] = {"cost_in_usd_ticks": self.ticks}
        return io.BytesIO(json.dumps(d).encode())


@pytest.fixture
def grok(jv, flow, monkeypatch, tmp_path):                     # noqa: F811
    g = Xai(tmp_path)
    for k, v in (("abre", g), ("aid", ""), ("pausa", .01), ("ia", "gemini")):
        monkeypatch.setitem(jv.cg145, k, v)
    monkeypatch.setitem(jv.settings, "gemini_video_spent", {})
    monkeypatch.setitem(jv.settings, "gemini_video_cap", 5)
    monkeypatch.setitem(jv.settings, "xai_api_key", "xai-falsa")
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    g.av = flow.av
    g.si = lambda: jv.resolve_approval(jv.cg145["aid"], True)
    g.fin = lambda x: espera(lambda: any(x in a for a in g.av), 40)
    g.usd = lambda: jv.settings["gemini_video_spent"].get("usd", 0)
    yield g
    if jv.cg145["aid"]:
        jv.resolve_approval(jv.cg145["aid"], False)
    jv.cg145.update(busy=False, stop=False)


def test_pregunta_genera_y_arma(jv, grok, ask):
    grok.mira, grok.ticks = [{"status": "pending"}, TimeoutError("lento"), {"status": "pending"}], 1500000000
    ask(PIDE)
    assert jv.cg145["aid"] and grok.pide == [] and "clave de Grok, en 720p, cuesta hasta 0,48 dólares de tu cuenta de xAI" in jv._rec.said()
    grok.si()
    assert grok.fin("Lista la película"), grok.av
    assert len(grok.pide) == 2 and all("reference_images" not in p for p in grok.pide) and grok.usd() == pytest.approx(.3)        # lo que Grok dijo que cobró


def test_calidad_alta_con_referencia(jv, grok, ask):
    ask(PIDE + " en calidad alta")
    grok.si()
    assert grok.fin("Lista la película"), grok.av
    a, b = grok.pide
    assert a["model"] == b["model"] == "grok-imagine-video-1.5" and "reference_images" not in a and base64.b64decode(b["reference_images"][0]["url"].split(",")[1])[:2] == b"\xff\xd8"


def test_fallas_sin_cobro_doble(jv, grok, ask):
    grok.falla = [TimeoutError("x")]
    ask(PIDE)
    grok.si()
    assert grok.fin("se cortó la conexión con xAI") and len(grok.pide) == 1 and grok.usd() == pytest.approx(.3)
    grok.falla = [(403, "Your team has used all available credits")]
    ask("sigue la película con Grok")
    grok.si()
    assert grok.fin("no tiene saldo") and grok.usd() == pytest.approx(.3)
    grok.mira = [{"status": "failed", "error": {"code": "internal_error", "message": "roto"}}]
    ask("hazme un video de 5 segundos con Grok de un colibrí")
    grok.si()
    assert grok.fin("Grok no pudo hacerla (roto)")


def test_sin_clave_y_tope_compartido(jv, grok, ask):
    ask("crea una película sobre el ciclo del agua")
    jv.settings["gemini_video_spent"] = {"mes": __import__("time").strftime("%Y-%m"), "usd": 4.9}
    assert "tope" in ask("haz la película con Grok")[1] and "0,32 dólares en 480p" in ask("¿cuánto cuesta la película con Grok?")[1]
    jv.settings["xai_api_key"] = ""
    assert "console.x.ai" in ask("haz la película con Grok")[1] and grok.pide == []


def test_grok_para_conversar(jv):
    ids = ["grok-4.5", "grok-4.7", "grok-imagine-video-1.5", "grok-imagine-image-2.0"]
    ok = [i for i in ids if not jv.MODEL_EXCLUDE.search(i)]
    assert ok == ids[:2] and jv._recommend_model("xai", ok) == "grok-4.7" and jv.PROVIDERS["xai"]["base"] == BASE
