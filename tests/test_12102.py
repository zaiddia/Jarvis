"""Pruebas de la 12.102: Qwen Image, el generador de imágenes bueno (en el PC o por OpenRouter)."""
import base64
import importlib
import os

import pytest

import imagenlocal as IL
import qwenimg as QI

PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 100


# ─────────────────────────────────────────────── lógica pura
def test_tarjeta_y_plan():
    assert QI.parse_nvidia_smi("NVIDIA GeForce RTX 3060, 12288\n") == ("NVIDIA GeForce RTX 3060", 12.0)
    assert QI.parse_nvidia_smi("RTX 3050, 6144\nRTX 4090, 24564") == ("RTX 4090", 24.0)
    assert QI.parse_nvidia_smi("") == ("", 0.0)
    assert QI.plan(12, 16, 100) == {"ok": True, "offload": False, "msg": QI.plan(12, 16, 100)["msg"]}
    p = QI.plan(6, 32, 100)
    assert p["ok"] and p["offload"] and "minutos" in p["msg"]
    assert not QI.plan(6, 8, 100)["ok"]
    assert not QI.plan(0, 64, 100)["ok"] and "OpenRouter" in QI.plan(0, 64, 100)["msg"]
    assert not QI.plan(24, 64, 5)["ok"] and "disco" in QI.plan(24, 64, 5)["msg"]


def test_escoge_archivo_del_modelo():
    sib = [{"rfilename": n} for n in ("README.md", "qwen-image-2.1-turbo-Q8_0.gguf", "qwen-image-2.1-turbo-Q4_K_M.gguf",
                                     "qwen-image-2.1-turbo-Q3_K_M.gguf", "BF16/qwen-image-2.1-turbo-BF16-00001-of-00002.gguf")]
    assert QI.pick_diffusion(sib, 12) == "qwen-image-2.1-turbo-Q4_K_M.gguf"
    assert QI.pick_diffusion(sib, 6) == "qwen-image-2.1-turbo-Q3_K_M.gguf"
    assert QI.pick_diffusion([{"rfilename": "x.safetensors"}]) == ""


def test_orden_del_motor():
    f = {"diff": "d.gguf", "llm": "l.gguf", "vae": "v.st", "mmproj": "m.gguf"}
    a = QI.cli_args("sd-cli", f, "un gato", "o.png", "16:9", seed=7)
    s = " ".join(a)
    assert "--diffusion-model d.gguf" in s and "--llm l.gguf" in s and "--vae v.st" in s
    assert a[a.index("--steps") + 1] == "8" and a[a.index("--cfg-scale") + 1] == "1.0"
    assert a[a.index("-W") + 1] == "1344" and a[a.index("-H") + 1] == "768"
    assert "--offload-to-cpu" not in a and "-r" not in a
    b = QI.cli_args("sd-cli", f, "x", "o.png", src="in.png", offload=True)
    assert b[b.index("-r") + 1] == "in.png" and "--llm_vision" in b and "--offload-to-cpu" in b


def test_openrouter():
    p = QI.or_payload("un cartel", "3:4", b"abc")
    assert p["model"] == "qwen/qwen-image-2.1-turbo" and p["aspect_ratio"] == "3:4"
    assert p["input_references"][0]["image_url"]["url"].startswith("data:image/png;base64,")
    assert "aspect_ratio" not in QI.or_payload("x")
    raw, ext = QI.or_extract({"data": [{"b64_json": base64.b64encode(PNG).decode()}]})
    assert raw == PNG and ext == ".png"
    raw, ext = QI.or_extract({"data": [{"url": "data:image/png;base64," + base64.b64encode(PNG).decode()}]})
    assert ext == ".png"
    with pytest.raises(ValueError):
        QI.or_extract({"data": []})


def test_orden_de_los_generadores():
    av = ["gemini", "nvidia", "local", "qwen", "qwenor"]
    assert IL.order(av)[:2] == ["qwen", "gemini"]                                   # en el PC y rápido: primero
    assert IL.order(av, qwen_fast=False)[:3] == ["gemini", "qwenor", "qwen"]       # lento: después de Gemini
    assert IL.order(["nvidia", "sensenova", "qwenor"]) == ["qwenor", "nvidia", "sensenova"]
    assert IL.order(av, offline=True) == ["qwen", "local"]
    assert IL.order(av, own_photo=True, private=True, qwen_edits=False) == ["local"]
    assert "nvidia" not in IL.order(av, own_photo=True)
    assert IL.order(av, chosen="local")[0] == "local"


@pytest.mark.parametrize("frase", ["instala el generador bueno", "Jarvis, instala Qwen", "descarga qwen image",
                                   "instala el generador de imágenes bueno"])
