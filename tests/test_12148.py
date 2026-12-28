"""12.148: películas gratis: Agnes las hace sola; con Meta AI y Qwen Chat, Jarvis pasa las escenas y recoge los clips."""
import io
import json
import urllib.error

import pytest

import cinegemini as CG
import flowcine as FL
from test_12128 import espera
from test_12143 import video
from test_12144 import flow  # noqa: F401

AG = "https://apihub.agnes-ai.com"


@pytest.mark.parametrize("s,q", [("haz la película gratis", "hace"), ("haz la película con Agnes", "hace"), ("haz la película con Agnes AI en calidad alta", "hace"), ("haz la película con acnes", "hace"), ("repite la escena 2 con Agnes", "repite"), ("¿cuánto cuesta la película con Agnes?", "costo"),
                                 ("cancela la película con Agnes", "para"), ("hazme un video de 5 segundos con Agnes de un colibrí", "clip")])
def test_frases_agnes(s, q):
    o = CG.orden(s)
    assert (o["q"], o["ia"], o["cal"]) == (q, "agnes", "720p") and CG.costo(99, "720p", "agnes") == 0


@pytest.mark.parametrize("s,k,p", [("lleva la película a Meta AI", "lleva", "meta"), ("lleva la película a Vibes", "lleva", "meta"), ("sigue la película en Qwen", "lleva", "qwen"), ("haz la película con Qwen Chat", "lleva", "qwen"), ("lleva la película a kwen", "lleva", "qwen"),
                                   ("abre Meta AI", "abre", "meta"), ("abre Qwen", "abre", "qwen"), ("para Qwen", "para", "qwen"), ("lleva la película a Flow", "lleva", "flow"), ("repite la escena 3 en Meta AI", "repite", "meta")])
def test_frases_paginas(s, k, p):
    assert FL.orden(s)[0] == k and FL.sitio(s) == p and CG.orden(s) is None


def test_no_se_cruzan():
    assert CG.con_ia("crea una pelicula sobre el agua gratis") == ("crea una pelicula sobre el agua", "agnes", "720p") and CG.con_ia("crea una pelicula sobre el agua con gemini")[1] == "gemini"
    assert FL.con_sitio("crea una pelicula sobre el agua con meta ai") == ("crea una pelicula sobre el agua", "meta") and FL.con_sitio("crea una pelicula sobre la meta") == ("crea una pelicula sobre la meta", "")
    assert FL.orden("abre meta") is None and CG.orden("usa Agnes") is None and FL.orden("usa Qwen") is None
    assert CG.cuerpo_agnes("x", 2, True) == {"model": "agnes-video-2.5-flash", "prompt": "x", "mode": "text", "seconds": "4", "size": "720P", "aspect_ratio": "3:4"}


class Servidor:
    def __init__(self, tmp):
        self.v, self.pide, self.falla, self.url, self.mira = open(video(tmp / "a.mp4", 1), "rb").read(), [], [], "https://cdn.ejemplo-agnes.com/v.mp4", []

    def __call__(self, req, timeout=0):
        u, cl = req.full_url, req.headers.get("Authorization")
        if u == "https://cdn.ejemplo-agnes.com/v.mp4":
            assert cl is None
            return io.BytesIO(self.v)
        assert cl == "Bearer ag-falsa"
        if u == AG + "/v1/videos":
            self.pide.append(json.loads(req.data))
            f = self.falla.pop(0) if self.falla else None
            if isinstance(f, Exception):
                raise f
            if f:
                raise urllib.error.HTTPError(u, f[0], "x", {}, io.BytesIO(json.dumps({"error": {"message": f[1]}}).encode()))
            return io.BytesIO(b'{"id": "task_1", "video_id": "video_abc", "status": "queued"}')
        assert u == AG + "/agnesapi?video_id=video_abc&model_name=agnes-video-2.5-flash"
        return io.BytesIO(json.dumps(self.mira.pop(0) if self.mira else {"status": "completed", "url": self.url}).encode())


