"""12.75: el modo ligero para la IA de tu PC. Lógica pura.

Un modelo pequeño (de 0,8 a 9 mil millones de parámetros) en un portátil sin tarjeta gráfica tarda en LEER: cada
instrucción de más son segundos antes de la primera palabra, y un modelo pequeño además se confunde con demasiadas
reglas. En modo ligero recibe instrucciones cortas, solo las acciones que tienen que ver con la orden y menos historial.
"""
import re
import unicodedata

LITE_HISTORY = 4          # mensajes de la conversación (2 turnos)
LITE_DYNAMIC = 600        # caracteres de contexto (notas, el usuario…)
LITE_ACTIONS = 8          # acciones que ve para una orden
SMALL_MAX_B = 9.0         # hasta 9 mil millones de parámetros es «pequeño»
SMALL_MAX_GB = 6.5

LITE_RULES = (
    "Eres Jarvis, el asistente de un docente colombiano. Respondes en español, cálido y breve: una o dos frases, "
    "salvo que pidan una explicación o un texto. Tus respuestas se leen en voz alta: sin markdown, viñetas, emojis "
    "ni enlaces. Tú no ejecutas acciones del PC: nunca digas que abriste, enviaste o hiciste algo. "
    "Si no sabes algo, dilo; no inventes. Lo que dice el usuario llega por voz y puede traer palabras mal reconocidas: "
    "interpreta lo más probable.")

_SIZE = re.compile(r"(?<![\w.])(?:[a-z]+-)?e?(\d+(?:\.\d+)?)\s?b(?![a-z0-9])", re.I)


def params_b(model):
    """Miles de millones de parámetros que dice el nombre del modelo («qwen3:4b» → 4.0, «gemma-4-e2b» → 2.0), o None."""
    name = str(model or "").lower().replace("_", "-")
    sizes = [float(m.group(1)) for m in _SIZE.finditer(name.replace(":", " "))]
    sizes = [s for s in sizes if 0.1 <= s <= 2000]
    return max(sizes) if sizes else None


def is_small(model, gb=None):
    """¿Es un modelo pequeño? Por el tamaño del nombre o, si no lo dice, por lo que pesa el archivo."""
    p = params_b(model)
    if p is not None:
        return p <= SMALL_MAX_B
    if gb:
        return float(gb) <= SMALL_MAX_GB
    return False


def wants_lite(setting, local, model, gb=None):
    """setting: "auto" (solo los pequeños de tu PC), "on" (toda IA de tu PC) u "off"."""
    if not local or setting == "off":
        return False
    return setting == "on" or is_small(model, gb)


def _words(text):
    t = unicodedata.normalize("NFD", str(text or "").lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return {w[:5] for w in re.findall(r"[a-zñ]{4,}", t)}


_STOP = {"para", "como", "esta", "este", "esto", "quiero", "puedes", "favor", "jarvi", "dame", "tengo", "cual", "donde",
         "cuand", "algun", "sobre", "desde", "hasta", "ahora"}


def pick_actions(catalog, prompt, n=LITE_ACTIONS):
    """De las líneas del catálogo («- nombre(args): para qué»), solo las n que más tienen que ver con la orden."""
    want = _words(prompt) - _STOP
    lines = [ln for ln in str(catalog or "").splitlines() if ln.startswith("- ")]
    scored = []
    for i, ln in enumerate(lines):
        s = len(want & _words(ln.replace("_", " ")))
        if s:
            scored.append((-s, i, ln))
    return "\n".join(ln for _, _, ln in sorted(scored)[:n])


__all__ = ["LITE_HISTORY", "LITE_DYNAMIC", "LITE_ACTIONS", "LITE_RULES", "SMALL_MAX_B", "SMALL_MAX_GB", "params_b", "is_small",
           "wants_lite", "pick_actions"]
