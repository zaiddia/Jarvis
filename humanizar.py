"""12.85: «Humaniza este texto». Lógica pura.

Reescribe un texto con la voz del docente: quita el relleno y conserva los hechos, las fechas y las condiciones.
Los criterios vienen de la skill «Humaniza tu IA» de Manuel de León (github.com/m4nueldeleon/skills, licencia MIT),
adaptados a Jarvis: la voz sale del estilo que Jarvis ya aprendió de tus correos (estilo.py).
"""
import re

CMD = re.compile(
    r"^(?:jarvis\s+)?(?:"
    r"humaniza(?:me|lo|la)?|"
    r"hazlo|hazla|haz(?:me)?\s+(?:este|el|esta|la)\s+(?:texto|mensaje|correo|comunicado|circular|parrafo)|"
    r"(?:quita(?:le)?|elimina(?:le)?)\s+(?:el\s+)?relleno|"
    r"que\s+no\s+suene\s+(?:a\s+(?:ia|inteligencia artificial|robot|maquina)|robotico|artificial)|"
    r"mejora(?:me|lo|la)?|"
    r"reescribe(?:me|lo|la)?|reescribelo|reescribela|"
    r"pon(?:lo|la|me)?\s+(?:este\s+texto\s+)?(?:con|en)\s+mis\s+palabras|"
    r"dilo\s+(?:como|con)\s+(?:yo|mis palabras)"
    r")\b(.*)$")
_TARGET = re.compile(r"^\s*(?:este|esta|el|la|mi|lo|esto)?\s*(?:texto|mensaje|correo|comunicado|circular|parrafo|redaccion|esto)\b")
_NATURAL = re.compile(r"\b(?:natural|naturales|humano|humana|cercano|cercana|sencillo|sencilla|claro|clara|mis palabras|mi estilo|"
                      r"relleno|suene|como yo|como hablo|como escribo)\b")

RULES = (
    "Reglas de edición:\n"
    "1. Conserva la intención, los hechos, los nombres, las cifras, las fechas, las horas, los lugares, las condiciones, los "
    "límites y las advertencias. No cambies el sentido.\n"
    "2. Quita el relleno: introducciones que solo anuncian lo que sigue («por medio de la presente», «es importante "
    "destacar que», «en el mundo de hoy»), abstracciones sin ejemplo, frases repetidas y despedidas vacías.\n"
    "3. Escribe con sujetos y acciones concretas, en español claro y cercano de Colombia. Alterna frases cortas y medianas. "
    "Que quede clara la acción que debe hacer quien lo lee.\n"
    "4. NO inventes cifras, nombres, testimonios, experiencias, urgencias ni resultados. No conviertas un «puede» en una "
    "garantía. No agregues emojis, jerga ni humor si el texto o el estilo del autor no los usan.\n"
    "5. Léelo como si lo dijeras en voz alta y quita lo que nadie diría.\n")

WRITE_RULES = (" Al redactar: claro y directo, sin frases de relleno («por medio de la presente», «nos permitimos informarles», "
               "«es importante destacar»); conserva fechas, horas, lugares y condiciones exactas; no inventes datos.")


def is_cmd(t, text):
    """t normalizado, text original. ¿Pide reescribir un texto (y lo trae después de «:»)?"""
    m = CMD.match(str(t or "").strip())
    if not m:
        return False
    head = re.split(r":", str(text or ""), maxsplit=1)[0]
    if ":" not in str(text or ""):
        return False                                   # sin texto pegado no es esta función
    rest = m.group(1)
    word = re.match(r"^(?:jarvis\s+)?(\w+)", str(t).strip()).group(1)
    if word in ("hazlo", "hazla", "haz", "hazme"):
        return bool(_NATURAL.search(_n(head)))         # «hazlo más natural: …», no «hazlo en Word: …»
    if word in ("mejoralo", "mejorala", "mejorame", "reescribelo", "reescribela", "reescribeme"):
        return True
    if word.startswith(("mejora", "reescrib")):
        return bool(_TARGET.match(rest) or _NATURAL.search(_n(head)))
    return True


def payload(text):
    parts = re.split(r":\s*", str(text or ""), maxsplit=1)
    return parts[1].strip() if len(parts) == 2 else ""


def prompt(texto, voz="", destino=""):
    v = (f"Así escribe el autor (úsalo como guía de su voz, sin copiar datos de terceros): {voz.strip()}\n"
         if voz.strip() else "No hay ejemplos de la voz del autor: usa español claro, cercano y directo, sin inventar una personalidad.\n")
    d = f"El texto es para: {destino}.\n" if destino else ""
    return ("Edita este texto de un docente colombiano para que suene a él y no a una máquina.\n" + v + d + RULES +
            "\nResponde EXACTAMENTE con este formato, sin nada antes:\n"
            "TEXTO:\n<el texto listo para usar>\n"
            "CAMBIOS:\n- <hasta 3 cambios importantes, muy breves>\n"
            "VERIFICAR:\n- <afirmaciones o datos que conviene confirmar antes de enviar; «nada» si no hay>\n\n"
            "Texto original:\n" + str(texto)[:12000])


def parse(raw):
    """→ (texto, [cambios], [verificar]). Si la IA no respetó el formato, todo es texto."""
    s = str(raw or "").strip()
    m = re.search(r"(?is)TEXTO:\s*(.*?)\s*(?:\n\s*CAMBIOS:\s*(.*?))?\s*(?:\n\s*VERIFICAR:\s*(.*))?$", s)
    if not m or not m.group(1).strip():
        return s, [], []

    def items(block, limit):
        out = []
        for ln in str(block or "").splitlines():
            ln = re.sub(r"^\s*(?:[-•*]|\d+[.)])\s*", "", ln).strip()
            if ln and _n(ln) not in ("nada", "ninguno", "ninguna", "no hay", "n a"):
                out.append(ln)
        return out[:limit]
    return m.group(1).strip(), items(m.group(2), 3), items(m.group(3), 6)


def _n(s):
    import unicodedata
    s = unicodedata.normalize("NFD", str(s or "").lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", s)).strip()


__all__ = ["CMD", "RULES", "WRITE_RULES", "is_cmd", "payload", "prompt", "parse"]
