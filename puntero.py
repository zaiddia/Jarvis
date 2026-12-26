"""12.100 (lógica pura): el puntero que mira. Usted pone el mouse sobre algo y pregunta «¿qué es esto?»; Jarvis mira
solo el pedazo de pantalla alrededor del puntero y responde sobre eso. Jarvis NUNCA mueve el mouse ni hace clic:
solo lee dónde está el puntero. Lo que toca Windows está en nucleo/puntero100.py.
"""
import json
import re

CROP_W, CROP_H = 1000, 640          # píxeles físicos alrededor del puntero

# «esto / esta / este / aquí» = lo que señala el puntero (no «eso»: eso sería lo último que se dijo)
_OBJ = (r"codigo|texto|documento|archivo|pdf|correo|mensaje|video|enlace|link|libro|capitulo|cuento|parrafo|programa|"
        r"foto|imagen|audio|chat|grupo|taller|examen|trabajo|ensayo|planilla|excel|word")
# «este código», «esta foto»…: eso lo hacen otras funciones (adjuntos, código, cámara), no el puntero
_THIS = rf"(?:esto|aqui|aca|est[ae](?!\s+(?:{_OBJ})\b))"
_INTENTS = (
    ("grafica", re.compile(rf"\b(?:haz|hazme|crea|creame|dibuja|dibujame|arma|armame|convierte)\s+(?:una |un )?(?:grafica|grafico|diagrama de barras|torta)\s+"
                           rf"(?:con|de|a partir de|para)\s+(?:esta|este|estos|estas|esto)\b(?:\s+(?:tabla|datos|numeros|cuadro))?|"
                           rf"\bconvierte\s+(?:esta|esto|estos)\s+(?:tabla|datos)?\s*(?:en|a)\s+(?:una )?grafica\b")),
    ("pesos", re.compile(rf"\bcuanto\s+(?:es|son|sale|cuesta|vale)\s+{_THIS}\s+en\s+(pesos|dolares|euros)\b|\bpasa(?:me)?\s+{_THIS}\s+a\s+(pesos|dolares|euros)\b")),
    ("traducir", re.compile(rf"\btraduc\w*\s+{_THIS}\b(?:\s+al?\s+(ingles|espanol|frances|portugues|aleman|italiano))?")),
    ("resumir", re.compile(rf"\bresum\w*\s+{_THIS}\b")),
    ("explicar", re.compile(rf"\bexplic\w*\s+{_THIS}\b|\bque significa\s+{_THIS}\b|\bcomo funciona\s+{_THIS}\b")),
    ("corregir", re.compile(rf"\b(?:corrige|corrigeme|revisa|revisame)\s+{_THIS}\b")),
    ("que_dice", re.compile(r"\bque dice (?:aqui|aca|esto|este texto)\b")),
    ("que_es", re.compile(rf"\bque (?:es|son) {_THIS}\b|\bque (?:hay|tengo) (?:aqui|aca) (?:en el puntero|donde senalo)\b|\bmira (?:esto|aqui|aca)\b")),
)
_FREE = re.compile(rf"\b(?:{_THIS}|donde (?:esta|tengo) el (?:puntero|mouse|cursor)|lo que (?:senalo|apunto|tengo con el mouse))\b")
_NOT_MINE = re.compile(r"\b(?:lee|leeme)\s+esto\b|\bayudame con esto\b|:|\beso\b|\bcamara\b|\bwebcam\b|\ben la mano\b|\bte muestro\b|\b(?:recuerda|guarda|anota|apunta)\w*\s+(?:esto|que)\b")


def pt_parse(t, pending=False):
    """→ (intención, dato) o None. «pending»: se acaba de oprimir el atajo, así que cualquier pregunta es sobre lo
    que señala el puntero."""
    if _NOT_MINE.search(t) and not pending:
        return None
    for name, rx in _INTENTS:
        m = rx.search(t)
        if m:
            arg = next((g for g in m.groups() if g), None) if m.groups() else None
            return (name, arg)
    if pending:
        return ("pregunta", t) if t.strip() else ("que_es", None)
    return None


