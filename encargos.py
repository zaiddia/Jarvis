"""12.128: varias tareas a la vez mientras conversas. Lógica pura: partir lo que encargas y entender los cambios."""
import re
import unicodedata

MAX = 5
_ABRE = re.compile(r"^\W*(?:jarvis\W+)?(?:enc[aá]rgate(?:\s+t[uú])?\s+de|te\s+encargo|(?:haz(?:me)?|hazte)\s+(?:todas\s+)?est[ao]s\s+(?:\w+\s+)?(?:cosas|tareas|encargos)(?:\s+a\s+la\s+vez)?|"
                   r"a\s+la\s+vez)\b\s*(?:est[ao]s?(?:\s+(?:\w+\s+)?(?:cosas|tareas|encargos))?)?\s*[:,]?\s+(.{6,})$", re.I | re.S)
_IMP = (r"haz(?:me)?|busca(?:me)?|investiga(?:me)?|prepara(?:me)?|crea(?:me)?|genera(?:me)?|redacta(?:me)?|resume(?:me)?|traduce(?:me)?|arma(?:me)?|escribe(?:me)?|planea(?:me)?|"
        r"averigua(?:me)?|compara(?:me)?|revisa(?:me)?|organiza(?:me)?|calcula(?:me)?|consigue(?:me)?|dibuja(?:me)?|lee(?:me)?|dime|explica(?:me)?|analiza(?:me)?|mira|recuerdame|anota|agenda|"
        r"transcribe|convierte|corrige|califica|diseña|disena|elabora|saca|pon|abre|descarga|manda|envia|muestra(?:me)?")
_INF = (r"hacer(?:me)?|buscar(?:me)?|investigar|preparar(?:me)?|crear(?:me)?|generar(?:me)?|redactar(?:me)?|resumir(?:me)?|traducir(?:me)?|armar(?:me)?|escribir(?:me)?|planear(?:me)?|"
        r"averiguar(?:me)?|comparar|revisar|organizar(?:me)?|calcular(?:me)?|conseguir(?:me)?|dibujar(?:me)?|leer(?:me)?|decirme|explicar(?:me)?|analizar|mirar|recordarme|anotar|agendar|"
        r"transcribir|convertir|corregir|calificar|diseñar|disenar|elaborar|sacar|poner|abrir|descargar|mandar|enviar|mostrar(?:me)?")
_A_IMP = {"hacer": "haz", "decir": "dime", "poner": "pon", "abrir": "abre", "resumir": "resume", "traducir": "traduce", "escribir": "escribe", "conseguir": "consigue", "leer": "lee",
          "transcribir": "transcribe", "convertir": "convierte", "corregir": "corrige", "recordar": "recuerda", "mostrar": "muestra"}
_CORTE = re.compile(rf"\s*(?:[;\n]+|\.\s+|(?:,\s*)?(?:\by\s+(?:tambi[eé]n\s+|luego\s+|adem[aá]s\s+)?|,\s*(?:luego\s+|tambi[eé]n\s+|adem[aá]s\s+)?)(?=(?:{_IMP}|{_INF})\b))\s*(?:y\s+(?=(?:{_IMP}|{_INF})\b))?", re.I)
_NUM = re.compile(r"(?:^|\s)(?:\d{1,2}|[a-e])[.)]\s+")


