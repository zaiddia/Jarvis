"""Conector de IA (Ollama, Gemini, Claude, OpenAI y compatibles) y modo sin internet.

Parte de Jarvis (antes dentro de jarvis.py). Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import honesto
import datetime
import json
import os
import re
import skills
import socket
import threading
import time
import urllib.request

import visual as VIS
import unallamada as UNA
from nucleo import J


# =============================================================================
# CONECTOR DE IA: Ollama, Gemini, Claude y cualquier API compatible con OpenAI
# (ChatGPT, DeepSeek, Kimi, Grok, Mistral, Groq, OpenRouter, LM Studio...)
# =============================================================================
class AIError(Exception):
    """Error de IA con explicación en español.
    why  = motivo corto y claro (se dice en voz alta)
    kind = key | quota | balance | model | region | perm | server | bad | net | config"""

    def __init__(self, msg, code=None, raw="", kind="bad", why=None):
        super().__init__(msg)
        self.code, self.raw, self.kind = code, raw or msg, kind
        self.why = why or msg


GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta"
_SHORT_REASON = {"key": "clave inválida", "quota": "sin cuota", "balance": "sin saldo",
                 "model": "modelo no disponible", "region": "región no admitida",
                 "perm": "sin permiso", "server": "servicio caído", "net": "sin conexión",
                 "config": "falta configurar", "bad": "error"}


def _api_message(body):
    """Saca el mensaje legible de un error JSON de cualquier proveedor."""
    try:
        d = json.loads(body)
    except ValueError:
        return re.sub(r"\s+", " ", body).strip()[:220]
    if isinstance(d, list) and d:
        d = d[0]
    err = d.get("error", d) if isinstance(d, dict) else d
    if isinstance(err, dict):
        return str(err.get("message") or err.get("type") or err)[:300]
    return str(err)[:300]


def _classify(code, body):
    msg = J._api_message(body)
    low = f"{msg} {body[:600]}".lower()
    if "location is not supported" in low or ("region" in low and "not supported" in low):
        kind, why = "region", "el servicio no está disponible en tu país o región"
    elif (code == 401 or "api key not valid" in low or "invalid api key" in low
          or "invalid x-api-key" in low or "incorrect api key" in low or "api_key_invalid" in low
          or "invalid_api_key" in low or "authentication" in low or "unauthorized" in low):
        kind, why = "key", "la clave de API no es válida. Revísala o crea una nueva"
    elif code == 429 and not ("insufficient balance" in low or "credit balance" in low):
        # 12.33: Gemini responde 429 «You exceeded your current quota, please check your plan and billing»: es el límite de
        # peticiones (por minuto o del día), no falta de saldo. Antes salía «sin saldo» y no se probaba otro modelo.
        kind, why = "quota", "se agotó la cuota o hay demasiadas peticiones. Espera un minuto o revisa tu plan"
    elif (code == 402 or "insufficient balance" in low or "credit balance" in low
          or "insufficient_quota" in low or "billing" in low or "payment" in low):
        kind, why = "balance", "tu cuenta no tiene saldo o crédito disponible"
    elif code == 429 or "quota" in low or "resource_exhausted" in low or "rate limit" in low:
        kind, why = "quota", "se agotó la cuota o hay demasiadas peticiones. Espera un minuto o revisa tu plan"
    elif (code == 404 or "model_not_found" in low or "no longer available" in low
          or ("model" in low and ("not found" in low or "does not exist" in low
                                  or "not available" in low or "not supported" in low
                                  or "no access" in low or "not have access" in low))):
        kind, why = "model", "el modelo elegido no existe o tu cuenta no tiene acceso a él"
    elif code == 403 or "permission" in low:
        kind, why = "perm", "tu clave no tiene permiso. Activa la API en tu cuenta del proveedor"
    elif (code or 0) >= 500 or "overloaded" in low:
        kind, why = "server", "el servicio está caído o saturado en este momento"
    else:
        kind, why = "bad", "el servicio rechazó la petición"
    return kind, why, msg


def _host(url):
    return urllib.parse.urlsplit(url).netloc or url


# 12.150: cuánto se espera a que una IA de internet empiece a contestar antes de preguntarle a otra. Antes eran 3 minutos.
WAIT_TALK, WAIT_ORDER, WAIT_LAST = 10, 20, 60


def _lenta(url):
    e = J.AIError(f"{J._host(url)} tardó demasiado en responder.", code=0, kind="net", why="el servicio tardó demasiado en responder")
    e.lenta = True
    return e


def _http(method, url, headers=None, payload=None, timeout=120, stream=False):
    """Petición HTTP con errores traducidos. Nunca incluye la URL completa en los mensajes
    (podría llevar una clave)."""
    J.en128_check()
    J.mv_pulse("internet")                                # 12.88: el mapa en vivo
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    try:
        J.env_note(method, url, payload)               # 12.76: el registro de lo que se manda a internet (sin el contenido)
    except Exception:
        pass
    h = {"Content-Type": "application/json", "User-Agent": f"Jarvis/{J.VERSION}"}
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        r = J.cx_open(method, url, h, data, timeout)    # 12.93: por la conexión que ya está abierta (si se puede)
        if r is None:
            r = J.abre155(req, timeout)                # 12.155: lo de este equipo, nunca por el proxy
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        kind, why, msg = J._classify(e.code, body)
        raise J.AIError(f"{why}. (HTTP {e.code}: {msg})", code=e.code, raw=body[:800], kind=kind, why=why)
    except urllib.error.URLError as e:
        if isinstance(e.reason, TimeoutError):
            raise _lenta(url)
        raise J.AIError(f"Sin conexión con {J._host(url)}: {e.reason}. Revisa tu internet.",
                      code=0, kind="net", why=f"no hay conexión con {J._host(url)}. Revisa tu internet")
    except (TimeoutError, socket.timeout):
        raise _lenta(url)
    if stream:
        return r
    with r:
        txt = r.read().decode("utf-8", "replace")
    try:
        return json.loads(txt)
    except ValueError:
        raise J.AIError(f"Respuesta no válida de {J._host(url)}: {txt[:150]}")


def _http_json(method, url, api_key="", payload=None, timeout=120):
    """Compatibilidad con código antiguo."""
    return J._http(method, url, {"Authorization": f"Bearer {api_key}"} if api_key else None,
                 payload, timeout)


def _drop_path(obj, path):
    obj = json.loads(json.dumps(obj))
    cur, parts = obj, path.split(".")
    for p in parts[:-1]:
        cur = cur.get(p) if isinstance(cur, dict) else None
        if cur is None:
            return obj
    if isinstance(cur, dict):
        cur.pop(parts[-1], None)
    return obj


_rejected = {}                                         # 12.49: (servidor, modelo) → parámetros que no acepta (no se vuelven a mandar)


def _post(url, headers, payload, optional=(), timeout=180, stream=False):
    """POST que se adapta: si el proveedor rechaza un parámetro opcional (temperatura,
    modo JSON, «pensamiento»...), lo quita y reintenta una vez. 12.49: y lo recuerda, para no
    perder una petición en cada respuesta."""
    key = (J._host(url), str((payload or {}).get("model", "")) if isinstance(payload, dict) else "")
    timeout = min(timeout, getattr(J._tl, "wait150", 0) or timeout)      # 12.150
    for p in _rejected.get(key, ()):
        payload = J._drop_path(payload, p)
    try:
        return J._http("POST", url, headers, payload, timeout, stream)
    except J.AIError as e:
        if e.code != 400 or e.kind != "bad":
            raise
        low = e.raw.lower()
        drop = [p for p, words in optional if any(w in low for w in words)]
        if drop:
            _rejected.setdefault(key, set()).update(drop)
        if not drop and any(w in low for w in ("unsupported", "not supported", "unknown",
                                                "unrecognized", "invalid", "extra", "not allowed")):
            drop = [p for p, _ in optional]
        if not drop:
            raise
        for p in drop:
            payload = J._drop_path(payload, p)
        J.log_terminal(f"{J._host(url)} no acepta {', '.join(p.split('.')[-1] for p in drop)}; "
                     "reintento sin ello.", "IA")
        return J._http("POST", url, headers, payload, timeout, stream)


def _sse_lines(resp):
    """Recorre las líneas «data: ...» de una respuesta en streaming (SSE)."""
    J._tl.resp150 = resp
    with resp:
        for raw in resp:
            line = raw.decode("utf-8", "replace").strip()
            if line.startswith("data:"):
                chunk = line[5:].strip()
                if chunk and chunk != "[DONE]":
                    yield chunk


def _png_b64(path):
    import base64
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def _img_small(path, max_px=1024):
    """12.8: para la IA integrada, la imagen más pequeña (JPEG de máx. 1024 px): la lee varias veces más rápido sin perder
    lo que importa de un taller o de la pizarra. → (mime, base64)."""
    import base64
    import io
    try:
        from PIL import Image, ImageOps
        with Image.open(path) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            im.thumbnail((max_px, max_px))
            buf = io.BytesIO()
            im.save(buf, "JPEG", quality=88)
        return "image/jpeg", base64.b64encode(buf.getvalue()).decode()
    except Exception:
        return J._img_mime(path), J._png_b64(path)


def _img_mime(path):
    """12.3: el tipo real de la imagen (una foto .jpg declarada como PNG la rechaza Claude)."""
    try:
        with open(path, "rb") as f:
            head = f.read(12)
    except OSError:
        return "image/png"
    if head[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "image/webp"
    if head[:3] == b"GIF":
        return "image/gif"
    return "image/png"


def _img_list(image_path):
    """12.3: una imagen o varias (las páginas de un taller)."""
    if not image_path:
        return []
    return [p for p in (image_path if isinstance(image_path, (list, tuple)) else [image_path]) if p]


def _model_name(m):
    for key in ("model", "name"):
        v = m.get(key) if isinstance(m, dict) else getattr(m, key, None)
        if v:
            return str(v)
    return ""


def _ai_cfg(override=None):
    """Configuración efectiva del proveedor (los valores de «override» vienen de la página
    de Ajustes al pulsar «Probar»; los vacíos se toman de lo guardado)."""
    o = {k: v for k, v in (override or {}).items() if v not in (None, "")}
    pid = str(o.get("ai_provider") or J.settings["ai_provider"])
    if pid not in J.PROVIDERS:
        pid = "ollama"
    sp = J.PROVIDERS[pid]
    if override is None:                               # 12.155: la que conviene ahora (con cupo; sin internet, la de tu equipo)
        a = getattr(J._tl, "forzada155", None) or J.au155_cfg()
        if a:
            return J.pr122_safe(dict(a))

    def get(k):
        return str(o.get(k, J.settings.get(k, "")) or "").strip()

    base = get("openai_base_url") if sp.get("custom") else sp.get("base", "")
    if sp.get("coding_base") and str(o.get("zai_coding", J.settings.get("zai_coding", ""))).lower() in ("1", "true", "on", "yes"):
        base = sp["coding_base"]                       # 12.73: clave del «GLM Coding Plan» de Z.ai: otra dirección
    if override is None and pid not in ("ollama", "motor") and J.is_offline() and J.net["local_model"]:
        # sin internet: la IA de tu equipo responde mientras vuelve la conexión (12.6: la integrada primero; si no, Ollama)
        if J.net["local_model"].startswith("motor:"):
            return dict(J._ai_cfg({"ai_provider": "motor"}), label="Jarvis local (sin internet)", offline=True)
        return dict(J._ai_cfg({"ai_provider": "ollama", "ollama_model": J.net["local_model"]}),
                    label="Ollama (sin internet)", offline=True)
    fast = getattr(J._tl, "fast_model", "") if override is None and pid not in ("ollama", "motor") else ""      # 12.1: dos cerebros
    strong = getattr(J._tl, "strong_model", "") if override is None and pid not in ("ollama", "motor") and not fast else ""   # 12.71
    out = {"ai_provider": pid, "kind": sp["kind"], "spec": sp, "label": sp["short"],
            "model": fast or strong or get(f"{pid}_model"), "fast": bool(fast), "key": "" if pid == "ollama" else get(f"{pid}_api_key"),
            "base": base.rstrip("/"),
            "ollama_host": J.autoia.host_ollama(get("ollama_host"), J.DEFAULT_SETTINGS["ollama_host"])}
    return J.pr122_safe(out) if override is None else out      # 12.122: en la práctica de estudiantes, nunca una IA sin censura


def _need_key(cfg):
    if cfg["kind"] != "ollama" and not cfg["spec"].get("custom") and not cfg["spec"].get("no_key") and not cfg["key"]:
        raise J.AIError(f"Falta la clave de API de {cfg['label']} (Ajustes › Inteligencia artificial).", kind="config",
                      why=f"falta poner la clave de {cfg['label']} en Ajustes, sección IA")


# ---- Gemini (Google) --------------------------------------------------------
def _gemini_headers(cfg):
    return {"x-goog-api-key": cfg["key"]}          # la clave va en cabecera, no en la URL


def _gemini_body(cfg, messages, max_tokens, json_mode=False, image_path=None,
                 audio_wav=None, temperature=None):
    system = " ".join(m["content"] for m in messages if m["role"] == "system")
    contents = []
    for m in messages:
        if m["role"] == "system":
            continue
        role = "model" if m["role"] == "assistant" else "user"
        contents.append({"role": role, "parts": [{"text": m["content"]}]})
    if image_path:
        if not contents:
            contents.append({"role": "user", "parts": []})
        for ip in J._img_list(image_path):
            contents[-1]["parts"].append({"inlineData": {"mimeType": J._img_mime(ip), "data": J._png_b64(ip)}})
    if audio_wav:
        import base64
        if not contents:
            contents.append({"role": "user", "parts": []})
        contents[-1]["parts"].append({"inlineData": {"mimeType": "audio/wav",
                                                     "data": base64.b64encode(audio_wav).decode()}})
    gen = {"temperature": J.settings["ai_temperature"] if temperature is None else temperature,
           "maxOutputTokens": max_tokens}
    if json_mode:
        gen["responseMimeType"] = "application/json"
    # «Pensamiento»: consume tokens de salida y retrasa la respuesta. Para hablar conviene
    # poco: Gemini 2.x flash se apaga (presupuesto 0); Gemini 3 flash en nivel bajo. Los
    # flash-lite ya vienen al mínimo y los pro piensan siempre. Si el modelo no acepta
    # este ajuste, _post lo quita solo.
    ml = cfg["model"].lower()
    if re.match(r"gemini-[12]\.", ml):
        if "flash" in ml:
            gen["thinkingConfig"] = {"thinkingBudget": 0}
    elif "flash" in ml and "lite" not in ml:
        gen["thinkingConfig"] = {"thinkingLevel": "low"}
    elif ml.startswith("gemini-helium"):               # 12.126: de fábrica piensa «high»: para conversar tardaría mucho
        gen["thinkingConfig"] = {"thinkingLevel": "high" if cfg.get("heavy") else "minimal"}
        if cfg.get("heavy"):
            gen["maxOutputTokens"] = min(65536, int(max_tokens or 2048) + 8192)     # lo que piensa también cuenta
    if getattr(J._tl, "think", "") == "high" and not re.match(r"gemini-[12]\.", ml):    # 12.71: lo difícil, pensando a fondo
        gen["thinkingConfig"] = {"thinkingLevel": "high"}
        gen["maxOutputTokens"] = max(int(max_tokens or 0), 8192)
    body = {"contents": contents, "generationConfig": gen}
    if system.strip():
        body["systemInstruction"] = {"parts": [{"text": system}]}
    return body


_GEMINI_OPTIONAL = (("generationConfig.thinkingConfig", ("thinking",)),
                    ("generationConfig.responseMimeType", ("mime",)),
                    ("generationConfig.temperature", ("temperature",)))


def _gemini_text(data, strip=True):
    if isinstance(data, dict) and data.get("error"):
        kind, why, msg = J._classify(data["error"].get("code"), json.dumps(data))
        raise J.AIError(f"Gemini: {msg}", kind=kind, why=why)
    try:
        parts = data["candidates"][0]["content"]["parts"]
    except (KeyError, IndexError, TypeError):
        return ""
    txt = "".join(p.get("text", "") for p in parts if not p.get("thought"))
    return txt.strip() if strip else txt


def gemini_chat(cfg, messages, json_mode=False, max_tokens=2048, image_path=None):
    url = f"{J.GEMINI_BASE}/models/{cfg['model']}:generateContent"
    data = J._post(url, J._gemini_headers(cfg),
                 J._gemini_body(cfg, messages, max_tokens, json_mode, image_path), J._GEMINI_OPTIONAL)
    return J._gemini_text(data)


def gemini_stream(cfg, messages, image_path=None):
    url = f"{J.GEMINI_BASE}/models/{cfg['model']}:streamGenerateContent?alt=sse"
    resp = J._post(url, J._gemini_headers(cfg), J._gemini_body(cfg, messages, 2048, image_path=image_path),
                 J._GEMINI_OPTIONAL, stream=True)

    def it():
        for chunk in J._sse_lines(resp):
            try:
                txt = J._gemini_text(json.loads(chunk), strip=False)
            except ValueError:
                continue
            if txt:
                yield txt
    return it()


# ---- Claude (Anthropic) -----------------------------------------------------
def _anthropic_headers(cfg):
    return {"x-api-key": cfg["key"], "anthropic-version": "2023-06-01"}


def _anthropic_body(cfg, messages, max_tokens, image_path=None, stream=False):
    system = "\n".join(m["content"] for m in messages if m["role"] == "system")
    conv = []
    for m in messages:                       # Claude exige turnos alternos usuario/asistente
        if m["role"] == "system":
            continue
        role = "assistant" if m["role"] == "assistant" else "user"
        if conv and conv[-1]["role"] == role:
            conv[-1]["content"][0]["text"] += "\n" + m["content"]
        else:
            conv.append({"role": role, "content": [{"type": "text", "text": m["content"]}]})
    if conv and conv[0]["role"] == "assistant":
        conv.insert(0, {"role": "user", "content": [{"type": "text", "text": "(continuamos)"}]})
    if image_path and conv:
        for ip in reversed(J._img_list(image_path)):
            conv[-1]["content"].insert(0, {"type": "image", "source": {
                "type": "base64", "media_type": J._img_mime(ip), "data": J._png_b64(ip)}})
    # Sin «temperature»: los modelos Claude actuales la rechazan si no es la de fábrica.
    body = {"model": cfg["model"], "max_tokens": max_tokens, "messages": conv}
    if system:
        body["system"] = system
    if stream:
        body["stream"] = True
    return body


def anthropic_chat(cfg, messages, max_tokens=1024, image_path=None):
    data = J._post(cfg["base"] + "/messages", J._anthropic_headers(cfg),
                 J._anthropic_body(cfg, messages, max_tokens, image_path))
    return "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text").strip()


def anthropic_stream(cfg, messages, image_path=None):
    resp = J._post(cfg["base"] + "/messages", J._anthropic_headers(cfg),
                 J._anthropic_body(cfg, messages, 1024, image_path, stream=True), stream=True)

    def it():
        for chunk in J._sse_lines(resp):
            try:
                ev = json.loads(chunk)
            except ValueError:
                continue
            if ev.get("type") == "error":
                kind, why, msg = J._classify(None, chunk)
                raise J.AIError(f"Claude: {msg}", kind=kind, why=why)
            d = ev.get("delta") or {}
            if ev.get("type") == "content_block_delta" and d.get("type") == "text_delta" and d.get("text"):
                yield d["text"]
    return it()


# ---- APIs compatibles con OpenAI ----------------------------------------------
def _oa_headers(cfg):
    h = {"Authorization": f"Bearer {cfg['key']}"} if cfg["key"] else {}
    if cfg["ai_provider"] == "openrouter":
        h["X-Title"] = "Jarvis"
    return h


def _oa_body(cfg, messages, max_tokens, json_mode=False, stream=False, image_path=None):
    sp = cfg["spec"]
    msgs = [dict(m) for m in messages]
    if image_path and msgs:
        local = cfg.get("ai_provider") == "motor"
        parts = []
        for ip in J._img_list(image_path):
            mime, b64 = J._img_small(ip) if local else (J._img_mime(ip), J._png_b64(ip))
            parts.append({"type": "image_url", "image_url": {"url": f"data:{mime};base64," + b64}})
        msgs[-1]["content"] = [{"type": "text", "text": msgs[-1]["content"]}] + parts
    tp = sp.get("tokens_param", "max_tokens")
    asked = int(max_tokens or 0)
    if sp.get("min_tokens"):                           # 12.44: los que piensan gastan tokens antes de responder (Kimi en NVIDIA)
        max_tokens = max(asked, sp["min_tokens"])
    if sp.get("max_out"):
        max_tokens = min(max_tokens, sp["max_out"])     # 12.48: IteraCompute: hasta 8.192 por respuesta
    model = cfg["model"]
    if image_path and sp.get("vision_model") and not re.search(sp.get("vision_re", "$^"), str(model or ""), re.I):
        model = sp["vision_model"]                     # 12.73: GLM-4.7 Flash no ve: la foto va a GLM-4.6V Flash (también gratis)
    body = {"model": model, "messages": msgs, tp: max_tokens}
    if sp.get("glm_thinking"):                         # 12.73: GLM piensa solo en lo difícil; lo corto (voz) sale ya
        deep = getattr(J._tl, "think", "") == "high" or asked >= J.HEAVY_MIN_TOKENS
        body["thinking"] = {"type": "enabled" if deep else "disabled"}
    if sp.get("quick_no_think") and asked < J.HEAVY_MIN_TOKENS:
        body["chat_template_kwargs"] = {"enable_thinking": False}   # 12.48: Qwen3.8 sin pensar para lo corto: responde ya
    if sp.get("reasoning_effort") and re.search(sp.get("reasoning_re", "."), str(cfg.get("model") or ""), re.I):
        body["reasoning_effort"] = sp["reasoning_effort"]      # pensar poco: responde antes (si no lo acepta, se quita solo)
        if sp.get("quick_effort") and asked < J.HEAVY_MIN_TOKENS:
            body["reasoning_effort"] = sp["quick_effort"]      # 12.60: SenseNova: sin pensar para lo corto (voz)
        if getattr(J._tl, "think", "") == "high":
            body["reasoning_effort"] = "high"                  # 12.71: lo difícil, pensando a fondo
    if sp.get("reasoning_obj"):                        # 12.120: Infron: «reasoning»: {"effort": …}; lo corto (voz), sin pensar
        deep = getattr(J._tl, "think", "") == "high"
        body["reasoning"] = {"effort": "high" if deep else "low" if asked >= J.HEAVY_MIN_TOKENS else "none"}
    if cfg.get("ai_provider") == "motor":
        body["cache_prompt"] = True                    # 12.7: la IA integrada reusa lo ya leído
        body["chat_template_kwargs"] = {"enable_thinking": False}   # 12.20: sin «pensar en voz alta»: responde antes
    if not sp.get("no_temp"):
        body["temperature"] = J.settings["ai_temperature"]
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    if stream:
        body["stream"] = True
    return body, (("temperature", ("temperature",)), ("response_format", ("response_format", "json")),
                  (tp, (tp,)), ("chat_template_kwargs", ("chat_template_kwargs", "enable_thinking")),
                  ("reasoning_effort", ("reasoning_effort", "reasoning")), ("thinking", ("thinking",)),
                  ("reasoning", ("reasoning",)))


def openai_chat(cfg, messages, json_mode=False, max_tokens=1024, image_path=None):
    if cfg.get("ai_provider") == "motor" and not image_path and (max_tokens or 0) > 1200:
        return J.motor155_largo(cfg, messages, json_mode, max_tokens)      # 12.155: por partes, sin límite de tiempo
    body, opt = J._oa_body(cfg, messages, max_tokens, json_mode, image_path=image_path)
    data = J._post(cfg["base"] + "/chat/completions", J._oa_headers(cfg), body, opt,
                   timeout=600 if cfg.get("ai_provider") == "motor" or cfg["spec"].get("thinks") else 180)      # 12.8: la IA del equipo, con fotos, tarda más
    try:
        return (data["choices"][0]["message"].get("content") or "").strip()
    except (KeyError, IndexError, TypeError):
        raise J.AIError(f"Respuesta inesperada de {cfg['label']}: {str(data)[:200]}")


def openai_stream(cfg, messages, image_path=None):
    body, opt = J._oa_body(cfg, messages, 1024, stream=True, image_path=image_path)
    resp = J._post(cfg["base"] + "/chat/completions", J._oa_headers(cfg), body, opt, stream=True)

    def it():
        for chunk in J._sse_lines(resp):
            try:
                d = json.loads(chunk)
            except ValueError:
                continue
            if d.get("error"):
                kind, why, msg = J._classify(None, chunk)
                raise J.AIError(f"{cfg['label']}: {msg}", kind=kind, why=why)
            for ch in d.get("choices") or []:
                txt = (ch.get("delta") or {}).get("content")
                if txt:
                    yield txt
    return J.skip_think(it()) if cfg["spec"].get("thinks") else it()


def skip_think(chunks):
    """12.44: quita del texto en vivo lo que va entre <think> y </think> (para que la voz no lea el razonamiento)."""
    buf, inside = "", False
    for c in chunks:
        buf += c
        out = ""
        while buf:
            if inside:
                j = buf.find("</think>")
                if j < 0:
                    buf = buf[-8:]
                    break
                buf, inside = buf[j + 8:], False
            else:
                i = buf.find("<think>")
                if i < 0:
                    keep = next((k for k in range(min(7, len(buf)), 0, -1) if "<think>".startswith(buf[-k:])), 0)
                    out += buf[:len(buf) - keep]
                    buf = buf[len(buf) - keep:]
                    break
                out += buf[:i]
                buf, inside = buf[i + 7:], True
        if out:
            yield out
    if buf and not inside:
        yield buf


# ---- Lista de modelos y elección automática -----------------------------------
def ai_list_models(cfg):
    kind = cfg["kind"]
    if cfg.get("ai_provider") == "motor":
        J.motor_ensure()
    if kind == "ollama":
        if J.ollama is None:
            raise J.AIError("Falta la librería 'ollama' (pip install ollama).", kind="config")
        J.ollama_ensure(cfg["ollama_host"])            # 12.19: si está cerrado, lo enciende escondido
        try:
            resp = J.oll_client(cfg["ollama_host"], 8).list()
        except Exception as e:
            why = "Ollama no está abierto en este equipo" if J._ollama_exe() else "Ollama no está instalado en este equipo"
            raise J.AIError(f"Ollama no responde en {cfg['ollama_host']}: {e}", kind="net", why=why)
        models = resp.models if hasattr(resp, "models") else resp["models"]
        names = sorted(filter(None, (J._model_name(m) for m in models)))
        J.au155_nombres(names)
        return names
    J._need_key(cfg)
    if kind == "gemini":
        data = J._http("GET", f"{J.GEMINI_BASE}/models?pageSize=200", J._gemini_headers(cfg), timeout=10)
        out = []
        for m in data.get("models", []):
            name = (m.get("name") or "").replace("models/", "")
            if ("generateContent" in (m.get("supportedGenerationMethods") or [])
                    and name.startswith("gemini") and not J.MODEL_EXCLUDE.search(name)):
                out.append(name)
        return sorted(set(out))
    if kind == "anthropic":
        data = J._http("GET", cfg["base"] + "/models?limit=100", J._anthropic_headers(cfg), timeout=10)
        return sorted(m["id"] for m in data.get("data", []) if m.get("id"))
    fixed = list(cfg["spec"].get("models") or [])
    try:
        data = J._http("GET", cfg["base"] + "/models", J._oa_headers(cfg), timeout=10)
    except J.AIError as e:
        if not fixed or e.kind in ("key", "perm", "region"):
            raise
        return fixed                                   # 12.73: Z.ai no publica la lista: la fija (primero los gratis)
    items = data.get("data", data if isinstance(data, list) else [])
    ids = [m.get("id", "") for m in items if isinstance(m, dict)]
    ids = sorted(i for i in ids if i and not J.MODEL_EXCLUDE.search(i))
    if cfg["spec"].get("only_models"):                 # 12.120: solo esos, aunque la cuenta tenga cientos
        return [i for i in fixed if i in ids] or fixed
    if fixed:
        return fixed + [i for i in ids if i not in fixed]
    return ids


def _version_key(name):
    nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", name)[:3]]
    unstable = bool(re.search(r"preview|exp|beta|alpha|\d{4}-\d{2}|\d{8}", name))
    return (not unstable, nums, -len(name))


def _recommend_model(pid, models, exclude=()):
    """El modelo más adecuado para hablar entre los que tiene tu cuenta."""
    sp = J.PROVIDERS[pid]
    models = [m for m in models if m not in exclude]
    if not models:
        return ""
    if sp.get("model") in models:
        return sp["model"]
    for pat in sp.get("prefer", []):
        cands = [m for m in models if re.search(pat, m)]
        if cands:
            return max(cands, key=J._version_key)
    return "" if sp["kind"] == "ollama" else models[0]


def _switch_model(cfg, new, reason):
    key = f"{cfg['ai_provider']}_model"
    old = J.settings.get(key, "")
    with J.settings_lock:
        J.settings[key] = new
        try:
            J.save_settings_file()
        except Exception:
            pass
    J.log_terminal(f"{cfg['label']}: uso el modelo «{new}» en vez de «{old or 'ninguno'}» ({reason}).", "IA")
    try:
        J.socketio.emit("settings_updated", J.public_settings())
    except Exception:
        pass
    return dict(cfg, model=new)


def _ensure_model(cfg):
    """Si no hay modelo elegido, toma el mejor de la cuenta."""
    if cfg["model"] or cfg["kind"] == "ollama":
        return cfg
    best = J._recommend_model(cfg["ai_provider"], J.ai_list_models(cfg))
    if not best:
        raise J.AIError("No hay modelo seleccionado. Elige uno en Ajustes › Inteligencia artificial.", kind="config",
                      why="no hay modelo elegido. Elige uno en Ajustes, sección IA")
    return J._switch_model(cfg, best, "no había ninguno elegido")


def _primera(it):
    """Espera la primera palabra (el servicio puede abrir la conexión y quedarse callado). → el mismo flujo, completo."""
    try:
        first = next(it)
    except StopIteration:
        return iter(())
    except (TimeoutError, socket.timeout):
        raise _lenta("https://" + "la IA")
    try:                                               # ya empezó: una pausa a mitad de la respuesta no la corta
        J._tl.resp150.fp.raw._sock.settimeout(WAIT_LAST)
    except AttributeError:
        pass

    def todo():
        yield first
        yield from it
    return todo()


def _sin_colgarse(cfg, fn, wait):
    """12.150: si la IA no empieza a contestar en «wait» segundos, contesta otra (tu respaldo, u otro modelo de la misma
    cuenta). Si no hay otra que pueda, se le vuelve a preguntar a la tuya con más paciencia."""
    if J._is_local_ai(cfg) or cfg.get("heavy") or cfg.get("code") or cfg["spec"].get("thinks") or getattr(J._tl, "think", "") == "high":
        return J._with_fallback(cfg, fn)               # las que piensan a fondo sí tardan: es normal
    antes = getattr(J._tl, "wait150", 0)
    J._tl.wait150 = wait
    t0 = time.time()
    try:
        return J._with_fallback(cfg, fn)
    except J.AIError as e:
        if not getattr(e, "lenta", False):
            raise
        J.rapidez.stuck(cfg["label"], time.time() - t0)
        J.c73_mark(cfg, "server")                      # las siguientes van directo a la que responde
        for bk in J.c73_backups(cfg):
            if J._is_local_ai(bk):
                J._tl.wait150 = 0
            J.log_terminal(f"{cfg['label']} lleva {time.time() - t0:.0f} s sin contestar; respondo con {bk['label']}.", "IA")
            try:
                return fn(J._ensure_model(bk))
            except J.AIError as e2:
                J.c73_mark(bk, "server" if getattr(e2, "lenta", False) else e2.kind)
            finally:
                J._tl.wait150 = wait
        try:
            return J._try_other_models(cfg, fn, e, tries=1)
        except J.AIError:
            pass
        J.log_terminal(f"{cfg['label']} no contesta y no hay otra IA lista; espero un poco más.", "IA")
        J._tl.wait150 = WAIT_LAST
        return fn(J._ensure_model(cfg))
    finally:
        J._tl.wait150 = antes


def _with_fallback(cfg, fn):
    """Ejecuta fn(cfg). Si el modelo no existe o la cuenta no tiene acceso (p. ej. Gemini 2.5
    con claves nuevas), cambia solo al mejor modelo disponible y reintenta."""
    cfg = J._ensure_model(cfg)
    if cfg.get("ai_provider") and J.c73_is_down(cfg["ai_provider"]) and not J._is_local_ai(cfg):
        for bk in J.c73_backups(cfg):                  # 12.74: la tuya falló hace un momento: directo a la que responde
            try:
                return fn(J._ensure_model(bk))
            except J.AIError as e0:
                J.c73_mark(bk, e0.kind)
    if J._alt["for"] == cfg["model"] and time.time() < J._alt["until"]:
        try:
            return fn(dict(cfg, model=J._alt["model"]))        # hace poco el elegido estaba saturado: directo al que sí respondió
        except J.AIError:
            J._alt["until"] = 0.0
    try:
        return fn(cfg)
    except J.AIError as e:
        if cfg.get("heavy") and cfg.get("ai_provider") == "gemini":      # 12.126: que Helium se llene no cambia ni frena tu Gemini de siempre
            J.heavy_pause("gemini", e.kind)
            if cfg.get("fina"):
                J.log_terminal(f"Gemini Helium no pudo ({J._SHORT_REASON.get(e.kind, 'sin responder')}); lo reviso con {cfg['fina']['model']}.", "IA")
                return _with_fallback(cfg["fina"], fn)
            raise
        if e.kind in ("server", "quota", "balance") and not J._is_local_ai(cfg):
            J.c73_mark(cfg, e.kind)                    # 12.74: descansa un momento; las siguientes van directo al respaldo
            try:
                if e.kind == "balance":
                    raise e
                return J._try_other_models(cfg, fn, e)     # 12.22: saturado o sin cuota: prueba con otro modelo, solo esta vez
            except J.AIError as e2:
                chain = J.c73_backups(cfg)             # 12.48: tampoco: otra IA que tengas (12.74: una cadena, nunca parado)
                if not chain:
                    raise
                last = e2
                for bk in chain:
                    J.log_terminal(f"{cfg['label']} está {J._SHORT_REASON.get(last.kind, 'sin responder')}; respondo con {bk['label']}.", "IA")
                    try:
                        return fn(J._ensure_model(bk))
                    except J.AIError as e3:
                        J.c73_mark(bk, e3.kind)
                        last = e3
                raise last
        if e.kind != "model" or cfg["kind"] == "ollama":
            raise
        try:
            models = J.ai_list_models(cfg)
        except J.AIError:
            raise e
        best = J._recommend_model(cfg["ai_provider"], models, exclude=(cfg["model"],))
        if not best:
            raise
        return fn(J._switch_model(cfg, best, "el anterior no está disponible para tu cuenta"))


_alt = {"until": 0.0, "model": "", "for": ""}


def _try_other_models(cfg, fn, err, tries=2):
    """El modelo elegido está saturado (o se le acabó la cuota del minuto): prueba hasta 2 modelos más de la misma
    cuenta. No cambia tu elección en Ajustes; solo recuerda 5 minutos cuál respondió, para ir directo a ese."""
    try:
        models = J.ai_list_models(cfg)
    except Exception:
        raise err
    tried = [cfg["model"]]
    for _ in range(tries):
        alt = J._recommend_model(cfg["ai_provider"], models, exclude=tuple(tried))
        if not alt:
            break
        tried.append(alt)
        try:
            out = fn(dict(cfg, model=alt))
        except J.AIError as e2:
            if e2.kind in ("server", "quota", "model"):
                continue
            raise
        J._alt.update(until=time.time() + 300, model=alt)
        J._alt["for"] = cfg["model"]
        J.log_terminal(f"{cfg['label']}: «{cfg['model']}» está {'saturado' if err.kind == 'server' else 'sin cuota'}; respondí con «{alt}».", "IA")
        return out
    raise err


def _cloud_chat(cfg, messages, json_mode=False, image_path=None, max_tokens=None):
    motor = cfg.get("ai_provider") == "motor"
    J.au155["uso"] += motor
    try:
        out = J._cloud_chat_go(cfg, messages, json_mode, image_path, max_tokens)
    finally:
        J.au155["uso"] -= motor
    J.c73_ok(cfg)
    J.ia125_note(cfg)                                  # 12.125: el HUD muestra la que respondió de verdad
    return out


def _cloud_chat_go(cfg, messages, json_mode=False, image_path=None, max_tokens=None):
    J.pr122_guard(cfg)
    if cfg.get("ai_provider") == "motor":              # 12.6: la IA integrada se enciende sola si hace falta
        if not image_path:
            max_tokens = J.motor155_prepara(cfg, messages, max_tokens)
        J.motor_ensure()
        if image_path and not J.motor_sees():
            raise J.AIError("La IA integrada no ve imágenes.", kind="config",
                            why="la IA integrada todavía no ve imágenes: di «Jarvis, dale visión a la IA local»")
        if J.mini_use(json_mode, image_path, max_tokens):       # 12.41: entender una orden lo hace el cerebro mini (más rápido)
            try:
                return J.mini_chat(cfg, messages, json_mode, max_tokens)
            except Exception as e:
                J.log_terminal(f"El cerebro mini no respondió ({str(e)[:60]}); pregunto a la IA grande.", "IA LOCAL")
        return J.motorlocal.clean_reply(J.openai_chat(cfg, messages, json_mode, max_tokens or (900 if json_mode else 450),
                                                      image_path=image_path))
    tokens = max_tokens or (1024 if json_mode else 2048)
    if cfg["spec"].get("thinks"):                      # 12.44: si el razonamiento llega mezclado en el texto, no se lee en voz alta
        return J.motorlocal.clean_reply(J.openai_chat(cfg, messages, json_mode, tokens, image_path))
    if cfg["kind"] == "gemini":
        return J.gemini_chat(cfg, messages, json_mode, tokens, image_path)
    if cfg["kind"] == "anthropic":
        return J.anthropic_chat(cfg, messages, tokens, image_path)
    return J.openai_chat(cfg, messages, json_mode, tokens, image_path)


def _cloud_stream(cfg, messages, image_path=None):
    it = J._cloud_stream_go(cfg, messages, image_path)
    J.c73_ok(cfg)
    J.ia125_note(cfg)
    return it


def _cloud_stream_go(cfg, messages, image_path=None):
    if cfg.get("ai_provider") == "motor":
        J.motor_ensure()
    if cfg["kind"] == "gemini":
        return J.gemini_stream(cfg, messages, image_path)
    if cfg["kind"] == "anthropic":
        return J.anthropic_stream(cfg, messages, image_path)
    return J.openai_stream(cfg, messages, image_path)


def _current_model(cfg):
    return cfg["model"]


HEAVY_MIN_TOKENS = 2400
BACKUP_ORDER = ("gemini", "nvidia", "iteracompute")


def backup_cfg(cfg):
    """12.48: la IA de respaldo cuando la tuya se llena o se cae: otra gratis que tenga clave (o la que elegiste). → cfg o None."""
    want = str(J.settings.get("ai_backup_provider", "auto") or "off")
    if want == "off" or cfg.get("backup") or cfg.get("heavy") or J.net.get("offline"):
        return None
    for pid in (BACKUP_ORDER if want == "auto" else (want,)):
        if pid == cfg.get("ai_provider") or pid not in J.PROVIDERS:
            continue
        try:
            bc = J._ai_cfg({"ai_provider": pid})
        except Exception:
            continue
        if bc.get("key"):
            bc["backup"] = True
            return bc
    return None


HELIUM = "gemini-helium"
_heavy_off126 = {}


def heavy_pause(pid, kind):
    """La de trabajos pesados se llenó o falló: descansa ella sola, las demás siguen."""
    _heavy_off126[pid] = time.time() + {"quota": 1800, "server": 120, "net": 120, "model": 6 * 3600}.get(kind, 3600)


def heavy_free(pid):
    return time.time() >= _heavy_off126.get(pid, 0)


def vision_fina(cfg):
    """12.126: para revisar trabajos en foto, Gemini Helium (piensa más); si falla, el Gemini de siempre."""
    if (not cfg or cfg.get("ai_provider") != "gemini" or not cfg.get("key") or cfg.get("model") == HELIUM or J.settings.get("ai_heavy_provider") == "off" or
            not heavy_free("gemini")):
        return cfg
    return dict(cfg, model=HELIUM, heavy=True, fina=cfg)


def heavy_pick(max_tokens, cfg):
    """12.46: la IA para trabajos pesados (documentos, planes, investigaciones) que corren en segundo plano: Kimi en
    NVIDIA si tiene clave (o el proveedor elegido). Lo de todos los días sigue con tu IA rápida. → cfg o None."""
    want = str(J.settings.get("ai_heavy_provider", "auto") or "off")
    if want == "off" or not getattr(J._tl, "in_job", False) or getattr(J._tl, "no_heavy", False):
        return None
    if (max_tokens or 0) < HEAVY_MIN_TOKENS or J.net.get("offline"):
        return None
    if want == "auto":                                 # 12.48: Kimi en NVIDIA; si no hay su clave, Qwen3.8 en IteraCompute
        pid = next((p for p in (("nvidia",) if J.settings.get("ai_heavy_model") else ()) + ("gemini", "nvidia", "iteracompute") if J.settings.get(f"{p}_api_key") and heavy_free(p)), "nvidia")      # 12.126: Helium primero
    else:
        pid = want
    if not heavy_free(pid):
        return None
    hm = str(J.settings.get("ai_heavy_model") or "")
    if hm and not (want == pid or (want == "auto" and pid == "nvidia")):
        hm = ""                                        # 12.47: p. ej. Kimi aunque converses con Qwen
    if pid == "gemini" and not hm:
        hm = HELIUM
    if pid not in J.PROVIDERS or J.PROVIDERS[pid]["group"] != "cloud":
        return None
    if pid == cfg.get("ai_provider") and (not hm or hm == cfg.get("model")):
        return None
    try:
        hc = J._ai_cfg({"ai_provider": pid, f"{pid}_model": hm})
    except Exception:
        return None
    if not hc.get("key"):
        return None
    hc["heavy"] = True
    if not getattr(J._tl, "heavy_said", False):
        J._tl.heavy_said = True
        msg = f"Este trabajo lo preparo con {hc['label']} ({hc['model'].split('/')[-1]}): tarda un poco más, pero queda mejor."
        J.log_terminal(msg, "IA")
        try:
            J.notice_add(msg, "aviso", "IA")
        except Exception:
            pass
    return hc


def ai_chat(messages, json_mode=False, max_tokens=None):
    """Una pregunta a la IA. 12.155: escoge la que conviene para ese trabajo y, si no puede, sigue con otra."""
    return J.au155_chat(messages, json_mode, max_tokens)


def _ai_chat_una(messages, json_mode=False, max_tokens=None):
    J.en128_check()                                    # 12.128: si cancelaste esa tarea, no pregunta más
    messages = J.esc_messages(messages)                # 12.76: si se leyó algo de afuera, la regla del escudo
    orig = messages                                    # 12.126: si hay que repetir con otra IA, desde lo original (para devolver los nombres)
    cfg = J._ai_cfg()
    if not J._is_local_ai(cfg) and J.net_preflight():  # 12.20: se cayó el internet: cambia ya, sin esperar a la nube
        cfg = J._ai_cfg()
    fija = bool(getattr(J._tl, "forzada155", None))    # 12.155: ya se probó otra: esta es la que sigue
    cfg = cfg if fija else J.bat_cloud(cfg) or cfg     # 12.76: con batería, la IA de la nube en vez de la del PC
    hv = None if fija or J._is_local_ai(cfg) and cfg.get("offline") else J.heavy_pick(max_tokens, cfg)
    cp = None if hv or fija else J.code_pick(cfg, messages)    # 12.74: para programar, la mejor para código que tengas
    if hv or cp:
        cfg = hv or cp
    if cfg["kind"] == "ollama" and not cfg["model"]:
        raise J.AIError("No hay modelo seleccionado. Elige uno en Ajustes › Inteligencia artificial.", kind="config",
                      why="no hay modelo elegido. Elige uno en Ajustes, sección IA")
    mp = None
    J._tl.c73_names = cfg["kind"] != "ollama" and bool(J.privacy_names_in(json.dumps(messages, ensure_ascii=False)))
    if J._tl.c73_names:                                # 12.32: datos de estudiantes
        loc = J.privacy_local_cfg()
        if loc:
            cfg = loc                                  # elegiste que no salgan: la IA de tu equipo
        else:
            messages, mp = J.privacy_scrub(messages)   # salen como «Estudiante 1», «Estudiante 2»…
    if J._is_local_ai(cfg):
        messages = J.compacto155(messages, max_tokens)
    J.thinking += 1
    J.refresh_mode()
    try:
        if cfg["kind"] == "ollama":
            if J.ollama is None:
                raise J.AIError("Falta la librería 'ollama'.", kind="config")
            kwargs = {"format": "json"} if json_mode else {}
            # keep_alive mantiene el modelo cargado en RAM (no se recarga en cada orden);
            # num_predict limita la longitud -> responde/habla antes.
            opts = {"temperature": J.settings["ai_temperature"],
                    "num_predict": max_tokens or (120 if json_mode else 220)}
            opts = J.oll155_opts(messages, opts)       # 12.155: que quepan la pregunta y la respuesta
            J.pr122_guard(cfg)
            J.ollama_ensure(cfg["ollama_host"])
            try:
                r = J._ollama_chat(cfg, model=cfg["model"], messages=messages, options=opts, keep_alive=J._keep_alive(), **kwargs)
            except Exception as e:
                J.usage_add(cfg, messages, "", ok=False, kind="net")
                if type(e).__name__ == "EncargoCancelado":
                    raise
                raise J.oll155_error(e, cfg)           # 12.155: qué pasó de verdad (no está, no arrancó, le falta el modelo, la memoria)
            out = J.motorlocal.clean_reply(r["message"]["content"] or "")
            J.usage_add(cfg, messages, out)
            return out
        J._need_key(cfg)
        try:
            t0 = time.time()
            pide = lambda c: J._cloud_chat(c, messages, json_mode, max_tokens=max_tokens)      # noqa: E731
            corta = json_mode and (max_tokens or 1024) <= 1024       # 12.150: entender una orden; lo largo sí puede tardar
            out = J.carrera159(cfg, "orden", lambda: _sin_colgarse(cfg, pide, WAIT_ORDER), pide) if corta else J._with_fallback(cfg, pide)
            J.rapidez.ai_note("entender la orden" if json_mode and (max_tokens or 999) <= 300 else
                              "trabajo largo" if cfg.get("heavy") else "responder", cfg, time.time() - t0, messages)
            J.usage_add(cfg, messages, out)
            return J.privacy_restore(out, mp) if mp else out
        except J.AIError as e:
            J.usage_add(cfg, messages, "", ok=False, kind=e.kind)
            if cfg.get("code"):                        # 12.74: la de código no pudo: lo hace tu IA de siempre
                J.c73_mark(cfg, e.kind)
                J.log_terminal(f"{cfg['label']} no pudo con el código ({e.why if hasattr(e, 'why') else e}); lo hago con tu IA de siempre.", "IA")
                J._tl.no_code = True
                try:
                    return J._ai_chat_una(orig, json_mode, max_tokens)
                finally:
                    J._tl.no_code = False
            if cfg.get("heavy"):                       # 12.46: la de trabajos pesados falló o se llenó: lo hace tu IA de siempre
                if e.kind in ("quota", "balance", "server", "net", "key", "model"):
                    heavy_pause(cfg["ai_provider"], e.kind)
                    if e.kind != "net" and J.settings.get("ai_heavy_provider", "auto") == "auto" and J.heavy_pick(max_tokens, J._ai_cfg()):
                        J.log_terminal(f"{cfg['label']} no pudo ({e.why if hasattr(e, 'why') else e}); lo intento con otra IA para trabajos pesados.", "IA")
                        return J._ai_chat_una(orig, json_mode, max_tokens)
                J.log_terminal(f"{cfg['label']} no pudo ({e.why if hasattr(e, 'why') else e}); lo hago con tu IA de siempre.", "IA")
                J._tl.no_heavy = True
                try:
                    return J._ai_chat_una(orig, json_mode, max_tokens)
                finally:
                    J._tl.no_heavy = False
            # Se cayó el internet a mitad de la petición: se repite con la IA del equipo.
            if e.kind == "net" and not fija and J.net_recheck() and J._ai_cfg()["kind"] == "ollama":
                J.log_terminal("Sin internet: respondo con la IA de tu equipo.", "RED")
                return J._ai_chat_una(orig, json_mode, max_tokens)
            raise
    finally:
        J.thinking -= 1
        J.refresh_mode()


def ai_test(override=None):
    """Prueba REAL: lista modelos y además pide una respuesta corta. Así «conectado»
    significa que Jarvis podrá contestar, no solo que la clave abre la lista."""
    cfg = J._ai_cfg(override)
    models = J.ai_list_models(cfg)
    rec = J._recommend_model(cfg["ai_provider"], models) if models else ""
    model = cfg["model"] or rec
    if not model:
        return {"models": models, "recommended": rec, "test_ok": False,
                "test_msg": "No hay modelos disponibles."}
    msgs = [{"role": "user", "content": "Responde solo con la palabra: listo"}]
    J._tl.ia125_prueba = True                          # probar una IA en Ajustes no es usarla
    try:
        return J._ai_test_go(override, cfg, models, rec, model, msgs)
    finally:
        J._tl.ia125_prueba = False


def _ai_test_go(override, cfg, models, rec, model, msgs):
    t0 = time.time()
    try:
        if cfg["kind"] == "ollama":
            out = J.oll_client(cfg["ollama_host"], 60).chat(
                model=model, messages=msgs, options={"num_predict": 8})["message"]["content"]
        else:
            out = J._cloud_chat(dict(cfg, model=model), msgs)
        secs = time.time() - t0
        if override is None or cfg["ai_provider"] == J.settings.get("ai_provider"):
            J.set_state(ai="ok", ai_label=f"{cfg['label']} · {model}")    # 12.45: «Ahora responde» se pone al día ya
        slow = (f" Ojo: tardó {secs:.0f} s en una respuesta de una palabra; para conversar por voz puede sentirse lento."
                if secs > 12 else "")
        return {"models": models, "recommended": rec, "model": model, "test_ok": True,
                "test_msg": f"responde bien con «{model}» ({secs:.1f} s): «{out.strip()[:40]}».{slow}"}
    except Exception as e:
        why = getattr(e, "why", str(e))
        res = {"models": models, "recommended": rec, "model": model, "test_ok": False,
               "test_msg": f"la lista abre, pero «{model}» no responde: {why}."}
        if getattr(e, "kind", "") == "model":
            alt = J._recommend_model(cfg["ai_provider"], models, exclude=(model,))
            if alt:
                try:
                    J._cloud_chat(dict(cfg, model=alt), msgs)
                    res.update(suggest=alt, test_msg=res["test_msg"] + f" «{alt}» sí funciona: lo dejo elegido.")
                except Exception:
                    pass
        return res


def check_ai(verbose=False):
    """¿Hay una IA que responda? 12.155: en automático, si la que toca no contesta se mira la siguiente."""
    for _ in range(4 if J.au155_on() else 1):
        cfg, err = J._ai_cfg(), []
        if _check_una(cfg, verbose, err):
            return True
        if not err or not J.au155_otra(cfg, err[0]):
            break
    return False


def _check_una(cfg, verbose, err):
    label = cfg["label"]
    try:
        models = J.ai_list_models(cfg)
    except J.AIError as e:
        if e.code == 404 and cfg["kind"] != "ollama":   # el servicio no publica su lista
            J.set_state(ai="ok", ai_label=f"{label} · {cfg['model'] or 'auto'}")
            return True
        err.append(e)
        J.set_state(ai="error", ai_label=f"{label} · {J._SHORT_REASON.get(e.kind, 'sin conexión')}")
        if verbose:
            J.log_terminal(f"{label}: {e}", "AVISO")
        return False
    model = cfg["model"]
    present = bool(model) and any(m == model or m.startswith(model + ":") for m in models)
    if not present and cfg["kind"] != "ollama" and models:
        best = J._recommend_model(cfg["ai_provider"], models)
        if best and best != model:
            J._switch_model(cfg, best, "el elegido no está en tu cuenta" if model else "no había ninguno elegido")
            model, present = best, True
        elif cfg["ai_provider"] == "openrouter" and model:
            present = True                              # «openrouter/auto» no sale en la lista
    if present:
        J.set_state(ai="ok", ai_label=f"{label} · {model}")
    else:
        J.set_state(ai="warn", ai_label=f"{label} · falta modelo")
        if verbose:
            hint = f" Ejecuta: ollama pull {model}" if cfg["kind"] == "ollama" and model else ""
            J.log_terminal(f"El modelo '{model or '(ninguno)'}' no está disponible.{hint}", "AVISO")
    return present


def _ai_monitor():
    while True:
        time.sleep(60)
        J.check_ai()

# =============================================================================
# SIN INTERNET: Jarvis sigue funcionando solo. Si se cae la conexión, la IA pasa a
# Ollama (en tu equipo), la voz a Piper y la escucha a lo local. Cuando vuelve, regresa.
# =============================================================================
net = {"offline": False, "since": 0.0, "fails": 0, "local_model": "", "local_at": 0.0,
       "ok_at": 0.0, "watch": False, "proxy_only": False, "warm_at": 0.0}
_net_lock = threading.Lock()
NET_PROBES = (("1.1.1.1", 443), ("8.8.8.8", 53), ("208.67.222.222", 443))
NET_HTTP_PROBE = "http://www.msftconnecttest.com/connecttest.txt"   # la misma que usa Windows


def _tcp_any(timeout=1.5):
    """12.20: prueba las conexiones directas TODAS A LA VEZ. → True en cuanto una responde (decenas de milisegundos
    con internet); False cuando todas fallan (como mucho «timeout» segundos, no la suma de todas)."""
    ok, fin = threading.Event(), threading.Event()
    left = [len(J.NET_PROBES)]
    lock = threading.Lock()

    def go(host, port):
        try:
            with socket.create_connection((host, port), timeout=timeout):
                ok.set()
        except OSError:
            pass
        finally:
            with lock:
                left[0] -= 1
                if left[0] <= 0:
                    fin.set()
            if ok.is_set():
                fin.set()
    for host, port in J.NET_PROBES:
        threading.Thread(target=go, args=(host, port), daemon=True, name="sonda-red").start()
    fin.wait(timeout + 0.5)
    return ok.is_set()


def _internet_ok():
    """¿Hay internet? Primero conexiones directas (rápidas, en paralelo); si fallan, una petición web
    normal, que sí pasa por el proxy del colegio si lo hay."""
    if J._tcp_any(1.5):
        J.net.update(ok_at=time.time(), proxy_only=False)
        return True
    try:
        with urllib.request.urlopen(J.NET_HTTP_PROBE, timeout=3) as r:
            if r.status < 500:
                J.net.update(ok_at=time.time(), proxy_only=True)     # red con proxy: las directas nunca pasan
                return True
    except Exception:
        pass
    return False


def net_preflight():
    """12.20: justo antes de preguntarle a una IA de la nube. Si el internet se acaba de caer, lo nota en menos de un
    segundo y cambia YA a la IA de tu equipo, en vez de esperar a que la nube deje de responder (eso tardaba hasta
    minutos). → True si quedamos sin internet. Con internet cuesta unas decenas de milisegundos, y nada si se
    comprobó hace menos de 5 segundos."""
    if not J.net["watch"] or not J.settings["offline_auto"]:
        return False
    if J.net["offline"]:
        return True
    if J.net["proxy_only"] or time.time() - J.net["ok_at"] < 5:
        return False
    if J._tcp_any(0.8):
        J.net["ok_at"] = time.time()
        return False
    if J._internet_ok():                               # duda: comprobación completa (también por el proxy)
        return False
    J.net["fails"] = max(J.net["fails"], 1)            # dos comprobaciones seguidas fallaron: es real
    J._net_set(False)
    return J.net["offline"]


def local_warm(reason=""):
    """12.20: deja la IA de tu equipo cargada en memoria ANTES de que la necesites (al primer fallo de internet), para
    que la primera respuesta sin conexión no espere a que cargue el modelo. No bloquea."""
    if not J.settings["offline_auto"] or time.time() - J.net["warm_at"] < 120:
        return
    J.net["warm_at"] = time.time()

    def go():
        try:
            m = J.local_ai_model(refresh=True)
            if not m:
                return
            t0 = time.time()
            if m.startswith("motor:"):
                J.motor_ensure()
                J.motor_warmup()
            elif J.ollama is not None:
                cfg = J._ai_cfg({"ai_provider": "ollama"})
                J.ollama_ensure(cfg["ollama_host"])
                J._ollama_chat(cfg, model=m, messages=[{"role": "system", "content": J.system_static()}, {"role": "user", "content": "hola"}],
                               options={"num_predict": 1}, keep_alive="4h")
            J.log_terminal(f"IA de tu equipo lista en {time.time() - t0:.0f} s{(' (' + reason + ')') if reason else ''}.", "IA LOCAL")
        except Exception as e:
            J.log_terminal(f"No pude dejar lista la IA de tu equipo: {e}", "IA LOCAL")
    threading.Thread(target=go, daemon=True, name="ia-local-lista").start()


def _keep_alive():
    """Sin internet la IA local no se descarga de la memoria (es la única que hay)."""
    return "4h" if J.net["offline"] else "30m"


_think = {"ok": True, "no": set()}


def _no_think(model=""):
    """12.20: los modelos que «piensan en voz alta» (qwen3, deepseek-r1…) gastan casi todo el tiempo en eso antes de
    responder. Para un asistente de voz se apaga. No se manda si el Ollama instalado es viejo y no lo entiende, ni a
    los modelos que ya dijeron que no piensan."""
    return {"think": False} if J._think["ok"] and model not in J._think["no"] else {}


def _think_failed(e, model):
    """¿El fallo fue por pedir «sin pensar»? Lo anota para no volver a pedírselo a ese modelo."""
    if isinstance(e, TypeError):
        J._think["ok"] = False                         # librería vieja: no conoce «think»
        return True
    if "think" in str(e).lower():
        J._think["no"].add(model)
        return True
    return False


def _ollama_chat(cfg, timeout=180, **kw):
    """Una llamada a Ollama con el pensamiento apagado; si no se puede, la repite normal."""
    cli = J.oll_client(cfg["ollama_host"], timeout)
    if ((kw.get("options") or {}).get("num_predict") or 0) > 1200:
        kw["stream"] = True                            # 12.155: lo largo, por partes: un equipo lento no se queda a medias
        cli = J.oll_client(cfg["ollama_host"], 600)
    J.ia125_note(dict(cfg, model=kw.get("model") or cfg.get("model")))
    extra = J._no_think(kw.get("model", ""))
    if extra:
        try:
            r = J.oll155_junta(cli.chat(**kw, **extra), cfg)
            J.oll155_mide(cfg, r)
            return r
        except Exception as e:
            if not J._think_failed(e, kw.get("model", "")):
                raise
    r = J.oll155_junta(cli.chat(**kw), cfg)
    J.oll155_mide(cfg, r)
    return r


def local_ai_model(refresh=False):
    """Modelo de Ollama instalado en este equipo para usar sin internet ('' si no hay)."""
    if not refresh and time.time() - J.net["local_at"] < 120:
        return J.net["local_model"]
    if not refresh and J.net["local_model"] and J.net["local_at"]:
        J.net["local_at"] = time.time()                # 12.20: responde ya con la conocida y la revisa aparte
        threading.Thread(target=J.local_ai_model, args=(True,), daemon=True, name="ia-local-revisar").start()
        return J.net["local_model"]
    try:
        model = J.local_pick()                         # 12.19: la que escogiste (integrada u Ollama); Ollama se enciende solo
    except Exception:
        model = ""
    J.net.update(local_model=model, local_at=time.time())
    return model


def is_offline():
    return J.net["offline"] and J.settings["offline_auto"]


def _net_set(online):
    with J._net_lock:
        if online:
            J.net["fails"] = 0
            if not J.net["offline"]:
                return False
            mins = (time.time() - J.net["since"]) / 60
            J.net.update(offline=False)
            J.au155_volvio()
        else:
            J.net["fails"] += 1
            if not J.net["offline"] and J.net["fails"] == 1:
                J.local_warm("por si se cae el internet")     # 12.20: se adelanta
            if J.net["offline"] or J.net["fails"] < 2:    # 2 fallos seguidos: evita falsas alarmas
                return False
            J.net.update(offline=True, since=time.time())
    if online:
        J.log_terminal(f"Volvió el internet (estuvo caído {mins:.0f} min).", "RED")
        J.set_state(net="online")
        threading.Thread(target=J.check_ai, daemon=True).start()
        if J.settings["offline_auto"] and J.settings["ai_provider"] != "ollama":
            J.reply(f"Volvió el internet. Vuelvo a usar {J._ai_cfg()['label']}.", "RED")
        return True
    J.set_state(net="offline")
    J.log_terminal("Sin internet.", "RED")
    if not J.settings["offline_auto"]:
        return True
    m = J.net["local_model"] if time.time() - J.net["local_at"] < 30 else J.local_ai_model(refresh=True)
    J.net["warm_at"] = 0.0
    J.local_warm("sin internet")
    threading.Thread(target=J.check_ai, daemon=True).start()
    if J.settings["ai_provider"] == "ollama":
        msg = "Se cayó el internet. Sigo funcionando normal con la IA de tu equipo."
    elif m:
        msg = f"Se cayó el internet. Sigo funcionando sin conexión, con la IA de tu equipo ({J.local_label(m)})."
    else:
        msg = ("Se cayó el internet. Las órdenes del computador siguen funcionando, pero para "
               "responder preguntas necesito internet o una IA local con Ollama.")
    J.reply(msg, "RED")
    return True


def net_recheck():
    """Tras un error de red en una petición: comprueba ya. True si estamos sin internet."""
    if not J.settings["offline_auto"]:
        return False
    if J._internet_ok():
        J._net_set(True)
        return False
    J.net["fails"] = max(J.net["fails"], 1)               # el error de la petición cuenta como un fallo
    J._net_set(False)
    return J.net["offline"]


def _net_worker():
    """12.20: revisa cada 6 s (antes 20) y, al primer fallo, vuelve a comprobar a los 1,5 s: sin internet lo nota en
    unos 8 s como mucho (antes, hasta un minuto). Con internet cada revisión es una conexión de milisegundos."""
    J.net["watch"] = True
    while True:
        time.sleep(1.5 if (J.net["fails"] == 1 and not J.net["offline"]) else 6)
        try:
            J._net_set(J._internet_ok())
        except Exception as e:
            J.log_terminal(f"Comprobación de red: {e}", "AVISO")



def warm_ai():
    """Carga el modelo en memoria al arrancar para que la primera orden sea rápida."""
    cfg = J._ai_cfg()
    if cfg["kind"] != "ollama" or J.ollama is None or not cfg["model"]:
        return
    try:
        J._ollama_chat(cfg, timeout=120, model=cfg["model"],
                       messages=[{"role": "system", "content": J.system_static()}, {"role": "user", "content": "hola"}],
                       options={"num_predict": 1}, keep_alive="30m")
        J.log_terminal("Modelo de IA precargado y listo.", "SISTEMA")
    except Exception:
        pass


def ai_error_reply(e):
    """Frase hablada cuando la IA falla: dice el motivo real, no un genérico."""
    cfg = J._ai_cfg()
    why = getattr(e, "why", "") or "no respondió"
    if len(getattr(e, "probadas", ())) > 1:            # 12.155: probé varias y ninguna pudo
        return f"Ninguna IA pudo responder. {J.autoia.resumen(e.probadas)}."
    if getattr(e, "probadas", ()):
        return f"No pude usar {e.probadas[0][0]}: {why}."
    return f"No pude usar {cfg['label']}: {why}."


chat_history = []
MEMORY_PATH = os.path.join(J.CONFIG_DIR, "memoria.json")


def load_memory():
    try:
        with open(J.MEMORY_PATH, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            J.chat_history[:] = [m for m in data if isinstance(m, dict) and "role" in m and "content" in m][-40:]
    except (FileNotFoundError, ValueError, OSError):
        pass


def save_memory():
    if J.private_on():                                 # 12.52: en modo privado no se guarda la charla
        return
    try:
        os.makedirs(J.CONFIG_DIR, exist_ok=True)
        tmp = J.MEMORY_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(J.chat_history[-40:], f, ensure_ascii=False)
        os.replace(tmp, J.MEMORY_PATH)
    except OSError:
        pass


def clear_memory():
    J.chat_history.clear()
    try:
        os.remove(J.MEMORY_PATH)
    except OSError:
        pass


# Resumen de todo lo que Jarvis sabe hacer (para mostrarlo en Ajustes › Acerca de).
CAPABILITIES = [
    ("La app del celular (12.163)", ["¿hay copias del celular?", "¿tengo copia de seguridad del celular?"]),
    ("Conectar el celular (12.162)", ["conecta el celular", "no puedo conectar el celular"]),
    ("Chats separados (12.161)", ["abre un chat nuevo sobre el proyecto de ciencias", "mis chats", "abre el chat del proyecto de ciencias", "fija este chat", "no uses mi memoria en este chat"]),
    ("Mapa 3D (12.161)", ["abre el mapa 3D", "simula el viaje a Buga", "muéstrame la ruta a Palmira en 3D"]),
    ("Presentación animada (12.161)", ["hazme una presentación animada sobre el ciclo del agua para 7A", "hazme una presentación animada con este documento"]),
    ("Personalidades (12.161)", ["¿qué personalidades tienes?", "quiero hablar con Atenea", "vuelve a ser Jarvis"]),
    ("Errores de Windows (12.161)", ["revisa los errores de Windows", "¿por qué se apagó el computador?", "explícame el error 1"]),
    ("Varias cuentas de Google (12.161)", ["¿qué cuentas de Google tengo?", "agrega otra cuenta de Google", "usa la cuenta personal"]),
    ("Explicar en la pizarra (12.160)", ["explícame las fracciones en la pizarra", "explícales en la pizarra cómo se grafica una parábola", "usa la pizarra para explicar el ciclo del agua", "tengo una pregunta: ¿por qué el denominador no cambia?"]),
    ("Intérprete simultáneo (12.160)", ["sé mi intérprete al inglés", "sé mi intérprete entre español e inglés", "para el intérprete"]),
    ("¿Te lo recuerdo? (12.160)", ["sí, recuérdamelo", "recuérdamelo el día antes"]),
    ("Qué usar para cada trabajo (12.159)", ["¿qué IA me conviene para programar una página web?", "sugiéreme qué usar", "no me sugieras qué usar"]),
    ("Cristal (12.159)", ["pon el cristal más transparente", "pon el cristal menos transparente", "quita el fondo de escritorio del cristal", "muestra mi fondo de escritorio en las ventanas"]),
    ("Botones numerados (12.158)", ["numera los botones", "clic en el 2", "escribe hola en el 3", "quita los números"]),
    ("Enséñame dónde (12.158)", ["¿dónde está el botón de imprimir?", "enséñame dónde está guardar como", "guíame para poner bordes en Word"]),
    ("Permisos por programa (12.158)", ["nunca mires mi WhatsApp", "pídeme permiso en cada clic en Excel", "¿qué programas no puedes ver?", "ya puedes ver WhatsApp"]),
    ("Transcripciones más precisas (12.158)", ["aprende la palabra Quilichao", "¿cuáles son mis palabras para transcribir?", "transcríbelo solo en mi PC"]),
    ("¿Por qué está lento el internet? (12.158)", ["¿por qué está lento el internet?", "se cae mucho el wifi", "¿qué tan rápido es mi internet?"]),
    ("Investigar en YouTube (12.156)", ["busca en YouTube cómo explican las fracciones con material concreto", "compara videos sobre el ciclo del agua", "abre el mejor"]),
    ("Convocatorias para docentes (12.156)", ["busca convocatorias para mí", "¿qué becas hay para docentes?", "vigila convocatorias para mí", "prepara los papeles de la convocatoria 1"]),
    ("Mapa de lo que sé (12.156)", ["muéstrame el mapa de lo que sabes"]),
    ("Automatizaciones que se revisan solas (12.156)", ["revisa mis automatizaciones", "deja la automatización como estaba"]),
    ("Preguntar en el pódcast (12.156)", ["¿qué preguntaron en el pódcast?", "cierra las preguntas del pódcast", "abre las preguntas del pódcast"]),
    ("Callarme con un «shhh» (12.156)", ["cállate", "(mientras hablo) shhh"]),
    ("La IA se escoge sola (12.155)", ["elige tú la IA", "¿qué IA usas para cada cosa?", "¿qué IA tienen cupo?", "crea una página web de una panadería"]),
    ("Enséñame con tus palabras (12.154)", ["cuando te diga «me voy», apaga la música y bloquea el equipo", "no era eso, quería que abrieras Word", "¿qué no me entendiste?", "¿qué te he enseñado?"]),
    ("Repaso de cada noche (12.154)", ["haz tu repaso", "¿cómo amaneciste?"]),
    ("Autocompletar en cualquier programa (12.154)", ["activa el autocompletado", "no autocompletes en Chrome", "¿cómo funciona el autocompletado?"]),
    ("Lo que viste en la pantalla (12.154)", ["activa la memoria de pantalla", "¿dónde estaba la página de fracciones que abrí el martes?", "¿qué estaba viendo ayer a las 3?", "borra lo que viste hoy"]),
    ("Una sola bandeja (12.154)", ["abre mi bandeja", "¿quién me ha escrito hoy?", "lee los mensajes de WhatsApp"]),
    ("Automatizaciones que se ven (12.154)", ["cuando llegue un correo de la coordinadora, guárdalo, resúmelo y avísame al celular", "cuando se descargue un PDF, muévelo a la carpeta Talleres", "15 minutos antes de cada clase, abre la lista de asistencia", "abre mis automatizaciones"]),
    ("Encontrar el celular (12.154)", ["¿dónde está mi celular?", "(cuando suene) ya lo encontré", "abre el localizador"]),
    ("Videos .mp4 con Antigravity (12.153)", ["crea con Antigravity un video de 40 segundos sobre el ciclo del agua", "conviértelo en video", "pasa la animación a mp4"]),
    ("Ver lo último que hice (12.152)", ["muéstramelo", "quiero ver el video que hizo Antigravity", "muéstrame lo que hiciste", "¿dónde quedó el video?"]),
    ("Películas gratis con Agnes, Meta AI y Qwen (12.148)", ["haz la película gratis", "crea un cortometraje sobre el ciclo del agua para quinto con Agnes", "lleva la película a Meta AI", "lleva la película a Qwen", "(un clip suelto) hazme un video de 5 segundos con Agnes de un colibrí"]),
    ("Cortometrajes solos con Grok, de pago (12.147)", ["¿cuánto cuesta la película con Grok?", "haz la película con Grok", "crea un cortometraje sobre el ciclo del agua para quinto con Grok", "(mejor calidad) haz la película con Grok en calidad alta"]),
    ("Aplicaciones con Lovable (12.146)", ["crea en Lovable una aplicación para practicar fracciones", "abre Lovable", "repite la instrucción de Lovable"]),
    ("Cortometrajes solos con la API de Gemini, de pago (12.145)", ["¿cuánto cuesta la película con Gemini?", "haz la película con Gemini en 360p", "crea un cortometraje sobre el ciclo del agua para quinto con Gemini", "(una sola) repite la escena 3 con Gemini",
                                                                   "¿cuánto llevo gastado en videos?", "pon el tope de video en 5 dólares"]),
    ("Cortometrajes con Google Flow (12.144)", ["crea un cortometraje sobre el ciclo del agua para quinto con Flow", "lleva la película a Flow", "¿cuántos créditos cuesta la película?", "(mientras tanto) repite la escena 3", "(o) copia los personajes",
                                               "(para conectar tu proyecto) usa este proyecto de Flow y pega el enlace", "arma la película"]),
    ("Copiloto en vivo (12.143)", ["toma el control", "suelta el control", "(en la conversación en vivo) baja un poco y pulsa Nuevo"]),
    ("Tutoriales que se editan solos (12.143)", ["graba un tutorial de cómo subir notas", "termina el tutorial", "cancela el tutorial"]),
    ("Videos doblados al español (12.143)", ["dobla el video al español", "¿cómo va el doblaje?", "(o con nombre) dobla el video volcanes al español"]),
    ("Página interactiva de la clase (12.143)", ["hazme una página sobre las fracciones para 6A", "hazme una página con este documento para séptimo"]),
    ("Pódcast con ambiente (12.143)", ["haz un pódcast con ambiente sobre la Expedición Botánica para 8B", "haz una radionovela sobre la independencia"]),
    ("Mi PC en el celular (12.143)", ["activa mi PC en el celular", "quita mi PC del celular"]),
    ("Documentales con fotos reales (12.140)", ["hazme un documental de un minuto sobre la Expedición Botánica para 8B", "crea un documental sobre Simón Bolívar para proyectar, estilo pergamino", "haz un documental con mis fotos sobre la salida al río",
                                               "¿cómo va el documental?", "(cuando termine) cambia la foto de la toma 3 por una de José Celestino Mutis", "(o) genera con Antigravity la imagen de la toma 3", "haz un documental con imágenes de IA sobre los arrieros de Antioquia", "(o) quita la toma 4", "(o) pasa el documental a horizontal", "muestra el QR del documental"]),
    ("Gestos con la mano (12.139)", ["activa los gestos", "¿qué gestos entiendes?", "apaga los gestos"]),
    ("El candado te reconoce (12.139)", ["aprende mi cara", "bloquéate cuando no me veas", "no te bloquees más solo", "borra mi cara"]),
    ("Ventanas por su nombre (12.139)", ["pon Word a la izquierda y Chrome a la derecha", "minimiza Spotify", "pasa Excel al otro monitor", "cierra todo menos Word"]),
    ("Volumen de un solo programa (12.139)", ["baja el volumen de Spotify a 20", "silencia Chrome", "devuélvele el sonido a Chrome"]),
    ("Trabajar por su cuenta (12.138)", ["trabaja por tu cuenta", "¿qué me adelantaste?", "encárgate siempre de las reuniones con padres", "adelanta trabajo ahora", "(después) cambia el adelanto: más corto", "no trabajes por tu cuenta"]),
    ("Lo que aprende el superagente (12.138)", ["¿qué caminos aprendiste?", "(con el número) repite el camino 2 para 8B", "(con el número) cambia el camino 2: primero busca en mis archivos", "no aprendas de los encargos"]),
    ("Guía sobre tu pantalla (12.137)", ["guíame para insertar una tabla en Word", "(durante la guía) no lo veo", "para la guía"]),
    ("Encerrar y preguntar (12.137)", ["déjame encerrar algo", "(o Ctrl+Alt+A, encierra con el ratón y pregunta)"]),
    ("Mapas para la clase (12.137)", ["muéstrame en el mapa Perú, Chile y Bolivia", "mapa mudo de Colombia", "mapa de Colombia con Nariño y Cauca"]),
    ("Moléculas en 3D (12.137)", ["muéstrame la molécula del agua", "muéstrame la molécula de la cafeína"]),
    ("Recortar video y audio (12.137)", ["recorta el video del 1:20 al 3:05", "sácale el audio al video", "comprime el video", "saca una foto del video en el minuto 2"]),
    ("Posponer un aviso (12.137)", ["posponlo 10 minutos", "recuérdamelo mañana"]),
    ("Seguir un tema (12.137)", ["avísame cuando haya novedades sobre el concurso docente", "¿qué temas sigues?", "deja de seguir el concurso docente"]),
    ("Vuelos (12.137)", ["busca vuelos de Cali a Cartagena el 15 de enero"]),
    ("Calificar con tu criterio (12.136)", ["aprende a calificar como yo", "(después de una revisión) le pongo 3,5 porque no mostró el procedimiento", "¿por qué esa nota?", "¿qué tanto coincides conmigo?", "califica los trabajos de la carpeta Fracciones"]),
    ("Conexión con Antigravity (12.134)", ["conéctate con Antigravity", "ahora ponle sonido (después de un trabajo)", "deja que Antigravity use a Jarvis", "desconéctate de Antigravity"]),
    ("Antigravity de Google (12.133)", ["pídele a Antigravity que cree una imagen realista de un cóndor", "crea un juego de fracciones con Antigravity", "Antigravity, ponle más colores", "¿está listo Antigravity?", "agrega dos restas al último trabajo de Antigravity", "abre el último trabajo de Antigravity", "¿cuánto me queda de Antigravity?", "para Antigravity"]),
    ("Superagente (12.132)", ["busca tres talleres de fracciones, arma uno con lo mejor y guárdalo en Word", "superagente: compara estos dos documentos y haz un informe en PDF", "¿cómo va el superagente?", "superagente, mejor que sea para 9A", "para el superagente", "sigue el superagente"]),
    ("Programas para tus archivos (12.132)", ["une todos los Excel de la carpeta Notas en uno", "cambia el nombre a las fotos de Descargas por la fecha", "muéstrame el programa que hiciste"]),
    ("Buscar dentro de tus archivos (12.132)", ["¿en qué documento hablé de la salida al museo?", "autoriza la carpeta Colegio para buscar", "¿en qué carpetas buscas?", "borra el índice"]),
    ("Tus formas de trabajo (12.132)", ["mis talleres llevan primero el objetivo", "aprende cómo hago los quices: cinco preguntas y una de reto", "mis formas de trabajo", "vuelve a la forma anterior de los talleres"]),
    ("Subtítulos en vivo de tu clase (12.131)", ["pon subtítulos en vivo", "quita los subtítulos", "guarda el texto de la clase", "borra el texto de la clase"]),
    ("Quiz de lo que explicaste (12.131)", ["haz un quiz de esta clase", "haz un quiz de 5 preguntas de lo que acabo de explicar", "resume la clase"]),
    ("Ordenar Descargas (12.131)", ["ordena mis descargas", "ordena el escritorio", "devuelve los archivos"]),
    ("¿Por qué no me escuchas? (12.130)", ["¿por qué no me escuchas?", "¿me escuchas?"]),
    ("Solo tu voz (12.129)", ["aprende mi voz", "solo hazme caso a mí", "hazle caso a todos", "borra mi voz"]),
    ("¿Cómo le respondo? (12.129)", ["¿cómo le respondo?", "ayúdame a responder este mensaje: Profe, ¿por qué mi hijo perdió la materia?", "usa la 2", "hazlas más cortas"]),
    ("Dictar en cualquier programa (12.129)", ["(mantén Ctrl+Alt+D, habla y suelta)", "cuando dicte zeti escribe Zeti", "mi diccionario", "pega el último dictado"]),
    ("Comparar documentos (12.129)", ["compara estos dos documentos"]),
    ("Trámites aprendidos (12.129)", ["mis trámites de Windows", "repite el último trámite"]),
    ("Hábitos (12.129)", ["nuevo hábito: caminar 30 minutos de lunes a viernes", "ya caminé", "¿cómo van mis hábitos?"]),
    ("Varias tareas a la vez (12.128)", ["encárgate de preparar un quiz de fracciones para 8B, buscar un video de células y decirme el dólar", "¿cómo van las tareas?", "cambia la tarea 1: que sea para 9A", "cancela la tarea 2"]),
    ("Reuniones de Meet, Zoom o Teams (12.128)", ["graba la reunión", "graba la reunión solo en mi PC", "termina la grabación", "borra la grabación"]),
    ("Historietas para clase (12.128)", ["haz una historieta de 6 viñetas sobre fracciones para 7A", "haz una historieta sobre el ciclo del agua para que la dibujen los estudiantes",
                                         "cambia el texto de la viñeta 3: ¿Y si partimos en ocho?", "cambia el dibujo de la viñeta 2"]),
    ("Trámites en Windows (12.128)", ["abre el Excel de notas, copia la columna final y pégala en la planilla", "trámite en Windows: abre el Bloc de notas y escribe la lista de materiales", "para el trámite"]),
    ("Control del PC", ["abre Spotify", "cierra esto", "cambia a Excel", "minimiza todo", "pantalla completa", "¿qué ventanas hay?"]),
    ("Leer en voz alta", ["selecciona un texto y di: lee esto", "léeme la selección"]),
    ("Puntero que mira", ["pon el mouse sobre algo y di: ¿qué es esto?", "tradúceme esto", "hazme una gráfica con esta tabla",
                          "¿cuánto es esto en pesos?", "Ctrl+Alt+P y pregunta"]),
    ("Televisor y casa", ["conecta la tele", "abre Netflix en la tele", "pasar archivos", "¿quién está conectado a mi wifi?",
                          "¿cómo estuvo el internet este mes?", "cámbiame el fondo de pantalla"]),
    ("Audio y música", ["sube el volumen", "volumen al 30", "silencio", "pausa", "siguiente canción"]),
    ("Clase y presentaciones", ["siguiente diapositiva", "inicia la presentación", "activa el videobeam", "abre el taller de estadística"]),
    ("Dictado por voz", ["inicia el dictado", "modo matemáticas", "marca la casilla", "siguiente campo", "terminar dictado"]),
    ("Matemáticas", ["cuánto es el 15% de 240", "resuelve 2x+3=7", "deriva x al cuadrado", "factoriza x al cuadrado menos 4"]),
    ("Temporizadores", ["pon un temporizador de 15 minutos para el examen", "cuánto queda", "cancela el temporizador"]),
    ("Recordatorios y rutinas", ["recuérdame en 10 minutos sacar la ropa", "reporte matutino"]),
    ("Documentos", ["crear documento STEAM sobre energía solar", "numerología 15/08/1990"]),
    ("Web y búsquedas", ["busca recetas de arepas", "pon Despacito en YouTube", "abre youtube"]),
    ("Visión de pantalla", ["¿qué hay en la pantalla?", "describe la pantalla", "qué ves"]),
    ("Rutinas", ["modo clase", "fin de clase", "modo planeación", "¿qué rutinas tengo?",
                 "silencia las notificaciones", "activa las notificaciones",
                 "crea una rutina buenos días a las 7 de lunes a viernes que diga el clima y mis pendientes"]),
    ("Prueba completa", ["prueba completa", "revisa todo", "(en Telegram) /prueba"]),
    ("Salud de Jarvis (12.8)", ["abre el panel de salud", "¿cómo está tu salud?", "¿cuándo fue la última copia en la nube?",
                                "trae la copia de mi Drive", "dale visión a la IA local"]),
    ("Boletines del periodo (12.8)", ["haz los boletines de 7A", "boletín de Ana Gómez de 7A", "boletines de todos los cursos"]),
    ("Modos (12.9)", ["modo docente", "modo general", "modo automático", "¿estás en modo docente o general?"]),
    ("Disparadores (12.9)", ["cuando conecte el cargador, modo general", "cuando me conecte al wifi Colegio, modo docente",
                             "cuando abra Excel, silencia las notificaciones", "¿qué disparadores tengo?", "borra el disparador 1"]),
    ("Programas del PC (12.9)", ["instala VLC", "¿qué programas tienen actualización?", "actualiza todos mis programas", "desinstala Zoom"]),
    ("Mantenimiento del PC (12.9)", ["¿qué está poniendo lento el PC?", "cierra el que más consume", "limpia los temporales",
                                     "¿cuánto espacio tengo?", "¿qué programas arrancan con Windows?", "quita Spotify del inicio"]),
    ("Energía y conexiones (12.9)", ["plan de energía alto rendimiento", "activa el ahorro de batería", "apaga el bluetooth", "activa el wifi",
                                     "modo avión", "¿a qué wifi estoy conectado?", "conéctate al wifi Casa"]),
    ("Concentración (12.9)", ["modo concentración 25 minutos", "termina la concentración"]),
    ("Gastos y pagos (12.9)", ["gasté 20 mil en almuerzo", "¿cuánto he gastado este mes?", "recuérdame pagar el internet el 15 de cada mes",
                               "¿qué pagos tengo?", "ya pagué el internet"]),
    ("Listas (12.9)", ["agrega leche y pan a la lista del mercado", "¿qué hay en la lista del mercado?", "ya compré leche"]),
    ("Ventanas y pestañas (12.10)", ["cierra la pestaña del explorador", "cierra la pestaña de Chrome", "sube una carpeta", "nueva carpeta",
                                     "pon la ventana a la izquierda", "pasa la ventana al otro monitor", "nuevo escritorio virtual",
                                     "historial del portapapeles", "recorte de pantalla", "guarda el archivo",
                                     "activa el control por voz (tú manejas el mouse: «mostrar números», «clic en 5»)"]),
    ("Modo Código (12.11)", ["sube un .py o .html con el clip y pulsa «Revisar código»", "revisa este código: (y debajo el código)",
                             "explícame este código", "haz ejercicios con este código"]),
    ("Dólar y cripto (12.11)", ["¿a cómo está el dólar?", "precio del euro", "¿cuánto vale el bitcoin?", "¿cuánto son 50 dólares en pesos?",
                                "gasté 50 dólares en un curso"]),
    ("Navegador que estás usando (12.11)", ["abre YouTube en Brave", "busca recetas en Chrome", "(después de abrir Brave) abre Gmail"]),
    ("Recuperaciones (12.12)", ["¿quiénes deben recuperar?", "haz los planes de recuperación de 7A", "¿cómo van las recuperaciones?",
                                "Ana Gómez entregó la recuperación", "Ana Gómez sacó 3,5 en la recuperación"]),
    ("Calendario escolar (12.12)", ["¿cuándo es el próximo festivo?", "¿mañana hay clase?", "semana de receso del 6 al 10 de octubre",
                                    "entrega de notas a coordinación el 20 de noviembre", "¿qué hay en el calendario escolar?"]),
    ("En el salón con QR (12.12)", ["toma asistencia con QR", "cierra la asistencia", "modo examen 45 minutos", "termina el examen",
                                    "abre la coevaluación de 9A", "cierra la coevaluación", "abre el laboratorio de Python para 8A, el reto es: …",
                                    "¿cómo va el laboratorio?"]),
    ("Material (12.12)", ["haz un bingo de fracciones para 7A", "dominó de enteros", "parejas de potencias", "¿hay copia en las entregas de 8A?",
                          "¿qué tan difíciles son mis preguntas de fracciones?", "haz un examen equilibrado de fracciones de 10 preguntas"]),
    ("Casa inteligente (12.9)", ["enciende la luz de la sala", "apaga el ventilador", "luz del cuarto al 40 %"]),
    ("Avísame cuando termine", ["avísame cuando termine la descarga", "avísame cuando se cierre Zoom",
                                "avísame cuando termine de instalar", "¿qué estás vigilando?"]),
    ("Diario", ["¿qué hice ayer?", "¿qué hice hoy?", "resume mi semana", "borra mi diario"]),
    ("Habilidades", ["busca la fotosíntesis en wikipedia", "cómo se dice buenos días en inglés", "modo concentración",
                     "dame un dato curioso de los volcanes", "¿qué habilidades tengo?"]),
    ("Leer el tablero", ["lee lo que hay en el tablero", "pasa esta hoja a Word", "haz un quiz con lo que hay en el tablero"]),
    ("Conectores (MCP)", ["lo que ofrezcan los conectores que añadas en Ajustes › Conectores"]),
    ("Lo que sabe de ti", ["mi hermana se llama Ana", "me gusta el vallenato", "¿cómo se llama mi hermana?",
                           "¿qué sabes de mí?", "olvida que me gusta el vallenato"]),
    ("Calendario", ["¿qué tengo hoy?", "¿cuál es mi próxima clase?", "¿qué sigue?", "¿qué tengo esta semana?",
                    "actualiza el calendario"]),
    ("Memoria", ["recuerda que la reunión de padres es el jueves a las 3", "anota que debo comprar marcadores",
                 "¿qué tengo pendiente?", "¿qué tengo mañana?", "ya hice lo de los marcadores",
                 "borra la nota de la reunión", "¿cuándo era la reunión de padres?"]),
    ("Aula", ["escoge un estudiante", "¿quién pasa al tablero?", "haz grupos de 4", "haz parejas",
              "llama a lista", "falta Juan", "guarda la asistencia", "usa el curso 7A",
              "activa el semáforo de ruido", "abre el tablero"]),
    ("Revisar trabajos", ["revisa el taller de Juan (muéstralo a la cámara)",
                          "califica este examen en la pantalla", "corrige la tarea de Sofía"]),
    ("Material de clase (Word)", ["crea un quiz de 10 preguntas sobre fracciones para séptimo",
                                  "hazme un taller de ecuaciones para grado 8",
                                  "prepara una rúbrica para exposiciones orales",
                                  "haz un plan de clase sobre el ciclo del agua"]),
    ("Ayuda con tu pantalla", ["ayúdame con esto", "¿qué me sugieres?", "revisa lo que estoy haciendo",
                               "activa el copiloto", "copiloto cada 10 minutos", "desactiva el copiloto"]),
    ("Música (Spotify)", ["reproduce Despacito en Spotify", "pausa Spotify", "siguiente en Spotify"]),
    ("Presentaciones y Excel", ["haz una presentación de 8 diapositivas sobre el ciclo del agua para quinto",
                                "crea la planilla de notas de 7A con 4 notas",
                                "crea una tabla en Excel de los planetas con su distancia al sol"]),
    ("En vivo: ver", ["(en la conversación en vivo) mira esto", "mira mi pantalla y ayúdame", "deja de mirar"]),
    ("Clima y noticias", ["¿cómo está el clima?", "¿va a llover mañana?", "clima en Cali", "noticias", "noticias de educación"]),
    ("Buscar en internet", ["busca en internet qué pasó con la reforma educativa", "averigua cuándo es el día del maestro", "busca la biografía de Policarpa y resúmemela"]),
    ("Manejar el navegador", ["busca el ciclo del agua en una pestaña nueva", "cambia de pestaña", "busca la palabra fotosíntesis en la página", "baja la página", "ve atrás", "recarga la página"]),
    ("Desde el celular (Telegram)", ["escríbele a tu bot: ¿qué tengo hoy?", "abre la presentación", "recuérdame a las 3 llamar a la coordinadora"]),
    ("Sismos y correo", ["avísame de los sismos", "escríbele un correo a la coordinadora diciendo que mañana llego a las 7"]),
    ("Personal", ["llámame profe", "trabajo en el colegio San José", "apaga el pc a las 6", "Jarvis, descansa"]),
    ("Mensajería", ["manda un whatsapp a Juan que llego tarde", "manda un telegram diciendo reunión a las 3"]),
    ("Pantalla y archivos", ["toma una captura de pantalla", "busca el archivo informe", "brillo al 70"]),
    ("Modo sigilo", ["modo sigilo", "mostrar panel"]),
    ("Píldora del borde derecho (12.13)", ["escóndete a la derecha", "escóndete solo", "no te escondas"]),
    ("Sistema (piden confirmación)", ["bloquea el equipo", "apaga el equipo", "vacía la papelera", "actualízate"]),
    ("Inteligencia artificial", ["cualquier pregunta: ¿cuál es la capital de Francia?", "escríbeme un poema"]),
]


ROUTER_PROMPT = """

