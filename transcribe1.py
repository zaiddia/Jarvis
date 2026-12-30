"""12.158 (lógica pura): Gemini Transcribe 1: lo que se le pide, y cómo se vuelve texto con «Persona 1:», «Persona 2:»…"""
import re

import manos as MN

MODELOS = ("gemini-transcribe-1", "gemini-3.5-transcribe")     # el de hoy y el anterior, que todavía figura en parte de la documentación
TROZO = 14 * 60                                                 # separa voces en audios de hasta 15 minutos
MAX_VOCAB = 100


def vocab(txt):
    out = []
    for x in re.split(r"[,;\n]", str(txt or "")):
        x = x.strip()[:60]
        if len(x) > 1 and MN.norm(x) not in [MN.norm(o) for o in out]:
            out.append(x)
    return out[:MAX_VOCAB]


def cuerpo(modelo, uri, palabras=(), voces=True):
    tc = {"mode": {"type": "verbatim", **({"diarization_mode": "speaker"} if voces else {})}}
    if palabras:
        tc["custom_vocabulary"] = list(palabras)
    return {"model": modelo, "input": [{"type": "audio", "uri": uri, "mime_type": "audio/mp3"}], "generation_config": {"transcription_config": tc}}


def lee(r):
    """Respuesta → texto; con varias voces, un renglón por intervención."""
    if not isinstance(r, dict) or str(r.get("status") or "completed").lower() not in ("completed", "done", "succeeded"):
        raise ValueError("la transcripción no terminó")
    partes = [c for s in (r.get("steps") or r.get("outputs") or []) if isinstance(s, dict) for c in (s.get("content") if isinstance(s.get("content"), list) else [s])
              if isinstance(c, dict) and c.get("type") == "text"]
    texto = str(r.get("output_text") or "").strip() or " ".join(str(c.get("text") or "").strip() for c in partes).strip()
    ws = [a for c in partes for a in (c.get("annotations") or []) if isinstance(a, dict) and a.get("type") == "word_info" and str(a.get("text") or "").strip()]
    if not ws or len({a.get("speaker") for a in ws if a.get("speaker")}) < 2:
        return texto or " ".join(str(a["text"]).strip() for a in ws)
    tok = texto.split()
    pal = tok if len(tok) == len(ws) else [str(a["text"]).strip() for a in ws]      # el texto trae la puntuación; las palabras sueltas, no siempre
    nombre, lineas, quien = {}, [], None
    for a, p in zip(ws, pal):
        k = a.get("speaker") or quien
        if k != quien or not lineas:
            nombre.setdefault(k, len(nombre) + 1)
            lineas.append(f"Persona {nombre[k]}: {p}")
            quien = k
        else:
            lineas[-1] += " " + p
    return "\n".join(lineas)


_J = r"^(?:jarvis )?(?:por favor )?"
_APRENDE = re.compile(r"^\s*(?:jarvis[, ]+)?(?:aprende|agrega|a[ñn]ade)\s+(?:la palabra|las palabras|el nombre|los nombres|el t[eé]rmino)\s+(.+?)(?:\s+(?:a|en|para)\s+(?:mis palabras|mi vocabulario|(?:las )?transcripciones|transcribir))?\s*[.!]?\s*$", re.I)
_APRENDE2 = re.compile(r"^\s*(?:jarvis[, ]+)?(?:agrega|a[ñn]ade|pon|guarda)\s+(.+?)\s+(?:a|en)\s+(?:mis palabras|mi vocabulario|el vocabulario)\s*[.!]?\s*$", re.I)
_CUALES = re.compile(_J + r"(?:cuales son |que hay en |muestrame |dime )?(?:mis palabras(?: (?:de|para) transcribir| aprendidas)|mi vocabulario)$")
_OLVIDA = re.compile(r"^\s*(?:jarvis[, ]+)?(?:quita|borra|olvida)\s+(?:la palabra\s+)?(.+?)\s+(?:de\s+)(?:mis palabras|mi vocabulario|el vocabulario)\s*[.!]?\s*$", re.I)


def orden(texto):
    """→ ("pon", [palabras]) · ("quita", palabra) · ("lista",) · None"""
    if _CUALES.match(MN.norm(texto)):
        return ("lista",)
    m = _OLVIDA.match(texto)
    if m:
        return "quita", m.group(1).strip(" «»\"")
    m = _APRENDE2.match(texto) or _APRENDE.match(texto)
    if m:
        ps = [p.strip(" «»\".") for p in re.split(r"\s*,\s*|\s+y\s+", m.group(1)) if p.strip(" «»\".")]
        return ("pon", ps) if ps and all(len(p.split()) <= 5 and not re.search(r"^(?:de|del) |\b(?:es|lista|se llama)\b", p, re.I) for p in ps) else None
    return None


__all__ = ["MODELOS", "TROZO", "vocab", "cuerpo", "lee", "orden"]
