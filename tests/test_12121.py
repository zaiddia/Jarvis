"""Pruebas de la 12.121: Qwen4 35B sin censura por Inferway (cuota gratis diaria), solo si se elige a mano."""
import re

import envios

M = "qwen/qwen4-35b-a3b-uncensored"


def test_peticion_y_lista(jv, monkeypatch):
    monkeypatch.setitem(jv.settings, "inferway_api_key", "inferway_live_x")
    cfg, sent = jv._ai_cfg({"ai_provider": "inferway"}), []

    def fake(url, headers, payload, optional=(), timeout=180, stream=False):
        sent.append((url, headers, payload, optional))
        return {"choices": [{"message": {"content": "Hola"}}]}
    monkeypatch.setattr(jv, "_post", fake)
    assert jv._cloud_chat(cfg, [{"role": "user", "content": "hola"}], max_tokens=200) == "Hola"
    url, headers, body, optional = sent[-1]
    assert url == "https://api.inferway.ai/v1/chat/completions" and headers["Authorization"] == "Bearer inferway_live_x"
    assert body["model"] == M and body["chat_template_kwargs"] == {"enable_thinking": False}
    assert "chat_template_kwargs" in [p for p, _ in optional]      # si no lo acepta, se quita solo
    monkeypatch.setattr(jv, "_http", lambda *a, **k: {"data": [{"id": "anthropic/claude-caro"}, {"id": M}]})
    assert jv.ai_list_models(cfg) == [M]
    assert jv.ENV_ALIASES["INFERWAY_API_KEY"] == "inferway_api_key" and "inferway_api_key" in jv.SECRET_FIELDS
    assert any(n == "Inferway" and re.search(rx, "api.inferway.ai") for rx, n in envios.SERVICES)


def test_nunca_entra_solo_y_por_voz(jv, monkeypatch):
    for k, v in {"inferway_api_key": "x", "infron_api_key": "y", "gemini_api_key": "z", "ai_provider": "gemini", "ai_backup_provider": "auto"}.items():
        monkeypatch.setitem(jv.settings, k, v)
    monkeypatch.setitem(jv.net, "offline", False)
    assert all(c["ai_provider"] != "inferway" for c in jv.c73_backups(jv._ai_cfg()) + jv.council_members())
    assert "inferway" not in jv.FREE_PROVIDERS and jv.PROVIDERS["inferway"]["manual"]
    picked = []
    monkeypatch.setattr(jv, "ai_pick", lambda i: (picked.append(i), {"msg": "ok"})[1])
    for frase in ("cambia a la ia sin censura", "cambia a la ia inferway", "cambia a la ia infron"):
        assert jv.ai_pick_voice(frase, frase)
    assert picked == ["nube:inferway", "nube:inferway", "nube:infron"]