def norm(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", "".join(c for c in t if unicodedata.category(c) != "Mn"))).strip()


def imperativo(p):
    """«preparar el quiz» → «prepara el quiz»."""
    m = re.match(rf"^(?:de\s+)?({_INF})\b(.*)$", p.strip(), re.I | re.S)
    if not m:
        return re.sub(r"^de\s+(?=\w)", "", p.strip()) if re.match(rf"^de\s+(?:{_IMP})\b", p.strip(), re.I) else p.strip()
    w = m.group(1).lower()
    me = w.endswith("me")
    w = w[:-2] if me else w
    v = _A_IMP.get(w) or (w[:-1] if w.endswith("ar") else w[:-1])
    return v + ("me" if me and not v.endswith("me") else "") + m.group(2)


def partir(cuerpo):
    s = str(cuerpo or "").strip()
    trozos = _NUM.split(s) if len(_NUM.findall(s)) >= 2 else _CORTE.split(s)
    out = [imperativo(x.strip(" .,;:")) for x in trozos if x and len(x.split()) >= 2]
    return out[:MAX + 1]


def pedido(text):
    """«encárgate de A, B y C» → [órdenes] o []."""
    m = _ABRE.match(str(text or ""))
    ps = partir(m.group(1)) if m else []
    return ps if ps and re.match(rf"^(?:{_IMP})\b", ps[0], re.I) else []


_N = r"(?:(?:la|el)\s+)?(?:(tarea|encargo)\s*)?(?:numero\s+)?(\d{1,2}|una|uno|dos|tres|cuatro|cinco|primer[ao]|segund[ao]|tercer[ao]|ultim[ao])?(?:\s+(?:tarea|encargo))?"
_ESTADO = re.compile(r"^(?:jarvis )?(?:como van?|que tal van?|en que van?|estado de) (?:la|las|los|mis|el)? ?(?:tareas?|encargos?|cosas que te (?:pedi|encargue)|lo que te (?:pedi|encargue))(?: (\d{1,2}))?$|"
                     r"^(?:jarvis )?que (?:tareas|encargos) (?:tienes|estas haciendo|llevas)$")
_CANCELA = re.compile(rf"^(?:jarvis )?(?:cancela|para|deten|olvida|quita|deja) {_N}$")
_TODAS = re.compile(r"^(?:jarvis )?(?:cancela|para|deten|olvida) (?:todas las tareas|todos los encargos|todas|las tareas|los encargos)$")
_CAMBIA = re.compile(r"^\W*(?:jarvis\W+)?(?:cambia|corrige|ajusta)?\s*(?:(?:la|el)\s+)?(?:tarea|encargo)\s+(\d{1,2}|\w+)\s*[:,]?\s*(?:mejor\s+)?(?:(?:para\s+)?que\s+|a\s+que\s+)?(.{3,})$", re.I)
_MEJOR = re.compile(r"^\W*(?:jarvis\W+)?(?:no,?\s+)?(?:espera,?\s+)?(?:mejor|no,)\s+((?:que\s+)?(?:sea|sean|hazl[ao]s?|vaya|con|para|en|de|sin|ponle|agr[eé]gale|qu[ií]tale)\b.{2,})$", re.I)
_ORD = {"una": 1, "uno": 1, "primera": 1, "primer": 1, "primero": 1, "dos": 2, "segunda": 2, "segundo": 2, "tres": 3, "tercera": 3, "tercer": 3, "tercero": 3, "cuatro": 4, "cinco": 5}


def cual(w, vivos):
    """El número de la tarea que nombraste (vivos: números en curso, en orden)."""
    w = norm(w)
    if not w:
        return vivos[-1] if len(vivos) == 1 else None
    if w.isdigit():
        return int(w)
    if w.startswith("ultim"):
        return vivos[-1] if vivos else None
    n = _ORD.get(w)
    return n


def control(text, vivos):
    """→ ("estado", n|None) · ("cancela", n) · ("todas",) · ("cambia", n, cambio) · ("cual", acción) · None. Solo si hay tareas (vivos)."""
    t = norm(text)
    m = _ESTADO.match(t)
    if m:
        return "estado", int(m.group(1)) if m.group(1) else None
    if not vivos:
        return None
    if _TODAS.match(t):
        return ("todas",)
    m = _CANCELA.match(t)
    if m and (m.group(1) or m.group(2)):
        n = cual(m.group(2), vivos)
        return ("cancela", n) if n else ("cual", "cancelar")
    m = _CAMBIA.match(str(text or "").strip())
    if m and (m.group(1).isdigit() or norm(m.group(1)) in _ORD or norm(m.group(1)).startswith("ultim")):
        return "cambia", cual(m.group(1), vivos), m.group(2).strip(" .")
    m = _MEJOR.match(str(text or "").strip())
    if m:
        return "cambia", vivos[-1], m.group(1).strip(" .")
    return None


def unir_prompt(orden, cambio):
    return (f"El usuario pidió: «{orden}». Mientras se hacía, dijo este cambio: «{cambio}».\nEscribe la orden completa ya con el cambio, en una frase en imperativo, "
            "sin quitar nada de lo que no cambió y sin agregar nada. Responde SOLO la frase.")


def unir(orden, cambio, dicho=""):
    """La orden con el cambio. dicho: lo que respondió la IA (se descarta si se fue por las ramas)."""
    d = re.sub(r"\s+", " ", str(dicho or "")).strip(" «»\"'.")
    clave = [w for w in norm(cambio).split() if len(w) > 3 or any(c.isdigit() for c in w)]
    if d and len(d) < len(orden) + len(cambio) + 60 and (not clave or any(w[:5] in norm(d) for w in clave)):
        return d
    return f"{orden.rstrip('.')}, {re.sub(r'^que ', '', cambio)}"


def corto(s, n=60):
    s = re.sub(r"\s+", " ", str(s)).strip()
    return s if len(s) <= n else s[:n - 1].rsplit(" ", 1)[0] + "…"
