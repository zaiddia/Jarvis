"""12.107 (lógica pura): entender y responder en UNA sola llamada a la IA.

Antes, una frase que sonaba a conversación («¿puedes explicarme la fotosíntesis?», «ayúdame con la clase de mañana»)
pasaba por dos llamadas en fila: una para ver si era una orden de Jarvis y otra para responder (1 a 2 segundos de más).
Ahora la IA responde de una vez; si en realidad era una orden, su respuesta empieza con «ORDEN:» (o «ACLARAR:» si duda
entre dos), Jarvis lo ve antes de decir nada y la hace por el camino de siempre (con las mismas protecciones).
Es el mismo truco que ya usaba el modelo rápido con «ESCALAR».
"""
import re

MARKS = ("ORDEN:", "ACLARAR:")


def rule(near, rest=()):
    ex = "\n".join(f"- {e}" for e in near)
    more = ("Otras cosas que sabe hacer (una frase de cada una): " + " · ".join(rest) + "\n") if rest else ""
    return (
        "\n\nÓRDENES DE JARVIS. Antes de responder, mira si la persona en realidad le pide a Jarvis que HAGA o CONSULTE algo "
        "que cubre una de estas frases (Jarvis las reconoce así):\n" + ex + "\n" + more +
        "Si es así, NO respondas normal: escribe SOLO una línea «ORDEN: <esa frase de la lista>», con su misma forma y sus "
        "palabras clave, cambiando solo los datos de la persona (horas, montos, nombres, lugares); conserva «hoy», «mañana», "
        "«en 10 minutos» tal cual y no inventes datos. Ejemplos: «la pantalla está muy oscura» → «ORDEN: brillo al 90»; «me "
        "tomé un tinto de 3500» → «ORDEN: gasté 3500 en tinto». Las preguntas sobre las cosas de la persona (su agenda, sus "
        "gastos, sus listas, su PC, su correo) SÍ son órdenes. Si dudas entre dos órdenes, escribe SOLO «ACLARAR: <orden 1> | "
        "<orden 2>».\nSi es una pregunta de saber general, una charla o algo que esas frases no cubren, responde normal, como "
        "siempre, sin escribir «ORDEN» ni «ACLARAR».")


def maybe_mark(full):
    """¿Lo que va llegando todavía podría ser el comienzo de «ORDEN:» o «ACLARAR:»? (entonces se espera antes de hablar)."""
    head = re.sub(r"^[\s*_«\"'`]+", "", full or "").upper()
    if not head:
        return True
    return any(m.startswith(head[:len(m)]) for m in MARKS) and len(head) < max(len(m) for m in MARKS) + 1 and "\n" not in head


def is_marked(full):
    head = re.sub(r"^[\s*_«\"'`]+", "", full or "").upper()
    return any(head.startswith(m) for m in MARKS)


def parse_marked(full):
    """«ORDEN: brillo al 90» → {"tipo": "orden", "orden": …}; «ACLARAR: a | b» → {"tipo": "aclarar", "opciones": [a, b]}.
    → None si no viene marcado o viene vacío."""
    text = re.sub(r"^[\s*_«\"'`]+", "", full or "")
    first = text.splitlines()[0] if text else ""
    m = re.match(r"(?i)(ORDEN|ACLARAR)\s*:\s*(.+)$", first.strip())
    if not m:
        return None
    body = m.group(2).strip(" «»\"'`*.")
    if m.group(1).upper() == "ORDEN":
        orden = re.sub(r"\s+", " ", body)[:300]
        return {"tipo": "orden", "orden": orden, "opciones": [], "seguro": True} if orden else None
    ops = [re.sub(r"\s+", " ", o).strip(" «»\"'`*.")[:200] for o in re.split(r"\s*\|\s*|\s+o\s+(?=«)", body) if o.strip(" «»\"'`*.")][:3]
    if len(ops) >= 2:
        return {"tipo": "aclarar", "orden": "", "opciones": ops, "seguro": True}
    return {"tipo": "orden", "orden": ops[0], "opciones": [], "seguro": True} if ops else None


def strip_mark(full):
    """Lo que venga después de una marca vacía o rota (para no perder la respuesta)."""
    return re.sub(r"(?i)^[\s*_«\"'`]*(?:ORDEN|ACLARAR)\s*:\s*", "", full or "").strip()
