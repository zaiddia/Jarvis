"""Pruebas de la 12.122: en la práctica de estudiantes nunca responde una IA sin censura."""
import pytest

M = "qwen/qwen4-35b-a3b-uncensored"


@pytest.fixture
def sin(jv, monkeypatch):
    import nucleo.ia
    monkeypatch.setattr(jv, "ai_chat", nucleo.ia.ai_chat)         # la de verdad (el arnés la cambia por una de mentira)
    for k in list(jv.settings):
        if k.endswith("_api_key"):
            monkeypatch.setitem(jv.settings, k, "")
    monkeypatch.setitem(jv.settings, "inferway_api_key", "k")
    monkeypatch.setitem(jv.settings, "inferway_model", M)
    monkeypatch.setitem(jv.settings, "ai_provider", "inferway")
    monkeypatch.setitem(jv.settings, "motor_model", "")
    monkeypatch.setitem(jv.net, "offline", False)
    monkeypatch.setitem(jv.c73, "down", {})
    monkeypatch.setattr(jv, "net_preflight", lambda: False)
    monkeypatch.setattr(jv, "motor_ready", lambda: False)
    monkeypatch.setattr(jv, "bat_cloud", lambda c: None)
    usados = []

    def post(url, headers, payload, optional=(), timeout=180, stream=False):
        usados.append(payload.get("model"))
        return {"choices": [{"message": {"content": "Piensa en el denominador."}}]}
    monkeypatch.setattr(jv, "_post", post)
    monkeypatch.setattr(jv, "gemini_chat", lambda cfg, *a, **k: (usados.append(cfg["model"]), "Piensa en el denominador.")[1])
    return usados


MSG = [{"role": "user", "content": "¿Cómo sumo un medio y un tercio?"}]


def test_solo_la_practica_cambia_de_ia(jv, monkeypatch, sin):
    monkeypatch.setitem(jv.settings, "gemini_api_key", "AIza")
    jv.practice_chat(MSG, max_tokens=200)
    assert sin and all("gemini" in m for m in sin)
    sin.clear()
    jv.ai_chat(MSG, max_tokens=200)
    assert sin == [M] and not jv.pr122_on()                       # para ti sigue la que elegiste
    assert jv.settings["ai_provider"] == "inferway"


def test_sin_otra_ia_no_responde(jv, sin):
    with pytest.raises(jv.AIError, match="sin censura"):
        jv.practice_chat(MSG)
    assert not sin and not jv.pr122_on()


@pytest.mark.parametrize("pid,modelo", [("openrouter", "x/modelo-abliterated"), ("infron", M + ":free"), ("ollama", "huihui/qwen-uncensored:35b")])
def test_venga_de_donde_venga(jv, monkeypatch, sin, pid, modelo):
    monkeypatch.setitem(jv.settings, "ai_provider", pid)
    monkeypatch.setitem(jv.settings, f"{pid}_model", modelo)
    monkeypatch.setitem(jv.settings, f"{pid}_api_key", "k")
    monkeypatch.setattr(jv, "_ollama_chat", lambda *a, **k: pytest.fail("sin censura"))
    with pytest.raises(jv.AIError, match="sin censura"):
        jv.practice_chat(MSG)
    assert not sin
    monkeypatch.setitem(jv.settings, "gemini_api_key", "AIza")
    jv.practice_chat(MSG)
    assert sin and not any(jv.pr122_uncensored({"model": m}) for m in sin)


def test_el_respaldo_tampoco(jv, monkeypatch, sin):
    """Tu IA normal se llena y el respaldo tiene un modelo sin censura: se lo salta."""
    monkeypatch.setitem(jv.settings, "ai_provider", "gemini")
    monkeypatch.setitem(jv.settings, "gemini_api_key", "AIza")
    monkeypatch.setitem(jv.settings, "openrouter_api_key", "k")
    monkeypatch.setitem(jv.settings, "openrouter_model", "x/uncensored")
    monkeypatch.setitem(jv.settings, "ai_backup_provider", "auto")

    def lleno(*a, **k):
        raise jv.AIError("cuota", kind="quota", why="sin cuota")
    monkeypatch.setattr(jv, "gemini_chat", lleno)
    monkeypatch.setattr(jv, "ai_list_models", lambda c: [])
    with pytest.raises(jv.AIError):
        jv.practice_chat(MSG)
    assert not sin


def test_sin_internet_tampoco(jv, monkeypatch, sin):
    monkeypatch.setitem(jv.net, "offline", True)
    monkeypatch.setitem(jv.net, "local_model", "qwen-uncensored:35b")
    monkeypatch.setattr(jv, "is_offline", lambda: True)
    monkeypatch.setattr(jv, "ollama", object())
    monkeypatch.setattr(jv, "_ollama_chat", lambda *a, **k: pytest.fail("sin censura"))
    with pytest.raises(jv.AIError, match="sin censura"):
        jv.practice_chat(MSG)


def test_las_paginas_del_estudiante_usan_el_bloqueo():
    import inspect
    import nucleo.tutoria as T
    src = inspect.getsource(T)
    assert "J.ai_chat(" not in src and src.count("J.practice_chat(") == 2
