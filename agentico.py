"""12.104 (lógica pura): el agente de pasos y el consejo de IA.

Agente de pasos: una frase con pasos que dependen uno del otro («busca a cuánto está el dólar, calcula cuánto son 300
dólares y anótalo en mis gastos»). La IA decide un paso, Jarvis lo hace y le muestra el resultado, y así hasta terminar
(máximo 6 pasos). Herramientas: buscar en internet, calcular con código y las órdenes seguras de Jarvis. Lo que borra,
apaga, envía o paga algo que la persona no dijo, no se hace: se pregunta.

Consejo de IA: varias IA responden la misma pregunta por separado y la principal escribe la respuesta final con lo mejor
de cada una, diciendo en qué no coincidieron. Siempre con la pregunta completa en la misma frase.
"""
import re
import unicodedata

MAX_STEPS = 6
TOOLS = ("buscar", "calcular", "orden", "final")


def norm(text):
    t = unicodedata.normalize("NFD", str(text or "").lower())
    return re.sub(r"\s+", " ", "".join(c for c in t if unicodedata.category(c) != "Mn")).strip()


# ──────────────────────────────────────────────── agente: ¿es para él?
_ACTS = re.compile(r"\b(?:busca\w*|averigua\w*|consulta\w*|investiga\w*|calcula\w*|convierte\w*|compara\w*|anota\w*|apunta\w*|"
                   r"guarda\w*|registra\w*|recuerda\w*|agrega\w*|anade\w*|crea\w*|haz(?:me)?|hace\w*|pon\w*|escribe\w*|"
                   r"suma\w*|resta\w*|multiplica\w*|divide\w*|mira\w*|revisa\w*|dime|avisame)\b")
_REF = re.compile(r"\b(?:con (?:eso|ese (?:dato|resultado|valor|precio|numero|total)|esa (?:informacion|cifra|respuesta)|lo que (?:encuentres|salga|"
                  r"te de|averigues|encontraste))|el resultado|ese resultado|lo que (?:encuentres|salga|averigues|de)|a partir de (?:eso|ahi)|"
                  r"segun (?:eso|lo que encuentres)|y (?:lo|la|los|las) (?:anotas|apuntas|guardas|agregas|registras|pones|sumas|comparas|"
                  r"conviertes)|(?:anota|apunta|guarda|agrega|registra|recuerda|suma|compara|convierte|pon)(?:lo|la|los|las|melo|mela|"
                  r"melos|melas)\b)")
_INFO = re.compile(r"\b(?:busca\w*|averigua\w*|consulta\w*|investiga\w*|calcula\w*|convierte\w*|compara\w*|suma\w*|resta\w*|"
                   r"multiplica\w*|divide\w*|mira (?:cuanto|cual|que|si)|revisa (?:cuanto|cual|que|si))\b")
_EXPLICIT = re.compile(r"^(?:jarvis[\s,]+)?(?:hazlo por pasos|por pasos|modo agente|paso a paso haz|agente)\s*[:,]\s*\S")
_NEVER = re.compile(r"\b(?:recuerdas|te acuerdas|lo que te dije|lo de (?:ayer|antes)|lo mismo)\b")


def agent_wanted(text):
    """¿La frase tiene pasos que dependen uno del otro? (dos acciones o más y una que usa el resultado de otra)."""
    t = norm(text)
    if _EXPLICIT.match(t):
        return True
    if len(t) < 15 or len(t) > 500 or _NEVER.search(t):
        return False
    return len(_ACTS.findall(t)) >= 2 and bool(_INFO.search(t)) and bool(_REF.search(t))


def agent_goal(text):
    return re.sub(r"^\s*(?:jarvis[\s,]+)?(?:hazlo por pasos|por pasos|modo agente|paso a paso haz|agente)\s*[:,]\s*", "", str(text).strip(),
                  flags=re.I).strip()


AGENT_SYSTEM = (
    "Eres el planificador de Jarvis, un asistente de voz en Windows de un profesor en Colombia. Cumples la meta del usuario "
    "paso a paso. En cada turno eliges UNA herramienta y Jarvis te devuelve el resultado.\n"
    "Herramientas:\n"
    "  buscar: busca en internet (entrada: la consulta). Para datos que cambian: precios, noticias, cargos, horarios.\n"
    "  calcular: hace una cuenta exacta con un programa (entrada: la pregunta completa CON los números ya encontrados).\n"
    "  orden: le da una orden normal a Jarvis, en español, como la diría el profesor (entrada: la orden completa con los datos, "
    "por ejemplo «gasté 1.245.000 en dólares» o «recuérdame mañana a las 7 pagar el arriendo»). Solo órdenes que el usuario pidió.\n"
    "  final: terminaste (entrada: lo que Jarvis le dice al usuario: corto, natural, con los datos y de dónde salieron).\n"
    "Reglas: nunca inventes datos que no salieron de una herramienta; usa los resultados de los pasos anteriores; si algo "
    "falla o no se puede, termina con «final» explicándolo; no borres, apagues, envíes ni pagues nada que el usuario no "
    "dijo con esas palabras.\n"
    "Responde SOLO un JSON: {\"paso\": \"qué haces, en 4 a 8 palabras\", \"herramienta\": \"buscar|calcular|orden|final\", "
    "\"entrada\": \"...\"}")


