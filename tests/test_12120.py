"""Pruebas de la 12.120: Qwen4 35B sin censura por Infron, solo si se elige a mano."""
import agentico as AG
import enrutador as EN
import envios

M = "qwen/qwen4-35b-a3b-uncensored"


def _cfg(jv, monkeypatch):
    monkeypatch.setitem(jv.settings, "infron_api_key", "k-inf")
    return jv._ai_cfg({"ai_provider": "infron"})


def test_peticion(jv, monkeypatch):
    cfg, sent = _cfg(jv, monkeypatch), []

    def fake(url, headers, payload, optional=(), timeout=180, stream=False):
        sent.append((url, headers, payload, optional))
        return {"choices": [{"message": {"content": "<think>mmm</think>Hola"}}]}
    monkeypatch.setattr(jv, "_post", fake)
    assert jv._cloud_chat(cfg, [{"role": "user", "content": "hola"}], max_tokens=200) == "Hola"
    url, headers, body, optional = sent[-1]
    assert url == "https://llm.onerouter.pro/v1/chat/completions" and headers["Authorization"] == "Bearer k-inf"
    assert body["model"] == M and body["reasoning"] == {"effort": "none"} and "reasoning" in [p for p, _ in optional]
    jv._cloud_chat(cfg, [{"role": "user", "content": "un informe"}], max_tokens=5000)
    assert sent[-1][2]["reasoning"] == {"effort": "low"}
    assert jv.ENV_ALIASES["INFRON_API_KEY"] == "infron_api_key" and "infron_api_key" in jv.SECRET_FIELDS
    assert any(name == "Infron" and __import__("re").search(rx, "llm.onerouter.pro") for rx, name in envios.SERVICES)


def test_no_sale_de_ese_modelo(jv, monkeypatch):
    cfg = _cfg(jv, monkeypatch)
    monkeypatch.setattr(jv, "_http", lambda *a, **k: {"data": [{"id": "claude-caro"}, {"id": M}, {"id": M + ":free"}]})
    assert jv.ai_list_models(cfg) == [M, M + ":free"]
    monkeypatch.setattr(jv, "_http", lambda *a, **k: {"data": [{"id": "claude-caro"}]})
    assert "claude-caro" not in jv.ai_list_models(cfg)


def test_nunca_entra_solo(jv, monkeypatch):
    _cfg(jv, monkeypatch)
    monkeypatch.setitem(jv.settings, "gemini_api_key", "AIza-x")
    monkeypatch.setitem(jv.settings, "ai_provider", "gemini")
    monkeypatch.setitem(jv.settings, "ai_backup_provider", "auto")
    monkeypatch.setitem(jv.net, "offline", False)
    assert "infron" in jv.c73_keys()
    assert all(c["ai_provider"] != "infron" for c in jv.c73_backups(jv._ai_cfg()))
    assert EN.code_choice("gemini", {"gemini", "infron"}) is None and "infron" not in jv.FREE_PROVIDERS
    assert all(c["ai_provider"] != "infron" for c in jv.council_members())
    seen = []
    monkeypatch.setattr(AG, "pick_council", lambda main, keyed, *a: (seen.append(set(keyed)), ([], "misma"))[1])
    monkeypatch.setattr(jv, "privacy_names_in", lambda q: [])
    jv.cj104_answer("¿Qué es una fracción equivalente?")
    assert seen and "infron" not in seen[0]


def test_por_voz(jv, monkeypatch):
    _cfg(jv, monkeypatch)
    picked = []
    monkeypatch.setattr(jv, "ai_pick", lambda i: (picked.append(i), {"msg": "ok"})[1])
    for frase in ("cambia a la ia sin censura", "usa la ia infron"):
        assert jv.ai_pick_voice(frase, frase)
    assert picked == ["nube:infron"] * 2
    jv.ai_pick_voice("cambia a la ia qwen", "cambia a la ia qwen")
    assert picked == ["nube:infron"] * 2                           # «qwen» a secas no lo activa
