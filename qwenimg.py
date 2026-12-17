"""12.102 (lógica pura): Qwen Image, el generador de imágenes bueno.

  · En tu PC: Qwen-Image-2.1-Turbo (7B, 8 pasos) con stable-diffusion.cpp, el mismo motor del generador sencillo, pero
    con un modelo de verdad: imágenes de 1024 px, buen texto dentro de la imagen (también en español), y editar fotos.
    Necesita una tarjeta gráfica con unos 10 GB (o menos memoria de video y RAM de sobra, más lento) y ~16 GB de disco.
    Licencia Qwen Research: uso personal y educativo, no comercial.
  · Por internet: el mismo modelo en OpenRouter (con su clave; unos 80 pesos por imagen).
"""
import base64
import re

DIFF_REPO = "unsloth/Qwen-Image-2.1-Turbo-GGUF"
LLM_REPO, LLM_FILE = "unsloth/Qwen3-VL-8B-Instruct-GGUF", "Qwen3-VL-8B-Instruct-UD-Q4_K_XL.gguf"
MMPROJ_FILE = "mmproj-F16.gguf"                                   # para editar fotos: el codificador «ve» la imagen
VAE_REPO, VAE_FILE = "unsloth/Qwen-Image-2.1-FP8", "vae/qwen_image_2.1_vae_bf16.safetensors"
LICENSE = "Qwen Research License (uso personal y educativo, no comercial)"
DISK_GB = 17.0
SIZES = {"1:1": (1024, 1024), "16:9": (1344, 768), "3:4": (896, 1152)}
STEPS, CFG = 8, 1.0

OR_URL = "https://openrouter.ai/api/v1/images"
OR_MODEL = "qwen/qwen-image-2.1-turbo"
OR_ASPECTS = {"1:1": "1:1", "16:9": "16:9", "3:4": "3:4"}

NAMES = {"qwen": "Qwen Image (tu PC)", "qwenor": "Qwen Image (OpenRouter)"}


# ──────────────────────────────────────────────── ¿alcanza el equipo?
def parse_nvidia_smi(text):
    """Salida de «nvidia-smi --query-gpu=name,memory.total --format=csv,noheader,nounits» → (nombre, GB) de la mayor."""
    best = ("", 0.0)
    for line in (text or "").splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) >= 2 and re.fullmatch(r"\d+(?:\.\d+)?", parts[-1]):
            gb = float(parts[-1]) / 1024
            if gb > best[1]:
                best = (", ".join(parts[:-1]), round(gb, 1))
    return best


def plan(vram_gb, ram_gb, disk_gb):
    """→ {"ok", "offload", "msg"}. Con ≥10 GB de video va todo en la tarjeta; con menos, se ayuda de la RAM (más lento)."""
    if disk_gb < DISK_GB:
        return {"ok": False, "offload": False, "msg": f"necesito unos {DISK_GB:.0f} GB libres en el disco y hay {disk_gb:.1f} GB"}
    if vram_gb >= 10:
        return {"ok": True, "offload": False, "msg": f"su tarjeta tiene {vram_gb:.0f} GB: va completo en ella (rápido)"}
    if vram_gb >= 4 and vram_gb + ram_gb >= 22:
        return {"ok": True, "offload": True, "msg": (f"su tarjeta tiene {vram_gb:.0f} GB: me ayudo de la memoria RAM ({ram_gb:.0f} GB); "
                                                     "funciona, pero cada imagen tarda unos minutos")}
    if vram_gb < 4:
        return {"ok": False, "offload": False, "msg": (f"su computador no tiene una tarjeta gráfica con memoria suficiente ({vram_gb:.0f} GB "
                                                      "de video; hacen falta al menos 4, mejor 10 o más). Puedo usar el mismo modelo por "
                                                      "internet con una clave de OpenRouter")}
    return {"ok": False, "offload": False, "msg": (f"entre la tarjeta ({vram_gb:.0f} GB) y la RAM ({ram_gb:.0f} GB) no alcanza la memoria "
                                                  "(hacen falta unos 22 GB entre las dos). Puedo usarlo por internet con una clave de OpenRouter")}


def pick_diffusion(siblings, vram_gb=12.0):
    """El archivo GGUF del modelo: Q4_K_M (el recomendado); con poca memoria de video, uno de 3 bits si existe."""
    names = [s.get("rfilename", s) if isinstance(s, dict) else str(s) for s in siblings or []]
    ggufs = [n for n in names if n.lower().endswith(".gguf") and "mmproj" not in n.lower() and not re.search(r"-\d{5}-of-\d{5}", n)]
    prefs = (["q3_k_m", "q3_k_xl", "q3_k_s", "q4_k_m"] if vram_gb < 8 else []) + ["q4_k_m", "q4_k_xl", "q4_k_s", "q4_0", "q5_k_m", "q8_0"]
    for p in prefs:
        hit = sorted((n for n in ggufs if p in n.lower()), key=len)
        if hit:
            return hit[0]
    return ""


# ──────────────────────────────────────────────── la orden para el motor
def cli_args(exe, files, prompt, out, aspect="", seed=0, offload=False, src="", threads=0):
    """files: {"diff", "llm", "vae", "mmproj"}. Turbo: 8 pasos, CFG 1. Para editar, la foto va con -r y el «ojo» del
    codificador (mmproj)."""
    w, h = SIZES.get(aspect, SIZES["1:1"])
    args = [exe, "--diffusion-model", files["diff"], "--llm", files["llm"], "--vae", files["vae"], "-p", prompt, "-o", out,
            "-W", str(w), "-H", str(h), "--steps", str(STEPS), "--cfg-scale", f"{CFG:.1f}", "--sampling-method", "euler",
            "--diffusion-fa", "--seed", str(int(seed))]
    if src:
        args += ["--llm_vision", files["mmproj"], "-r", src]
    if offload:
        args += ["--offload-to-cpu"]
    if threads:
        args += ["-t", str(int(threads))]
    return args


# ──────────────────────────────────────────────── OpenRouter
def or_payload(prompt, aspect="", src_png=b""):
    p = {"model": OR_MODEL, "prompt": str(prompt)[:4000], "n": 1}
    if aspect in OR_ASPECTS:
        p["aspect_ratio"] = OR_ASPECTS[aspect]
    if src_png:
        p["input_references"] = [{"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(src_png).decode()}}]
    return p


def or_extract(data):
    """(bytes, extensión) de la respuesta de /images (data[].b64_json, o una dirección data:)."""
    d = data if isinstance(data, dict) else {}
    items = d.get("data") or []
    b64 = ""
    if items and isinstance(items[0], dict):
        b64 = items[0].get("b64_json") or ""
        if not b64 and str(items[0].get("url", "")).startswith("data:image/"):
            b64 = items[0]["url"]
    if not b64:
        raise ValueError("OpenRouter no devolvió la imagen")
    raw = base64.b64decode(re.sub(r"^data:image/\w+;base64,", "", b64))
    if len(raw) < 50:
        raise ValueError("la imagen llegó vacía")
    return raw, (".png" if raw[:8] == b"\x89PNG\r\n\x1a\n" else ".webp" if raw[8:12] == b"WEBP" else ".jpg")


INSTALL_RX = re.compile(r"\b(?:instala|descarga|baja|prepara)(?:me)?\s+(?:el\s+)?(?:generador\s+(?:de\s+imagenes\s+)?(?:qwen(?:\s+image)?|bueno|de calidad|mejor|potente)|"
                        r"qwen(?:\s+image)?)\b")
