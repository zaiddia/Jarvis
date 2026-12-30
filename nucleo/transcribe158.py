"""12.158: transcripciones con Gemini Transcribe 1 (separa hasta 8 voces y conoce tus palabras). Usa tu clave de Gemini. Si no puede, sigue
la forma de siempre. El audio se sube a tu espacio de Google y se borra al terminar. En el nivel gratis Google puede usar lo que se le manda para
mejorar sus productos: lo de estudiantes, «solo en mi PC». La lógica está en transcribe1.py. Los nombres globales se usan como J.<nombre>.
"""
import json
import os
import re
import shutil
import tempfile
import time
import urllib.error
import urllib.request

import transcribe1 as T1
from nucleo import J

t1158 = {"modelo": "", "sin": 0.0, "abre": None, "solo_voces": False}
_T1_O158 = "TRANSCRIPCIÓN"


def _t1_red158(cfg, method, url, data=None, cab=None, timeout=120):
    """→ (cabeceras, cuerpo)"""
    J.en128_check()
    try:
        J.env_note(method, url, None)
    except Exception:                                        # noqa: BLE001
        pass
    req = urllib.request.Request(url, data=data, method=method, headers={"User-Agent": f"Jarvis/{J.VERSION}", **J._gemini_headers(cfg), **(cab or {})})
    try:
        with (t1158["abre"] or urllib.request.urlopen)(req, timeout=timeout) as r:
            return r.headers, r.read()
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        kind, why, msg = J._classify(e.code, body)
        raise J.AIError(f"{why}. (HTTP {e.code}: {msg})", code=e.code, raw=body[:800], kind=kind, why=why) from e
    except OSError as e:
        raise J.AIError("Se cortó la conexión con Google.", kind="net", why="se cortó la conexión con Google") from e


def _t1_sube158(cfg, path):
    """→ (uri, nombre)"""
    with open(path, "rb") as f:
        raw = f.read()
    raiz = J.GEMINI_BASE.replace("/v1beta", "/upload/v1beta")
    h, _b = _t1_red158(cfg, "POST", f"{raiz}/files", json.dumps({"file": {"display_name": "jarvis"}}).encode(),
                       {"Content-Type": "application/json", "X-Goog-Upload-Protocol": "resumable", "X-Goog-Upload-Command": "start",
                        "X-Goog-Upload-Header-Content-Length": str(len(raw)), "X-Goog-Upload-Header-Content-Type": "audio/mp3"})
    url = h.get("X-Goog-Upload-URL") or ""
    if not url.startswith("https://generativelanguage.googleapis.com/"):
        raise J.AIError("Google no dio dónde subir el audio.", why="Google no dio dónde subir el audio")
    _h, b = _t1_red158(cfg, "POST", url, raw, {"X-Goog-Upload-Offset": "0", "X-Goog-Upload-Command": "upload, finalize"}, timeout=300)
    fi = json.loads(b)["file"]
    for _ in range(20):
        if fi.get("state") != "PROCESSING":
            break
        time.sleep(1.5)
        fi = json.loads(_t1_red158(cfg, "GET", f"{J.GEMINI_BASE}/{fi['name']}")[1])
    return fi["uri"], fi["name"]


def _t1_pide158(cfg, uri, palabras):
    """Prueba el modelo de hoy y, si esa clave no lo tiene, el anterior. Si no admite voces y vocabulario juntos, se queda con las voces."""
    ult = None
    for m in ([t1158["modelo"]] if t1158["modelo"] else T1.MODELOS):
        for ps in ([[]] if t1158["solo_voces"] or not palabras else [palabras, []]):
            try:
                _h, b = _t1_red158(cfg, "POST", f"{J.GEMINI_BASE}/interactions", json.dumps(T1.cuerpo(m, uri, ps)).encode(), {"Content-Type": "application/json"}, timeout=600)
                t1158["modelo"] = m
                if palabras and not ps:
                    t1158["solo_voces"] = True
                return T1.lee(json.loads(b))
            except J.AIError as e:
                ult = e
                if e.code == 404 or e.code == 400 and re.search(r"model.{0,40}(?:not found|not supported|does not exist|invalid)", e.raw or "", re.I):
                    break                                    # ese modelo no: el siguiente
                if e.code != 400:
                    raise
    t1158["modelo"] = ""
    raise ult


def tr158_todo(it, progress=None):
    """→ (texto, cómo, minutos) o None para seguir con la forma de siempre."""
    if not J.settings.get("tr_precisa", True) or it.get("local") or getattr(J._tl, "tr_local", False) or J.is_offline() or time.time() < t1158["sin"]:
        return None
    cfg = J._gemini_for_stt()
    if not cfg:
        return None
    tmp = tempfile.mkdtemp(prefix="jarvis_t1_")
    try:
        parts = J.media_chunks(it["ruta"], tmp, T1.TROZO)
        out = []
        for n, p in enumerate(parts, 1):
            if progress:
                progress(n, len(parts))
            nombre = ""
            try:
                uri, nombre = _t1_sube158(cfg, p)
                txt = _t1_pide158(cfg, uri, T1.vocab(J.settings.get("tr_vocab", "")))
            finally:
                if nombre:
                    try:
                        _t1_red158(cfg, "DELETE", f"{J.GEMINI_BASE}/{nombre}", timeout=20)
                    except Exception as e:                   # noqa: BLE001  (Google lo borra solo a las 48 horas)
                        J.note_error(_T1_O158, e)
            if txt.strip():
                out.append((f"[Desde el minuto {(n - 1) * T1.TROZO // 60} las personas se numeran de nuevo]\n" if n > 1 and "Persona 2:" in txt else "") + txt.strip())
        if not out:
            return None                                      # sin voz, o no la oyó: que lo intente la otra forma
        return "\n\n".join(out), "Gemini Transcribe", max(1, round(sum(os.path.getsize(p) for p in parts) / 4000 / 60))
    except J.AIError as e:
        if e.code in (403, 404, 429):
            t1158["sin"] = time.time() + 1800                # sin permiso, sin modelo o sin cupo: media hora con la forma de siempre
        J.log_terminal(f"Gemini Transcribe no pudo ({e.why or e}); sigo con la forma de siempre.", _T1_O158)
        return None
    except (ValueError, KeyError, TypeError) as e:
        J.log_terminal(f"Gemini Transcribe no pudo ({str(e)[:120]}); sigo con la forma de siempre.", _T1_O158)
        return None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def transcribe158_voice(text, t):
    o = T1.orden(text)
    if not o:
        return False
    ps = T1.vocab(J.settings.get("tr_vocab", ""))
    if o[0] == "lista":
        J.reply(f"Tus palabras para transcribir: {', '.join(ps)}." if ps else "No tienes palabras guardadas. Di «aprende la palabra Quilichao» y la tendré en cuenta al transcribir.", _T1_O158)
        return True
    if o[0] == "quita":
        q = [p for p in ps if T1.MN.norm(p) != T1.MN.norm(o[1])]
        if len(q) == len(ps):
            J.reply(f"«{o[1]}» no estaba entre tus palabras.", _T1_O158)
            return True
        J.apply_settings({"tr_vocab": ", ".join(q)})
        J.reply(f"Quité «{o[1]}» de tus palabras.", _T1_O158)
        return True
    J.apply_settings({"tr_vocab": ", ".join(T1.vocab(", ".join([*ps, *o[1]])))})
    J.reply(f"Aprendí {', '.join(f'«{p}»' for p in o[1])} para las transcripciones.", _T1_O158)
    return True


__all__ = ["t1158", "tr158_todo", "transcribe158_voice"]
