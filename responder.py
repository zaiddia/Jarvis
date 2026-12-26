"""12.129: «¿cómo le respondo?»: qué quiere quien te escribió, qué tan delicado es y tres respuestas para escoger. Lógica pura.

Idea tomada de Jev Chat Assistant (github.com/jev-chat/jev-chat-jarvis, licencia MIT), escrita de nuevo para Jarvis: primero se entiende el
mensaje y después se escribe; enviarlo siempre es tuyo.
"""
import re
import unicodedata

_PIDE = re.compile(r"^\W*(?:jarvis\W+)?(?:(?:qu[eé]|c[oó]mo)\s+(?:le\s+|les\s+|puedo\s+|le\s+puedo\s+)?(?:respondo|contesto|responder(?:le|les)?|contestar(?:le|les)?)|ay[uú]dame\s+a\s+(?:responder|contestar)(?:le|les)?|"
                   r"(?:sugiere|dame|prop[oó]n)(?:me)?\s+(?:una\s+|unas\s+|tres\s+)?respuestas?)(?:\s+(?:(?:a|para)\s+)?(?:esto|eso|ese|este|esta|el|la|un|una|al))?(?:\s+(?:mensaje|chat|correo|se[ñn]ora?|mam[aá]|pap[aá]|acudiente|profesora?|rectora?|coordinadora?))?"
                   r"(?:\s+que\s+(?:tengo\s+)?(?:copi[eé]|seleccion[eéa]d?[oa]?))?\s*(?::\s*(.+)|[?¿!.]*)$", re.I | re.S)
_USA = re.compile(r"^(?:jarvis )?(?:usa|copia|pega|escribe|pon|quiero|la) (?:la |el )?(?:respuesta |opcion |numero )?(1|2|3|una|uno|dos|tres|primera|segunda|tercera)(?: respuesta| opcion)?$")
_OTRA = re.compile(r"^(?:jarvis )?(?:hazl[ao]s?|que sean?|pon(?:las|la)|dame otras|otras)(?: respuestas)?(?: (?:un poco )?(?:mas )?(.{3,60}))?$")
_N = {"1": 1, "una": 1, "uno": 1, "primera": 1, "2": 2, "dos": 2, "segunda": 2, "3": 3, "tres": 3, "tercera": 3}
_SECRETO = re.compile(r"(?:contrase|password|clave|token|pin)\s*[:=]|\b(?:sk|ghp|AIza|gsk)[-_][\w-]{12,}|\b\d{13,19}\b", re.I)
# Señales de que un menor (o alguien) puede estar en peligro: no se deja a criterio de la IA.
_ALERTA = re.compile(r"\b(?:suicid\w*|quitar(?:me|se) la vida|(?:me|se) quier[oe] morir|no quier[oe] vivir|cort(?:arme|arse|ando(?:me|se))|(?:me|le|lo|la) (?:pega|pegan|golpea|golpean|maltrata|toca|tocan|abus\w*)|abuso|violaci\w*|violo|violaron|"
                     r"amenaz\w* (?:de muerte|con matar\w*)|lo voy a matar|la voy a matar|arma|cuchillo|navaja)\b")


def norm(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", "".join(c for c in t if unicodedata.category(c) != "Mn"))).strip()


def pedido(text):
    """→ el mensaje que viene tras los dos puntos, "" si hay que leerlo de la selección, o None si no es esto."""
    m = _PIDE.match(str(text or "").strip())
    return None if not m else (m.group(1) or "").strip()


def eleccion(t):
    """→ ("usa", n) · ("otras", cómo) · None."""
    m = _USA.match(t)
    if m:
        return "usa", _N[m.group(1)]
    m = _OTRA.match(t)
    return ("otras", (m.group(1) or "distintas").strip()) if m and (m.group(1) or "otras" in t) else None


def secreto(txt):
    return bool(_SECRETO.search(str(txt)))


def alerta(txt):
    return bool(_ALERTA.search(norm(txt)))


def prompt(msg, wrap, estilo="", como="", antes=()):
    n = "\n"
    return f"""Ayudas a un docente colombiano a responder un mensaje que recibió (de un acudiente, un estudiante, un colega, un directivo o alguien cercano).
{wrap(msg[:4000], "EL MENSAJE")}
Primero entiende y después escribe. Responde SOLO JSON:
{{"quien": "quién parece ser, o vacío", "quiere": "qué necesita de verdad, en una frase", "tono": "cómo viene: cordial, molesto, preocupado…", "riesgo": "bajo|medio|alto", \
"porque": "por qué ese riesgo, en una frase", "cuidado": "qué conviene no decir o no prometer, en una frase",
"respuestas": [{{"estilo": "Cordial", "texto": "…"}}, {{"estilo": "Breve", "texto": "…"}}, {{"estilo": "Firme", "texto": "…"}}]}}
Reglas: tres respuestas listas para enviar, distintas entre sí, en español de Colombia, naturales, sin asteriscos y de máximo 70 palabras. No inventes hechos, fechas, notas ni compromisos: si falta un dato, \
déjalo entre corchetes [así]. Si el mensaje viene molesto, reconoce lo que siente sin echar ni aceptar culpas que no constan, y propone hablar en persona. No des datos de otros estudiantes.{f'{n}Escribe como escribe él: {estilo[:800]}' if estilo else ''}{f'{n}Esta vez las quiere: {como}. Las anteriores fueron: ' + ' | '.join(antes)[:900] if como else ''}"""


def limpiar(d):
    if not isinstance(d, dict):
        return None

    def s(x, n):
        return re.sub(r"[ \t]+", " ", re.sub(r"\*+", "", str(x or ""))).strip()[:n]
    rs = [{"estilo": s(r.get("estilo"), 20) or f"Opción {i + 1}", "texto": s(r.get("texto"), 900)} for i, r in enumerate(d.get("respuestas") or []) if isinstance(r, dict) and str(r.get("texto") or "").strip()][:3]
    if not rs:
        return None
    ri = norm(d.get("riesgo"))
    return {"quien": s(d.get("quien"), 60), "quiere": s(d.get("quiere"), 240), "tono": s(d.get("tono"), 60), "riesgo": ri if ri in ("bajo", "medio", "alto") else "medio",
            "porque": s(d.get("porque"), 240), "cuidado": s(d.get("cuidado"), 240), "respuestas": rs}


AVISO_ALERTA = ("Este mensaje puede ser una señal de peligro para una persona. No lo resuelvas solo por chat ni prometas guardar el secreto: activa hoy la ruta de atención del colegio (orientación y rectoría). "
                "En Colombia, la línea 141 del ICBF atiende casos de menores de edad, y si hay peligro inmediato llama al 123.")


def mostrar(d, msg, peligro=False):
    corto = re.sub(r"\s+", " ", msg).strip()
    out = [AVISO_ALERTA + "\n"] if peligro else []
    out += [f"Leí: «{corto[:160]}{'…' if len(corto) > 160 else ''}»", f"Qué quiere: {d['quiere']}", f"Cómo viene: {d['tono']} · Riesgo {'alto' if peligro else d['riesgo']}: {d['porque']}"]
    if d["cuidado"]:
        out.append(f"Ten cuidado: {d['cuidado']}")
    out += [f"\n{i + 1}. {r['estilo']}\n{r['texto']}" for i, r in enumerate(d["respuestas"])]
    return "\n".join(out) + "\n\nDi «usa la 2» y la dejo escrita sin enviarla, o «hazlas más cortas»."