@pytest.fixture
def agnes(jv, flow, monkeypatch, tmp_path):                    # noqa: F811
    g = Servidor(tmp_path)
    for k, v in (("abre", g), ("aid", ""), ("pausa", .01), ("cola", .05), ("ia", "gemini"), ("stop", False)):
        monkeypatch.setitem(jv.cg145, k, v)
    monkeypatch.setitem(jv.settings, "gemini_video_spent", {})
    monkeypatch.setitem(jv.settings, "gemini_video_cap", 0)    # sin tope para gastar: Agnes igual sirve
    monkeypatch.setitem(jv.settings, "agnes_api_key", "ag-falsa")
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    g.av = flow.av
    g.si = lambda: jv.resolve_approval(jv.cg145["aid"], True)
    g.fin = lambda x: espera(lambda: any(x in a for a in g.av), 40)
    yield g
    if jv.cg145["aid"]:
        jv.resolve_approval(jv.cg145["aid"], False)
    jv.cg145.update(busy=False, stop=False)


def test_pelicula_gratis_con_cola_llena(jv, agnes, ask):
    agnes.falla, agnes.mira = [(503, "video_queue_full"), (429, "rate limit"), TimeoutError("x")], [{"status": "queued"}, {"status": "in_progress"}]
    ask("crea un cortometraje sobre el ciclo del agua para quinto gratis")
    assert agnes.pide == [] and "hoy es gratis" in jv._rec.said() and "0,40 dólares" in jv._rec.said() and "entrenar" in jv._rec.said()
    agnes.si()
    assert agnes.fin(".mp4"), agnes.av
    assert len(agnes.pide) == 5 and any("No te costó nada" in a for a in agnes.av) and jv.settings["gemini_video_spent"] == {}


def test_se_acabo_la_promocion_y_enlaces_raros(jv, agnes, ask):
    agnes.falla = [(402, "insufficient balance")]
    ask("hazme un video de 5 segundos con Agnes de un colibrí")
    agnes.si()
    assert agnes.fin("se acabó su promoción") and len(agnes.pide) == 1
    for u in ("http://cdn.ejemplo-agnes.com/v.mp4", "https://127.0.0.1/v.mp4", "https://192.168.1.1/x"):
        agnes.url = u
        agnes.av.clear()
        ask("hazme un video de 5 segundos con Agnes de un colibrí")
        agnes.si()
        assert agnes.fin("no devolvió un enlace")


def test_sin_nombres_y_sin_clave(jv, agnes, ask, monkeypatch):
    monkeypatch.setitem(jv.aula.data, "cursos", {"6A": ["Laura Gómez Ruiz"]})
    ask("hazme un video de 5 segundos con Agnes de Laura Gómez en el parque")
    agnes.si()
    assert agnes.fin("Listo el video") and "Gómez" not in agnes.pide[0]["prompt"] and "Estudiante 1" in agnes.pide[0]["prompt"]
    jv.settings["agnes_api_key"] = ""
    ask("crea una película sobre el ciclo del agua")
    assert "platform.agnes-ai.com" in ask("haz la película gratis")[1]


def test_agnes_nunca_de_respaldo(jv, monkeypatch):
    monkeypatch.setitem(jv.settings, "agnes_api_key", "ag-falsa")
    assert jv.PROVIDERS["agnes"]["manual"] and "agnes" not in jv.BACKUP_ORDER and "agnes" not in jv.BAT_ORDER and jv.MODEL_EXCLUDE.search("agnes-video-2.5-flash") and not jv.MODEL_EXCLUDE.search("agnes-3.0-flash")


def test_meta_y_qwen_como_flow(jv, flow, ask):                 # noqa: F811
    ask("crea un cortometraje sobre el ciclo del agua para quinto con Meta AI")
    assert flow.web == ["https://www.meta.ai/"] and "pégala en Meta AI" in flow.av[-1] and "toca Animar" in flow.av[-1] and "Película en Meta AI" in jv.jobs_list()[0]["t"]
    video(flow.bajo / "a.mp4", 1)
    assert espera(lambda: "Llegó la escena 1" in flow.av[-1], 15)
    ask("para Meta AI")
    assert not jv.fl144["on"]
    r = ask("sigue la película en Qwen")[1]
    assert flow.web[-1] == "https://chat.qwen.ai/" and "Copié la escena 2" in r and "40 créditos" in r
    ask("para Qwen")
    ask("lleva la película a Flow")
    assert flow.web[-1].startswith("https://flow.google.com")