def agent_messages(goal, history):
    """history: [(paso dict, resultado)]."""
    msgs = [{"role": "system", "content": AGENT_SYSTEM}, {"role": "user", "content": f"Meta del usuario: {goal}"}]
    for step, result in history:
        msgs.append({"role": "assistant", "content": '{"paso": %r, "herramienta": %r, "entrada": %r}' % (
            step.get("paso", ""), step.get("herramienta", ""), step.get("entrada", ""))})
        msgs.append({"role": "user", "content": f"Resultado: {str(result)[:1800]}\nSigue (o termina con «final»)."})
    return msgs


def parse_step(data):
    """→ {"paso", "herramienta", "entrada"} válido, o None."""
    if not isinstance(data, dict):
        return None
    tool = norm(data.get("herramienta") or data.get("tool") or "")
    entrada = str(data.get("entrada") or data.get("input") or "").strip()
    if tool not in TOOLS or not entrada:
        return None
    return {"paso": str(data.get("paso") or "").strip()[:120], "herramienta": tool, "entrada": entrada[:1500]}


def wrap_up_prompt(goal, history):
    lines = "\n".join(f"- {s.get('paso') or s.get('herramienta')}: {str(r)[:500]}" for s, r in history)
    return (f"Meta del usuario: {goal}\nLo que se hizo:\n{lines}\n"
            "Dile al usuario en dos o tres frases qué se logró y qué no, con los datos. Sin inventar nada.")


# ──────────────────────────────────────────────── consejo de IA
_COUNCIL = re.compile(r"^(?:jarvis[\s,]+)?(?:consulta(?:lo)? con (?:todas|varias)(?: las)?(?: ias?| inteligencias(?: artificiales)?)?|"
                      r"pregunta(?:le)? a (?:todas|varias)(?: las)?(?: ias?| inteligencias(?: artificiales)?)|"
                      r"consejo de (?:ias?|inteligencias)|que (?:opinen|respondan) (?:todas|varias)(?: las)?(?: ias?)?|"
                      r"segunda opinion(?: de otras? ias?)?|compara lo que dicen (?:las|varias) ias?)\b[\s,:]*(?:sobre|acerca de|de)?\s*")
_MODE_SAME = re.compile(r"^(?:jarvis[\s,]+)?(?:que )?el consejo (?:use|usa|con) (?:la misma ia|una sola ia|mi ia)\b")
_MODE_MANY = re.compile(r"^(?:jarvis[\s,]+)?(?:que )?el consejo (?:use|usa|con) (?:varias|distintas|diferentes|todas las) ias?\b")
_AUTO_ON = re.compile(r"^(?:jarvis[\s,]+)?(?:activa|enciende|prende|usa)(?: el)? consejo(?: de ias?)?(?: para (?:lo|las preguntas) dificil(?:es)?)?$")
_AUTO_OFF = re.compile(r"^(?:jarvis[\s,]+)?(?:desactiva|apaga|quita)(?: el)? consejo(?: de ias?)?(?: para (?:lo|las preguntas) dificil(?:es)?)?$")


def council_request(text):
    """→ ("pregunta", texto) | ("vacio", "") | ("misma"|"varias"|"auto_on"|"auto_off", "") | None."""
    t = norm(text)
    for rx, kind in ((_MODE_SAME, "misma"), (_MODE_MANY, "varias"), (_AUTO_ON, "auto_on"), (_AUTO_OFF, "auto_off")):
        if rx.match(t):
            return kind, ""
    m = _COUNCIL.match(t)
    if not m:
        return None
    # la pregunta, tal como la dijo (sin la parte del pedido)
    raw = str(text).strip()
    cut = re.search(r"[:]\s*", raw)
    q = raw[cut.end():].strip() if cut else t[m.end():].strip()
    q = re.sub(r"^(?:sobre|acerca de)\s+", "", q, flags=re.I).strip(" ,.")
    return ("pregunta", q) if len(q.split()) >= 3 else ("vacio", "")


CN = ("zai", "sensenova")
LOCAL = ("ollama", "motor")


def pick_council(main, keyed, has_names=False, mode="varias", n=3):
    """Las IA del consejo: la principal primero y después otras con clave (sin las de China si hay nombres de estudiantes).
    Con «misma», o si no hay al menos dos distintas, la principal varias veces. → (lista de proveedores, modo usado)."""
    others = [p for p in sorted(keyed) if p != main and p not in LOCAL and not (has_names and p in CN)]
    if mode != "misma" and main not in LOCAL and len(others) >= 1:
        return [main] + others[:n - 1], "varias"
    return [main] * n, "misma"


def council_aggregate_prompt(question, answers):
    body = "\n\n".join(f"Respuesta {i} ({name}):\n{str(a)[:3500]}" for i, (name, a) in enumerate(answers, 1))
    return (f"Pregunta del usuario: {question}\n\nVarias IA respondieron por separado:\n\n{body}\n\n"
            "Escribe la MEJOR respuesta final en español: toma lo correcto de cada una, corrige los errores que veas (no "
            "copies un error porque varias lo digan) y no agregues datos que ninguna dio salvo que sean evidentes. Que se pueda "
            "decir en voz alta: clara y sin relleno. Al final, en una línea aparte, «En qué no coincidieron: …» si hubo "
            "diferencias importantes, o «Coincidieron en lo esencial.» si no.")
