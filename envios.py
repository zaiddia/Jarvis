"""12.76: el registro de lo que Jarvis manda a internet. Lógica pura.

Se anota CADA envío a un servicio en la nube: a cuál, a qué hora, cuánto texto, para qué (IA, imagen, video…) y si
se quitaron nombres de estudiantes. No se guarda el contenido: solo los datos del envío.
"""
import collections
import datetime
import re

SERVICES = [
    (r"generativelanguage\.googleapis|aiplatform\.googleapis", "Gemini (Google)"),
    (r"api\.openai\.com", "ChatGPT (OpenAI)"), (r"api\.anthropic\.com", "Claude (Anthropic)"),
    (r"integrate\.api\.nvidia|ai\.api\.nvidia", "NVIDIA"), (r"api\.deepseek", "DeepSeek"), (r"api\.moonshot", "Kimi"),
    (r"api\.mistral", "Mistral"), (r"api\.groq", "Groq"), (r"openrouter\.ai", "OpenRouter"), (r"api\.x\.ai|\.grok\.com|vidgen\.x\.ai", "Grok (xAI)"),
    (r"api\.z\.ai|bigmodel\.cn", "Z.ai (GLM)"), (r"sensenova", "SenseNova"), (r"iteracompute", "IteraCompute"), (r"onerouter\.pro|infron\.ai", "Infron"), (r"inferway\.ai", "Inferway"), (r"agnes-ai\.com", "Agnes AI"),
    (r"api\.fish\.audio", "Fish Audio (voz)"), (r"api\.telegram\.org", "Telegram"), (r"googleapis\.com", "Google"),
    (r"arasaac", "ARASAAC"), (r"huggingface", "Hugging Face (descargas)"), (r"github", "GitHub (descargas)"),
]
_LOCAL = re.compile(r"^(?:localhost|127\.|0\.0\.0\.0|\[?::1\]?|10\.|192\.168\.|172\.(?:1[6-9]|2\d|3[01])\.)")


def host_of(url):
    m = re.match(r"^[a-z]+://([^/:?#]+)", str(url or ""), re.I)
    return (m.group(1) if m else "").lower()


def is_local(host):
    return bool(_LOCAL.match(str(host or "")))


def service_of(host):
    for rx, name in SERVICES:
        if re.search(rx, host or ""):
            return name
    return host or "desconocido"


def purpose_of(url, payload_keys=()):
    u = str(url or "").lower()
    if re.search(r"genai/|images?/|imagen|flux|text2image|/image", u):
        return "imagen"
    if re.search(r"video|cosmos", u):
        return "video"
    if re.search(r"tts|speech|audio", u):
        return "voz"
    if re.search(r"chat/completions|generatecontent|messages|responses|streamgeneratecontent", u):
        return "IA"
    return "otro"


def summary(records, day=None):
    """Resumen hablado de un día. records: [{"t": iso, "servicio", "chars", "nombres", "para"}]."""
    day = day or datetime.date.today().isoformat()
    rs = [r for r in records if str(r.get("t", "")).startswith(day)]
    if not rs:
        return "Hoy no he mandado nada a internet." if day == datetime.date.today().isoformat() else f"Ese día ({day}) no mandé nada a internet."
    by = collections.Counter(r["servicio"] for r in rs)
    chars = sum(int(r.get("chars") or 0) for r in rs)
    names = sum(1 for r in rs if r.get("nombres"))
    top = ", ".join(f"{s} {n} {'vez' if n == 1 else 'veces'}" for s, n in by.most_common(5))
    msg = (f"Hoy mandé {len(rs)} {'petición' if len(rs) == 1 else 'peticiones'} a internet: {top}. "
           f"En total unos {chars:,} caracteres de texto".replace(",", ".") + ".")
    if names:
        msg += f" En {names} quité los nombres de estudiantes antes de enviar."
    return msg + " Solo guardo a quién, cuándo y cuánto: nunca el contenido. El detalle está en «abre el registro de envíos»."


__all__ = ["SERVICES", "host_of", "is_local", "service_of", "purpose_of", "summary"]
