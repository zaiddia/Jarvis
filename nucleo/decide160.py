"""12.160: cuando ninguna regla reconoce lo que dijiste, un modelo que solo decide (Gemini Decision, gratis con tu clave de Gemini) dice en un instante
a cuál de las habilidades se parece. Si es una orden fija, se hace; si lleva datos (horas, nombres, montos), la IA la escribe mirando solo esas pocas
en vez de cientos. No recibe nombres de estudiantes ni se usa en modo privado. Los nombres globales se usan como J.<nombre>."""
import json
import re
import time
import urllib.request

from nucleo import J

MODELO160 = "gemini-decision-2"
NINGUNA160 = "ninguna"
de160 = {"sin": 0.0, "n": 0, "directas": 0, "ms": 0, "abre": None}


def de160_cuerpo(texto, frases):
    cr = {f"o{i}": f[:160] for i, f in enumerate(frases)}
    cr[NINGUNA160] = "Ninguna: es una pregunta de saber, una opinión, una charla o algo que esas frases no cubren."
    return {"model": MODELO160, "input": f"La persona le dijo a su asistente de voz: «{texto[:400]}»",
            "questions": {"orden": {"type": "choice", "instructions": "¿A cuál de estas órdenes del asistente equivale lo que pidió la persona, aunque use otras palabras u otros datos?", "criteria": cr}}}


def de160_lee(r, frases):
    """→ [(frase o "", probabilidad)] de mayor a menor."""
    a = ((r or {}).get("answers") or {}).get("orden") or {}
    p = a.get("probabilities") or ({a["choice"]: a.get("confidence", 0)} if a.get("choice") else {})
    out = []
    for k, v in p.items():
        if k == NINGUNA160:
            out.append(("", float(v)))
        elif re.fullmatch(r"o\d+", k) and int(k[1:]) < len(frases):
            out.append((frases[int(k[1:])], float(v)))
    return sorted(out, key=lambda x: -x[1])


def _de_pide160(cuerpo, key):
    req = urllib.request.Request(f"{J.GEMINI_BASE}/decisions", data=json.dumps(cuerpo, ensure_ascii=False).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "x-goog-api-key": key, "User-Agent": f"Jarvis/{J.VERSION}"})
    with (de160["abre"] or urllib.request.urlopen)(req, timeout=2.5) as r:
        return json.loads(r.read())


def de160_mira(text):
    """→ [(frase, prob)] o [] si no se puede usar ahora."""
    if not J.settings.get("nl_decide", True) or time.time() < de160["sin"] or J.is_offline():
        return []
    try:
        cfg = J._gemini_for_stt()
        if not cfg or not str(cfg.get("key") or "") or J._is_local_ai() or J.privacy_names_in(text):
            return []
        near, rest = J.nl_catalog(text)
        fr = list(dict.fromkeys([*near, *rest]))[:240]
        t0 = time.time()
        J.env_note("POST", f"{J.GEMINI_BASE}/decisions", None)
        r = de160_lee(_de_pide160(de160_cuerpo(text, fr), cfg["key"]), fr)
        de160.update(n=de160["n"] + 1, ms=round((time.time() - t0) * 1000))
        return r
    except Exception as e:                                  # noqa: BLE001  (sin cupo, sin permiso, lento: se sigue como antes)
        de160["sin"] = time.time() + (3600 if getattr(e, "code", 0) in (400, 403, 404) else 600)
        J.log_terminal(f"El decisor de Gemini no contestó ({str(e)[:80]}); sigo entendiendo como antes.", "COMPRENSIÓN")
        return []


def de160_fija(frase, text):
    """¿Se puede hacer tal cual? Solo órdenes del equipo sin datos que cambiar, y que no borren, envíen ni apaguen nada."""
    return frase in J.ASSISTANT_ORDERS and not re.search(r"[<\d]", frase) and not re.search(r"\d", text) and not J._RISKY160.search(J.normalize(frase))


def de160_dict(text, t):
    """Lo que entendió, con la forma de siempre ({"tipo", "orden", …}), o None para seguir como antes."""
    r = de160_mira(text)
    if not r or not r[0][0] or r[0][1] < 0.5:
        return None
    f, p = r[0]
    if p >= 0.9 and de160_fija(f, text):
        de160["directas"] += 1
        return {"tipo": "orden", "orden": J.normalize(f), "opciones": [], "seguro": True}
    pocas = [x for x, _p in r if x][:8]
    old = getattr(J._tl, "fast_model", "")
    J._tl.fast_model = J.fast_model()
    try:
        d = J.nl_parse(J.ai_chat([{"role": "user", "content": J.nl_prompt(text, pocas)}], json_mode=True, max_tokens=220))
    except Exception:                                       # noqa: BLE001
        return None
    finally:
        J._tl.fast_model = old
    return d if d["tipo"] in ("orden", "aclarar") else None


_RISKY160 = re.compile(r"\b(?:borra|elimina|vacia|limpia|apaga|reinicia|desinstala|formatea|cierra|envia|manda|publica|paga|cancela|bloquea|suspende|transfiere|desconecta|desactiva|restaura|quita|instala|actualiza)")

__all__ = ["de160", "de160_cuerpo", "de160_lee", "de160_mira", "de160_fija", "de160_dict", "_RISKY160"]