def crop_box(cx, cy, vx, vy, vw, vh, w=CROP_W, h=CROP_H):
    """Recuadro w×h centrado en el puntero, sin salirse del escritorio virtual (vx, vy, vw, vh). → (l, t, r, b)."""
    w, h = min(w, vw), min(h, vh)
    left = min(max(cx - w // 2, vx), vx + vw - w)
    top = min(max(cy - h // 2, vy), vy + vh - h)
    return left, top, left + w, top + h


_BASE = ("Eres Jarvis. Esta imagen es un pedazo de la pantalla del usuario; él señala con el puntero del mouse lo que "
         "está dentro del círculo rojo (la punta de la flecha). Concéntrate en eso, no en el resto. ")
_ENCERRADO = ("Eres Jarvis. Esta imagen es un pedazo de la pantalla del usuario; él encerró o subrayó con un trazo rojo, a mano, lo que le "
              "interesa. Concéntrate en lo que quedó dentro del trazo (o justo encima, si es un subrayado). ")
_SPOKEN = " Responde en español hablado, breve y claro, sin listas ni markdown."


def pt_prompt(intent, arg=None):
    if intent == "que_es":
        return _BASE + "Di qué es lo que señala, en una o dos frases, y un dato útil si lo hay." + _SPOKEN
    if intent == "que_dice":
        return _BASE + "Transcribe el texto que señala (solo ese párrafo o renglón), tal cual." + " Sin comentarios."
    if intent == "explicar":
        return _BASE + "Explica lo que señala como a un adulto curioso: qué es, para qué sirve o qué quiere decir." + _SPOKEN
    if intent == "traducir":
        lang = {"ingles": "inglés", "frances": "francés", "portugues": "portugués", "aleman": "alemán", "italiano": "italiano"}.get(arg or "", "español")
        return _BASE + f"Traduce al {lang} el texto que señala. Da solo la traducción."
    if intent == "resumir":
        return _BASE + "Resume en tres frases el texto o la información que señala." + _SPOKEN
    if intent == "corregir":
        return (_BASE + "Revisa la ortografía y la redacción del texto que señala. Di los errores que encuentres y cómo "
                "quedarían corregidos; si está bien, dilo." + _SPOKEN)
    if intent == "grafica":
        return (_BASE + "Lee la tabla o los datos que señala y devuelve SOLO un JSON, sin texto antes ni después, así: "
                '{"titulo": "…", "tipo": "barras" o "lineas" o "torta", "etiquetas": ["…"], '
                '"series": [{"nombre": "…", "valores": [número, …]}]}. Copia los números tal cual aparecen (sin '
                'inventar ninguno). Si no hay datos numéricos, devuelve {"error": "no hay datos"}.')
    if intent == "pesos":
        return (_BASE + "Encuentra el precio o monto que señala y devuelve SOLO un JSON así: "
                '{"monto": número, "moneda": "USD" o "EUR" o "COP" u otro código ISO, "que": "qué es, en pocas palabras"}. '
                'Si no hay ningún monto, devuelve {"error": "no hay monto"}.')
    return _BASE + f"Responde a esta pregunta del usuario sobre lo que señala: «{arg}»." + _SPOKEN


def encerrado(prompt):
    """12.137: la misma pregunta, pero sobre lo que encerraste a mano."""
    return _ENCERRADO + prompt[len(_BASE):] if prompt.startswith(_BASE) else prompt


def _json_in(text):
    m = re.search(r"\{.*\}", str(text or ""), re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except ValueError:
        return None


def parse_chart(text):
    """Respuesta de la IA → datos de la gráfica validados, o None si no sirven."""
    d = _json_in(text)
    if not isinstance(d, dict) or d.get("error"):
        return None
    labels = [str(x)[:40] for x in d.get("etiquetas") or []][:40]
    series = []
    for s in d.get("series") or []:
        if not isinstance(s, dict):
            continue
        vals = []
        for v in (s.get("valores") or [])[:len(labels)]:
            try:
                vals.append(float(str(v).replace(",", ".")) if not isinstance(v, (int, float)) else float(v))
            except ValueError:
                vals.append(None)
        if len(vals) == len(labels) and any(v is not None for v in vals):
            series.append({"nombre": str(s.get("nombre") or "")[:40], "valores": vals})
    if not labels or not series:
        return None
    kind = d.get("tipo") if d.get("tipo") in ("barras", "lineas", "torta") else "barras"
    if kind == "torta" and (len(series) > 1 or any(v is not None and v < 0 for v in series[0]["valores"])):
        kind = "barras"
    return {"titulo": str(d.get("titulo") or "Gráfica")[:80], "tipo": kind, "etiquetas": labels, "series": series[:6]}


def parse_amount(text):
    d = _json_in(text)
    if not isinstance(d, dict) or d.get("error"):
        return None
    try:
        amount = float(str(d.get("monto")).replace(",", "")) if not isinstance(d.get("monto"), (int, float)) else float(d["monto"])
    except (TypeError, ValueError):
        return None
    cur = str(d.get("moneda") or "").upper()[:4]
    if not re.fullmatch(r"[A-Z]{3}", cur):
        return None
    return {"monto": amount, "moneda": cur, "que": str(d.get("que") or "")[:60]}


def money(v, cur="COP"):
    if cur == "COP":
        return "$" + f"{round(v):,}".replace(",", ".") + " pesos"
    txt = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{txt} {'dólares' if cur == 'USD' else 'euros' if cur == 'EUR' else cur}"


def convert(amount, cur, target, trm, fx):
    """amount en cur → target, con la TRM (pesos por dólar) y fx {moneda: unidades por 1 USD}. None si no se puede."""
    cop_per_usd = float(trm or fx.get("COP") or 0)
    if not cop_per_usd:
        return None
    rate = dict(fx or {})
    rate["USD"], rate["COP"] = 1.0, cop_per_usd
    if cur not in rate or target not in rate or not rate[cur]:
        return None
    return amount / rate[cur] * rate[target]