Además controlas este PC con Windows mediante estas acciones:
{skills}

Responde SIEMPRE con un único objeto JSON con este formato:
{{"accion": "nombre_de_la_accion o chat", "args": {{...}}, "respuesta": "texto"}}
- Si el usuario pide hacer algo en el PC que corresponde a una acción, pon su nombre en "accion" y sus datos en "args".
- Si es una pregunta o una conversación, usa "accion": "chat" y escribe tu respuesta en "respuesta".
- No inventes acciones que no estén en la lista.
- Interpreta la intención aunque no la digan como orden: «está muy oscuro aquí» → subir el brillo
  (brillo con nivel 80); «hay demasiada luz en la pantalla» → bajar el brillo; «esto suena muy duro» → bajar el
  volumen; «quiero escuchar algo alegre» → poner música alegre en YouTube; «no oigo nada» → subir el volumen.
- Si la frase es una pregunta o una conversación (no pide hacer nada), es "chat"."""


def _extract_json(text):
    text = honesto.latex_json(text)                    # 12.135: «\\frac» llegaba como «rac»
    return J.autoia.lee_json(text)                     # 12.157: tolera explicaciones y comas de más; si no hay, lo dice en español


def system_static():
    """12.7: la parte FIJA de las instrucciones va primero (igual en cada pregunta del día): así la IA local (y la de la
    nube) reusa lo ya leído y responde antes. Lo que cambia con cada orden va después."""
    return (J.settings["system_prompt"] + J.ACTION_RULE + J.AUTO_RULE + J.VOICE_RULE + J.MATH_RULE +
            (VIS.RULE if J.settings.get("visual_answers", True) else "") + J.mode_rule() + J.style_rule() +
            f" Hoy es {J.fecha_hablada(datetime.date.today())}.")


def _is_local_ai(cfg=None):
    cfg = cfg or J._ai_cfg()
    return cfg["kind"] == "ollama" or bool(cfg.get("spec", {}).get("local"))


def ask_ai(prompt, route=False):
    """Devuelve ('chat', respuesta) o ('skill', nombre, args)."""
    local = J._is_local_ai()
    lite = local and J.lite_on()                       # 12.75: modelo pequeño en tu PC: instrucciones cortas
    dynamic = J._notes_ctx() + J._user_ctx(prompt) + J.lessons_ctx() + J.fm132_ctx(prompt) + J.tutor_ctx() + J.study_ctx() + J.persona_ctx() + J.human_ctx(prompt)   # 9.4 y 12.56 (cómo suenas)
    if local:                                          # 12.7: en el equipo, menos texto que leer = respuesta más rápida
        dynamic = J.motorlocal.trim_context(dynamic, J.ligero.LITE_DYNAMIC if lite else 1500)
    system = (J.lite_static() if lite else J.system_static()) + dynamic + J.c71_facts(prompt) + J.bib_ctx(prompt)   # 12.71 · 12.76
    if route:
        # Seguridad: la IA solo ve acciones NO destructivas. Apagar, reiniciar, vaciar la
        # papelera, etc. nunca se activan por interpretación: solo con la orden directa exacta.
        # 7.5: solo las acciones y conectores que tienen que ver con la orden (por significado).
        system += J.lite_router(prompt) if lite else J.ROUTER_PROMPT.format(skills=J.router_catalog(prompt))
    fast = bool(getattr(J._tl, "fast_model", ""))
    if fast:
        system += J.cerebro.FAST_RULE                   # 12.1: si no está seguro, pasa la pregunta al modelo potente
    user_msg = {"role": "user", "content": prompt}
    keep = J.settings["history_turns"] * 2
    history = J.chat_history[-keep:] if keep else []
    if local:
        history = history[-(J.ligero.LITE_HISTORY if lite else 6):]   # 12.7: la IA local recuerda los últimos turnos (lee menos)
    try:
        raw = J.ai_chat([{"role": "system", "content": system}, *history, user_msg], json_mode=route)
    except J.AIError as e:
        J.log_terminal(f"Error de IA: {e}", "ERROR")
        threading.Thread(target=J.check_ai, daemon=True).start()
        return ("chat", J.ai_error_reply(e))

    answer = raw
    if route:
        try:
            data = J._extract_json(raw)
        except Exception:
            data = {"accion": "chat", "respuesta": raw}
        if not isinstance(data, dict):
            data = {"accion": "chat", "respuesta": str(data)}
        if "accion" not in data and "respuesta" not in data and VIS.FENCE.search(str(raw)):
            data = {"accion": "chat", "respuesta": str(raw).strip()}   # 12.81: respondió en texto con un dibujo
        action = str(data.get("accion") or "chat").strip()
        args = data.get("args") if isinstance(data.get("args"), dict) else {}
        if J.mcp_hub.find(action):
            J.chat_history.extend([user_msg, {"role": "assistant", "content": f"(usé el conector {action})"}])
            del J.chat_history[:-max(keep, 2)]
            J.save_memory()
            return ("mcp", action, args)
        sk = skills.REGISTRY.get(action)
        if sk and sk.dangerous:
            # Blindaje: nunca ejecutar acciones destructivas elegidas por la IA.
            J.log_terminal(f"IA propuso una acción peligrosa ({action}); la ignoro por seguridad.", "AVISO")
            sk = None
            action = "chat"
        if sk:
            J.chat_history.extend([user_msg, {"role": "assistant", "content": f"(ejecuté la acción {action})"}])
            del J.chat_history[:-max(keep, 2)]
            J.save_memory()
            return ("skill", action, args)
        answer = str(data.get("respuesta") or "").strip() or "No estoy seguro de cómo ayudarte con eso."
    answer = honesto.corregir(prompt, answer)          # 12.135: aquí nadie ejecutó nada: un «¡hecho!» sería mentira

    if fast and J.cerebro.escalated(answer):           # 12.1: el rápido no estaba seguro: responde el potente
        J.log_terminal("El modelo rápido pasó la pregunta al potente.", "IA")
        J._tl.fast_model = ""
        return ask_ai(prompt, route)
    J.chat_history.extend([user_msg, {"role": "assistant", "content": answer}])
    del J.chat_history[:-max(keep, 2)]
    J.save_memory()
    return ("chat", answer)


# Preguntas claras: se responden en streaming (Jarvis habla la 1ª frase mientras genera el resto).
QUESTION_RE = re.compile(
    r"\b(?:que|quien|quienes|cual|cuales|como|cuando|donde|por que|para que|cuanto|cuanta|cuantos|"
    r"explica|explicame|define|definicion|dime|cuentame|hablame|resume|resumen|traduce|significa|"
    r"sabes|conoces|describe|diferencia)\b")
_SENT_END = re.compile(r"[.!?…:](\s|$)")
_FIRST_CUT = re.compile(r"[,;](\s)")
_FIRST_CUT_CLOUD = 90          # 12.93: con la IA de internet, si la 1.ª frase pasa de esto sin punto, habla hasta la 1.ª coma


def _stream_chunks(cfg, msgs):
    """Fragmentos de texto del proveedor actual, a medida que se generan.
    La conexión se abre ya (así, si el modelo no existe, se cambia por otro antes de hablar)."""
    if cfg["kind"] != "ollama":
        J._need_key(cfg)
        t0 = time.time()
        abre = lambda c: _primera(J._cloud_stream(c, msgs))      # noqa: E731
        it = J.carrera159(cfg, "charla", lambda: _sin_colgarse(cfg, abre, WAIT_TALK), abre)      # 12.159: si se demora, contesta la que llegue primero

        def timed():                                   # 12.49: cuánto tardó en llegar la primera palabra
            first = True
            for ch in it:
                if first:
                    first = False
                    J.rapidez.ai_note("responder", cfg, time.time() - t0, msgs)
                    if J.ia125.get("id") == cfg.get("ai_provider"):
                        J.au155_mide(cfg, "charla", time.time() - t0)
                yield ch
        return timed()

    def oll():
        J.ollama_ensure(cfg["ollama_host"])
        J.ia125_note(cfg)
        cli = J.oll_client(cfg["ollama_host"], 180)
        kw = dict(model=cfg["model"], messages=msgs, stream=True, keep_alive=J._keep_alive(),
                  options={"temperature": J.settings["ai_temperature"], "num_predict": 240})
        extra = J._no_think(cfg["model"])              # 12.20: sin «pensar en voz alta»
        for attempt in ([extra, {}] if extra else [{}]):
            got = False
            try:
                for part in cli.chat(**kw, **attempt):
                    got = True
                    chunk = (part.get("message") or {}).get("content", "")
                    if chunk:
                        yield chunk
                return
            except Exception as e:
                if attempt and not got and J._think_failed(e, cfg["model"]):
                    continue                           # este modelo no admite apagarlo: se pide normal
                raise
    return J._skip_think(oll())


def _skip_think(chunks):
    """Si aun así el modelo escribe <think>…</think>, eso no se dice ni se muestra."""
    buf, inside, started = "", False, False
    for ch in chunks:
        if started and not inside:
            yield ch
            continue
        buf += ch
        if not started:
            head = buf.lstrip()
            if "<think>".startswith(head[:7]) and len(head) < 7:
                continue                               # aún no se sabe si empieza a pensar
            if head.startswith("<think>"):
                inside = True
                started = True
            else:
                started = True
                yield buf
                buf = ""
                continue
        if inside and "</think>" in buf:
            rest = buf.split("</think>", 1)[1].lstrip()
            inside = False
            buf = ""
            if rest:
                yield rest


def answer_question_streaming(prompt, dual=None, vuelta=0):
    """Responde una pregunta hablando por frases a medida que el modelo las genera.
    dual (12.107): (frases de Jarvis parecidas, una de cada habilidad). Entender y responder en una sola llamada: si la
    frase era una orden, la IA empieza con «ORDEN:»/«ACLARAR:» y se devuelve ese dict (sin decir nada). Si no, True."""
    J.mv_pulse("ia", prompt)                              # 12.88: el mapa en vivo
    J.src105_reset()                                      # 12.105: las fuentes de esta respuesta
    if J.settings.get("consejo_auto") and J.RZ104_hard(prompt) and not J._is_local_ai() and not J.privacy_names_in(prompt):
        J.cj104_answer(prompt)                         # 12.104: lo difícil, con el consejo de IA
        return True
    if J.settings.get("privacy_students", True) and J.privacy_names_in(prompt + " " + json.dumps(J.chat_history[-8:], ensure_ascii=False)):
        J.reply(J.ask_ai(prompt, route=False)[1])      # 12.32: con nombres de estudiantes, por la vía que los protege
        return True
    hit = J.rc_get(prompt)                             # 12.76: una pregunta de saber general que ya respondí hoy
    if hit:
        J.log_terminal("(respuesta guardada: al instante)", "RAPIDEZ")
        J.reply(hit)
        keep = J.settings["history_turns"] * 2
        J.chat_history.extend([{"role": "user", "content": prompt}, {"role": "assistant", "content": hit}])
        del J.chat_history[:-max(keep, 2)]
        J.save_memory()
        return True
    cfg = J._ai_cfg()
    if not J._is_local_ai(cfg) and J.net_preflight():  # 12.20: se cayó el internet: cambia ya a la IA de tu equipo
        cfg = J._ai_cfg()
    cfg = J.bat_cloud(cfg) or cfg                      # 12.76: con batería, la IA de la nube en vez de la del PC
    if cfg["kind"] == "ollama" and (J.ollama is None or not cfg["model"]):
        J.reply(J.ask_ai(prompt, route=False)[1])
        return True
    local = J._is_local_ai(cfg)
    dynamic = J.facts_ctx(prompt) + J._notes_ctx() + J._user_ctx(prompt) + J.lessons_ctx() + J.fm132_ctx(prompt) + J.tutor_ctx() + J.study_ctx() + J.persona_ctx() + J.human_ctx(prompt)   # 9.4 y 12.56 (cómo suenas)
    bib = J.bib_ctx(prompt)                            # 12.76: lo que dicen los documentos de tu biblioteca
    if bib:
        J.rc_skip()
    if local:
        # 12.20: en tu equipo, el mismo comienzo fijo que las demás órdenes (ya está leído: no se relee) y menos
        # contexto y menos turnos: cada palabra de más son décimas de segundo antes de la primera frase.
        lite = J.lite_on(cfg)                          # 12.75: modelo pequeño: instrucciones cortas y menos contexto
        system = (J.lite_static() + J.motorlocal.trim_context(dynamic, J.ligero.LITE_DYNAMIC) if lite else
                  J.system_static() + J.motorlocal.trim_context(dynamic, 1200))
    else:
        system = (J.settings["system_prompt"] + J.ACTION_RULE + J.AUTO_RULE + J.VOICE_RULE + J.style_rule()
                  + f" Hoy es {J.fecha_hablada(datetime.date.today())}." + dynamic)
    system += J.c71_facts(prompt) + bib                # 12.71: cuentas exactas (nunca se recortan) · 12.76: biblioteca
    if dual is not None:
        system += UNA.rule(*dual)                    # 12.107: si era una orden, que la marque (una llamada en vez de dos)
    user_msg = {"role": "user", "content": prompt}
    keep = J.settings["history_turns"] * 2
    history = J.chat_history[-keep:] if keep else []
    if local:
        history = history[-(J.ligero.LITE_HISTORY if J.lite_on(cfg) else 6):]
    if cfg.get("fast"):
        msgs_sys = system + J.cerebro.FAST_RULE        # 12.1: el rápido puede pasar la pregunta al potente
        msgs = [{"role": "system", "content": msgs_sys}, *history, user_msg]
    else:
        msgs = [{"role": "system", "content": system}, *history, user_msg]

    J.thinking += 1
    J.refresh_mode()
    ack = J.ack_start(prompt)                          # 12.1: cero silencio mientras llega la primera frase
    full, buf = "", ""
    escalate = False
    spoke = False
    fence = {}                                         # 12.81: desde un ``` (dibujo o código) no se lee en voz alta
    marked = False                                     # 12.107: la IA dijo que era una orden
    try:
        for chunk in J._stream_chunks(cfg, msgs):
            full += chunk
            buf += chunk
            if dual is not None and not spoke:
                if UNA.is_marked(full):
                    marked = True
                    continue                           # se lee hasta el final, sin decir nada
                if UNA.maybe_mark(full):
                    continue                           # va escribiendo «ORD…»: espera a verlo entero
            if cfg.get("fast"):
                head = full.strip().strip("*").upper()
                if head and J.cerebro.ESCALATE.startswith(head):
                    continue                           # va escribiendo «ESCALAR»: espera a verlo entero
                if J.cerebro.escalated(full):
                    escalate = True
                    break
            m = J._SENT_END.search(buf)
            if not m and not spoke and len(buf) > (60 if local else J._FIRST_CUT_CLOUD):
                m = J._FIRST_CUT.search(buf, 40)      # 12.20: la IA local va despacio: empieza a hablar en la primera coma
                #                                       12.93: y con la de internet también, si la primera frase es larga
            while m:                                  # habla cada frase completa al instante
                sent = buf[:m.end()].strip()
                buf = buf[m.end():]
                sent = VIS.speakable(sent, fence)
                if len(sent) > 1:
                    ack.done()
                    spoke = True
                    J.speak(J._clean_for_speech(sent))
                m = J._SENT_END.search(buf)
        if cfg.get("fast") and J.cerebro.escalated(full) and not marked:
            escalate = True
    except Exception as e:
        ack.done()
        J.log_terminal(f"Error de IA (streaming): {e}", "ERROR")
        if not full.strip() and not spoke and vuelta < 5 and type(e).__name__ != "EncargoCancelado" and J.au155_otra(cfg, e):
            return answer_question_streaming(prompt, dual, vuelta + 1)     # 12.155: aún no había dicho nada: responde otra IA
        if (not full.strip() and getattr(e, "kind", "") == "net" and cfg["kind"] != "ollama"
                and J.net_recheck() and J._ai_cfg()["kind"] == "ollama"):
            J.reply(J.ask_ai(prompt, route=False)[1])     # sin internet: responde la IA del equipo
            return True
        threading.Thread(target=J.check_ai, daemon=True).start()
        if full.strip() and not marked:               # ya había dicho parte: se queda ahí
            J.push_chat("jarvis", full.strip(), "JARVIS")
        else:
            J.reply(J.ai_error_reply(e))
        return True
    finally:
        J.thinking -= 1
        J.refresh_mode()

    if marked:
        d = UNA.parse_marked(full)
        if d:
            ack.done()
            J.log_terminal(f"(una sola llamada) era una orden: «{d.get('orden') or ' | '.join(d['opciones'])}»", "COMPRENSIÓN")
            return d
        buf = UNA.strip_mark(full)                   # marcada pero vacía: se dice lo que haya
        full = buf
    if escalate:
        ack.done()
        J.log_terminal("El modelo rápido pasó la pregunta al potente.", "IA")
        J._tl.fast_model = ""
        return answer_question_streaming(prompt, dual)
    ack.done()
    buf = VIS.speakable(buf, fence)
    if buf.strip():
        J.speak(J._clean_for_speech(buf))
    full = full.strip() or "No estoy seguro de cómo responder."
    J.log_terminal(full, "JARVIS")
    J.push_chat("jarvis", full + J.src105_line(), "JARVIS")     # 12.105: con las fuentes debajo (no se dicen)
    J.rc_put(prompt, full)                             # 12.76: si es de saber general, la próxima vez va al instante
    J.chat_history.extend([user_msg, {"role": "assistant", "content": full}])
    del J.chat_history[:-max(keep, 2)]
    J.save_memory()
    return True


__all__ = [
    'AIError',
    'CAPABILITIES',
    'GEMINI_BASE',
    'MEMORY_PATH',
    'NET_HTTP_PROBE',
    'NET_PROBES',
    'QUESTION_RE',
    'ROUTER_PROMPT',
    '_GEMINI_OPTIONAL',
    '_SENT_END',
    '_FIRST_CUT',
    '_FIRST_CUT_CLOUD', '_keep_alive', '_no_think', '_ollama_chat', '_skip_think', '_tcp_any', '_think', '_think_failed', 'local_warm', 'net_preflight',
    '_SHORT_REASON',
    '_ai_cfg',
    '_ai_monitor',
    '_anthropic_body',
    '_anthropic_headers',
    '_api_message',
    '_classify',
    '_cloud_chat',
    'skip_think',
    'heavy_pick',
    '_rejected',
    'backup_cfg',
    'BACKUP_ORDER',
        'HEAVY_MIN_TOKENS',
    '_cloud_stream',
    '_current_model',
    '_drop_path',
    '_ensure_model',
    '_extract_json',
    '_gemini_body',
    '_gemini_headers',
    '_gemini_text',
    '_host',
    '_http',
    '_http_json',
    '_internet_ok',
    '_model_name',
    '_need_key',
    '_net_lock',
    '_net_set',
    '_net_worker',
    '_oa_body',
    '_oa_headers',
    '_img_list', '_img_mime', '_img_small', '_is_local_ai', '_png_b64', 'system_static',
    '_post',
    '_recommend_model',
    '_sse_lines',
    '_stream_chunks',
    '_switch_model',
    '_version_key',
    'HELIUM', '_heavy_off126', 'heavy_pause', 'heavy_free', 'vision_fina', '_with_fallback', '_cloud_chat_go', '_cloud_stream_go', '_ai_test_go',
    '_alt', '_try_other_models',
    'ai_chat', '_ai_chat_una',
    'ai_error_reply',
    'ai_list_models',
    'ai_test',
    'answer_question_streaming',
    'anthropic_chat',
    'anthropic_stream',
    'ask_ai',
    'chat_history',
    'check_ai',
    'clear_memory',
    'gemini_chat',
    'gemini_stream',
    'is_offline',
    'load_memory',
    'local_ai_model',
    'net',
    'net_recheck',
    'openai_chat',
    'openai_stream',
    'save_memory',
    'warm_ai',
]
