"""Pruebas de la 12.125: el HUD dice qué IA respondió de verdad, y «explícame con imágenes» abre el artículo exacto."""
import json
import time

import pytest

import explica as EX


@pytest.mark.parametrize("m,b", [("gemini-3.5-flash-lite", "Gemini 3.5 Flash Lite"), ("qwen/qwen4-35b-a3b-uncensored", "Qwen4 35B Uncensored"), ("claude-haiku-5-5", "Claude Haiku 5.5"),
                                 ("gpt-5.4-mini-2026-03-01", "GPT 5.4 Mini"), ("llama3.2:latest", "Llama3.2"), ("deepseek-flash", "DeepSeek Flash"), ("", "")])
def test_nombre_legible(jv, m, b):
    assert jv.modelo_bonito(m) == b


@pytest.fixture
def ia(jv, monkeypatch):
    for k, v in (("ai_provider", "gemini"), ("gemini_api_key", "x"), ("gemini_model", "gemini-3.5-flash-lite"), ("groq_api_key", "y")):
        monkeypatch.setitem(jv.settings, k, v)
    monkeypatch.setitem(jv.state, "ai", "ok")
    monkeypatch.setitem(jv.net, "offline", False)
    monkeypatch.setitem(jv.live, "active", False)
    out = []
    monkeypatch.setattr(jv.socketio, "emit", lambda n, d=None, **k: out.append(d) if n == "ai_now" else None)
    antes = dict(jv.ia125)
    jv.ia125.update(t=0.0, modelo="", para=None)
    jv._last["ai_now"] = None
    yield out
    jv.ia125.update(antes)


def _groq(jv):
    return dict(jv._ai_cfg({"ai_provider": "groq"}), model="moonshotai/kimi-k3.1-pro")


def test_muestra_la_elegida_y_la_que_respondio(jv, ia, monkeypatch):
    a = jv.ai_now()
    assert (a["bonito"], a["motivo"]) == ("Gemini 3.5 Flash Lite", "")
    monkeypatch.setattr(jv, "openai_chat", lambda *k, **kw: "hola")
    assert jv._cloud_chat(_groq(jv), [{"role": "user", "content": "hola"}]) == "hola"
    a = ia[-1]                                          # llegó al HUD al momento
    assert a["bonito"] == "Kimi K3.1 Pro" and a["proveedor"] == "Groq" and "Gemini" in a["elegida"] and a["motivo"]
    monkeypatch.setattr(jv, "gemini_stream", lambda *k: iter(["hola"]))
    assert "".join(jv._cloud_stream(jv._ai_cfg(), [])) == "hola"
    assert ia[-1]["bonito"] == "Gemini 3.5 Flash Lite" and not ia[-1]["motivo"]


def test_si_cambias_de_ia_ya_no_muestra_la_de_antes(jv, ia, monkeypatch):
    jv.ia125_note(_groq(jv))
    assert jv.ai_now()["motivo"]
    monkeypatch.setitem(jv.settings, "gemini_model", "gemini-helium")
    assert jv.ai_now()["bonito"] == "Gemini Helium" and not jv.ai_now()["motivo"]
    jv.ia125_note(_groq(jv))
    jv.ia125["t"] = time.time() - 700
    assert jv.ai_now()["bonito"] == "Gemini Helium"


def test_una_falla_o_una_prueba_no_cuentan(jv, ia, monkeypatch):
    def boom(*a, **k):
        raise jv.AIError("saturado", kind="server")
    monkeypatch.setattr(jv, "openai_chat", boom)
    with pytest.raises(jv.AIError):
        jv._cloud_chat(_groq(jv), [])
    assert not jv.ai_now()["motivo"]
    monkeypatch.setattr(jv, "ai_list_models", lambda c: ["m1"])
    monkeypatch.setattr(jv, "openai_chat", lambda *a, **k: "listo")
    assert jv.ai_test({"ai_provider": "groq"})["test_ok"] and not jv.ai_now()["motivo"]
    jv.ia125_note(_groq(jv))
    assert jv.ai_now()["motivo"]


def test_voz_en_vivo(jv, ia, ask, monkeypatch):
    monkeypatch.setitem(jv.live, "active", True)
    monkeypatch.setitem(jv.live, "model", "gemini-4-live")
    monkeypatch.setitem(jv.live, "provider", "gemini")
    a = jv.ai_now()
    assert a["bonito"] == "Gemini 4 Live" and a["motivo"] == "voz en vivo"
    assert "Gemini 4 Live" in ask("¿qué modelo estás usando?")[1]
    monkeypatch.setitem(jv.live, "active", False)
    jv.ia125_note(_groq(jv))
    said = ask("¿qué IA estás usando?")[1]
    assert "Kimi K3.1 Pro" in said and "Gemini 3.5 Flash Lite" in said


def test_articulo_exacto_antes_que_la_busqueda(jv, monkeypatch):
    assert "titles=Segunda%20Guerra%20Mundial&" in EX.url_titulo("la Segunda Guerra Mundial")
    texto = "La fotosíntesis es un proceso químico que ocurre en las plantas, las algas y algunas bacterias."
    pedidos = []

    def get(u, timeout=12):
        pedidos.append(u)
        if "generator=images" in u:
            return json.dumps({})
        if "generator=search" in u:
            return json.dumps({"query": {"pages": [{"title": "Otro parecido", "extract": texto}]}})
        return json.dumps({"query": {"pages": [exacta]}})
    monkeypatch.setattr(jv, "_get_text", get)
    exacta = {"title": "Fotosíntesis", "extract": texto}
    assert jv.ex124_load("la fotosíntesis")["titulo"] == "Fotosíntesis" and not any("generator=search" in u for u in pedidos)
    for exacta in ({"title": "Zzz", "missing": True}, {"title": "Mercurio", "extract": texto, "pageprops": {"disambiguation": ""}}):
        assert jv.ex124_load("x")["titulo"] == "Otro parecido"