def test_frases_instalar(jv, frase):
    assert QI.INSTALL_RX.search(jv.normalize(frase))


@pytest.mark.parametrize("frase", ["instala el generador de imágenes", "instala el mejor juego", "dibuja un gato bueno"])
def test_frases_no_instalar(jv, frase):
    assert not QI.INSTALL_RX.search(jv.normalize(frase))


# ─────────────────────────────────────────────── en Jarvis
@pytest.fixture()
def M(jv, monkeypatch, tmp_path):
    m = importlib.import_module("nucleo.qwenimg102")
    monkeypatch.setattr(jv, "CONFIG_DIR", str(tmp_path))
    monkeypatch.setitem(jv.settings, "qwen_img_file", "")
    monkeypatch.setitem(jv.settings, "qwen_img_secs", 0)
    monkeypatch.setitem(jv.settings, "image_provider", "auto")
    return m


def test_no_instala_si_no_alcanza(jv, ask, M, monkeypatch):
    monkeypatch.setattr(jv, "qi102_hw", lambda: ("Intel UHD", 1.0, 8.0, 200.0))
    started = []
    monkeypatch.setattr(jv, "qi102_install_job", lambda v: started.append(v))
    who, msg = ask("Jarvis, instala el generador bueno")
    assert "No lo instalo" in msg and "OpenRouter" in msg and not started


def test_instala_si_alcanza(jv, ask, M, monkeypatch):
    monkeypatch.setattr(jv, "qi102_hw", lambda: ("NVIDIA GeForce RTX 3060", 12.0, 32.0, 200.0))
    started = []
    monkeypatch.setattr(jv, "qi102_install_job", lambda v: started.append(v) or True)
    who, msg = ask("instala qwen image")
    assert "RTX 3060" in msg and "16 GB" in msg and started == [12.0] and jv.settings["qwen_img_offload"] is False


def test_listo_y_genera_en_el_pc(jv, M, monkeypatch, tmp_path):
    for sub in ("bin", "modelo"):
        os.makedirs(M._qi_dir(sub), exist_ok=True)
    exe = M._qi_dir("bin", "sd-cli.exe" if jv.IS_WIN else "sd-cli")
    for p in (exe, M._qi_dir("modelo", "q.gguf"), M._qi_dir("modelo", QI.LLM_FILE),
              M._qi_dir("modelo", os.path.basename(QI.VAE_FILE))):
        open(p, "wb").close()
    monkeypatch.setitem(jv.settings, "qwen_img_file", "q.gguf")
    assert jv.qi102_ready() and not jv.qi102_can_edit()
    assert "qwen" in jv.im73_cfgs()
    seen = {}

    def fake_run(args, cwd=None, **k):
        seen["args"] = args
        open(args[args.index("-o") + 1], "wb").write(PNG)
        return type("R", (), {"returncode": 0, "stdout": b"", "stderr": b""})()
    monkeypatch.setattr(M.subprocess, "run", fake_run)
    raw, ext = jv.qi102_local("a cat", "1:1")
    assert raw == PNG and ext == ".png" and seen["args"][0] == exe
    with pytest.raises(jv.AIError):
        jv.qi102_local("a cat", "", src=str(tmp_path / "foto.png"))                # sin la parte de editar fotos
    monkeypatch.setattr(jv, "im73_english", lambda p: p)
    assert jv._one_image("qwen", {}, "un gato", "1:1") == (PNG, ".png")


def test_openrouter_en_jarvis(jv, M, monkeypatch):
    calls = []
    monkeypatch.setattr(jv, "_http", lambda m, url, h, body, timeout=0: calls.append((url, h, body)) or
                        {"data": [{"b64_json": base64.b64encode(PNG).decode()}]})
    monkeypatch.setattr(jv, "im73_english", lambda p: p)
    out = jv._one_image("qwenor", {"key": "sk-or-x"}, "un afiche", "16:9")
    assert out == (PNG, ".png")
    url, h, body = calls[0]
    assert url == QI.OR_URL and h["Authorization"] == "Bearer sk-or-x" and body["aspect_ratio"] == "16:9"


def test_escoger_qwen_por_voz(jv, ask, M, monkeypatch):
    monkeypatch.setattr(jv, "apply_settings", lambda d: jv.settings.update(d))
    monkeypatch.setattr(jv, "im73_cfgs", lambda: {"qwenor": {"key": "x"}})
    who, msg = ask("usa qwen para las imágenes")
    assert jv.settings["image_provider"] == "qwenor" and "OpenRouter" in msg
    monkeypatch.setattr(jv, "im73_cfgs", lambda: {})
    who, msg = ask("usa qwen")
    assert "no está instalado" in msg
