"""Pruebas de la 12.119: encontrar los motores de IA local ya abiertos (idea de Locally Uncensored, sin copiar su
código) y conectarse con uno; fotos HEIC del iPhone en el chat."""
import io
import json
import os

import pytest

import motores as MO


def test_frases():
    assert MO.parse("que motores de ia tengo") == ("buscar",)
    assert MO.parse("busca motores de ia en mi equipo") == ("buscar",)
    assert MO.parse("usa lm studio") == ("usar", "lmstudio") and MO.parse("conectate con jan") == ("usar", "jan")
    assert MO.parse("usa ollama") == ("usar", "ollama") and MO.parse("usa koboldcpp") == ("usar", "koboldcpp")
    assert MO.parse("usa chrome") is None and MO.parse("que hora es") is None


def test_lectura_de_respuestas():
    oll = MO.found("ollama", 200, json.dumps({"models": [{"name": "qwen3.5:4b"}, {"name": "nomic-embed-text"}]}))
    assert oll["modelos"] == ["qwen3.5:4b"] and oll["tipo"] == "ollama"                 # sin el de vectores
    lm = MO.found("lmstudio", 200, json.dumps({"data": [{"id": "gemma-4-e2b"}]}))
    assert lm["modelos"] == ["gemma-4-e2b"] and MO.settings_for(lm) == {
        "ai_provider": "openai", "openai_base_url": "http://127.0.0.1:1234/v1", "openai_model": "gemma-4-e2b"}
    assert MO.settings_for(oll) == {"ai_provider": "ollama", "ollama_host": "http://127.0.0.1:11434", "ollama_model": "qwen3.5:4b"}
    assert MO.found("lu", 401, "")["clave"] is True
    assert MO.found("vllm", 200, "<html>otra cosa</html>") is None and MO.found("jan", 500, "") is None
    assert 5000 in MO.SKIP_PORTS and 8091 in MO.SKIP_PORTS                               # ni el HUD ni el motor propio
    txt = MO.spoken([oll, lm])
    assert "2 motores" in txt and "qwen3.5:4b" in txt and "usa Ollama" in txt
    assert "No encontré" in MO.spoken([])


def test_en_jarvis(jv, ask, monkeypatch):
    import nucleo.motores119 as N
    resp = {11434: json.dumps({"models": [{"name": "llama3.2:3b"}]}), 1234: json.dumps({"data": [{"id": "qwen3.5-4b"}]})}

    def probe(spec):
        eid, _n, port, _p, _k = spec
        return MO.found(eid, 200, resp[port]) if port in resp else None
    monkeypatch.setattr(N, "_probe", probe)
    saved = []
    monkeypatch.setattr(jv, "apply_settings", lambda d: saved.append(d) or [])
    who, msg = ask("¿Qué motores de IA tengo?")
    assert "Ollama con llama3.2:3b" in msg and "LM Studio con qwen3.5-4b" in msg
    who, msg = ask("usa LM Studio")
    assert saved == [{"ai_provider": "openai", "openai_base_url": "http://127.0.0.1:1234/v1", "openai_model": "qwen3.5-4b"}]
    assert "LM Studio" in msg and "qwen3.5-4b" in msg
    who, msg = ask("usa Jan")
    assert "No veo Jan abierto" in msg and len(saved) == 1
    r = N.handle_motores({"action": "buscar"})
    assert r["ok"] and len(r["motores"]) == 2


def test_heic_a_jpg(jv, tmp_path, monkeypatch):
    pillow_heif = pytest.importorskip("pillow_heif")
    from PIL import Image
    import adjuntos
    pillow_heif.register_heif_opener()
    buf = io.BytesIO()
    try:
        Image.new("RGB", (40, 30), (200, 30, 30)).save(buf, "HEIF")
    except Exception:                                                                   # sin codificador HEIF en este equipo
        pytest.skip("este pillow-heif no escribe HEIF")
    monkeypatch.setattr(adjuntos, "_dir", str(tmp_path))
    it = adjuntos.add("IMG_0001.HEIC", buf.getvalue())
    assert it["nombre"] == "IMG_0001.jpg" and it["tipo"] == "imagen" and it["ruta"].endswith(".jpg")
    with Image.open(it["ruta"]) as im:
        assert im.format == "JPEG" and im.size == (40, 30)
    os.remove(it["ruta"])
    with pytest.raises(ValueError):
        adjuntos.add("roto.heic", b"no es una foto")
