"""12.159 (lógica pura): mientras escribes, ¿qué conviene usar para ese trabajo? Una sola pista corta: la IA (de las que ya tienes) y la
herramienta de Jarvis que mejor lo hace. Si no hay nada mejor que lo de siempre, no dice nada."""
import re

import manos as MN

# (clave, cómo se llama, qué frases, IA en orden de preferencia)
_T = (
    ("codigo", "programar", r"\b(?:pagina web|sitio web|html|css|javascript|python|codigo|programa que|script|app (?:web|que|para)|aplicacion (?:web|que|para)|arduino|juego (?:en|de|para) (?:html|navegador|clase)|macro|sql)\b",
     ("anthropic", "chatgpt", "deepseek", "kimi", "mistral", "gemini")),
    ("video", "un video", r"\b(?:video|cortometraje|corto animado|animacion|pelicula|documental)\b(?!.*\byoutube\b)", ()),
    ("imagen", "una imagen", r"\b(?:imagen|dibujo|ilustracion|logo|afiche|poster|infografia|fotografia|foto realista)\b", ()),
    ("decidir", "decidir", r"\b(?:me conviene|conviene mas|que es mejor|cual es mejor|cual me recomiendas|vale la pena|ventajas y desventajas|pros y contras|que harias)\b", ()),
    ("investigar", "investigar", r"\b(?:estado del arte|antecedentes|marco teorico|con fuentes|citas|bibliografia|estudios sobre|estadisticas (?:de|sobre)|que dicen los estudios)\b", ("gemini", "anthropic", "chatgpt")),
    ("razonar", "razonar paso a paso", r"\b(?:demuestra|demostracion|problema de (?:logica|probabilidad|fisica|optimizacion|estadistica|quimica)|acertijo|paso a paso (?:el|este|la)|analiza a fondo)\b", ("anthropic", "deepseek", "chatgpt", "gemini", "xai")),
    ("grafica", "graficar", r"\b(?:grafica(?:r)? (?:de )?(?:la |una )?(?:funcion|parabola|recta)|f ?\(x\))\b", ()),
    ("largo", "un texto largo", r"\b(?:articulo|ensayo|capitulo|cartilla|modulo|unidad didactica|proyecto pedagogico|informe completo|libro)\b", ("anthropic", "gemini", "chatgpt", "mistral")),
    ("documento", "un documento", r"\b(?:word|excel|powerpoint|presentacion|diapositivas|plantilla|formato|circular|acta)\b", ()),
)
TRABAJOS = tuple((k, n, re.compile(rx), ia) for k, n, rx, ia in _T)
_PIDE = re.compile(r"\b(?:haz|hazme|hacer|haga|crea|creame|crear|genera|generame|escribe|escribeme|escribir|redacta|redactar|prepara|preparame|preparar|disena|disename|disenar|dibuja|dibujame|arma|armame|necesito|quiero|quisiera|podrias|puedes|"
                   r"programa|desarrolla|elabora|construye|resuelve|explica|analiza|busca|grafica|graficar|demuestra|dame|ayudame)\b")
# ya pidió la herramienta por su nombre: no hay nada que sugerir
_YA = re.compile(r"\b(?:antigravity|estudio|consejo|encargate|investiga a fondo|piensa a fondo|flow|graficadora|generador|superagente|abre|abrir|muestra|muestrame|cierra|borra|recuerdame|usa(?:ndo)? (?:gemini|claude|chatgpt|groq|mistral|deepseek))\b")
_VARIAS = re.compile(r"(?:,| y (?:luego|despues|tambien)?| luego | despues )\s*(?:haz|crea|busca|prepara|escribe|genera|manda|envia|guarda|dime|resume)")


def trabajo(texto):
    """→ clave del trabajo o "" (saludos, órdenes cortas, lo que Jarvis ya hace solo)."""
    n = MN.norm(texto)
    if len(n) < 12 or len(n.split()) < 3 or _YA.search(n):
        return ""
    if len(_VARIAS.findall(", " + n)) >= 2 and len(n) > 40:
        return "varias"
    for k, _n, rx, _ia in TRABAJOS:
        if rx.search(n) and (k in ("decidir", "investigar", "razonar") or _PIDE.search(n)):
            return k
    return ""


def _limpio(texto):
    return re.sub(r"^\s*jarvis[, ]+", "", str(texto).strip(), flags=re.I).strip(" .")


def herramienta(k, texto, antigravity=False):
    """(lo que dice el botón, la orden que se envía) o None. Todas las órdenes existen en Jarvis."""
    x = _limpio(texto)
    if k == "codigo":
        return ("Con Antigravity", f"pídele a antigravity: {x}") if antigravity else ("Estudio de código", "abre el estudio de código")
    if k == "imagen":
        return ("Con Antigravity", f"pídele a antigravity: {x}") if antigravity and re.search(r"realista|foto", MN.norm(x)) else ("Estudio creativo", "abre el estudio creativo")
    return {"video": ("Estudio de video", "abre el estudio de video"), "documento": ("Generador de documentos", "abre el generador de documentos"),
            "decidir": ("Preguntar a varias IA", f"consulta al consejo: {x}"), "investigar": ("Investigar a fondo", f"investiga a fondo {x}"),
            "razonar": ("Pensarlo a fondo", f"piensa a fondo: {x}"), "grafica": ("Graficadora", "abre la graficadora"),
            "varias": ("Encargárselo todo", f"encárgate de esto: {x}")}.get(k)


def mejor_ia(k, elegida, listas):
    """La IA que conviene más que la tuya para ese trabajo, entre las que están listas; "" si la tuya ya es de las buenas."""
    orden = next((ia for q, _n, _rx, ia in TRABAJOS if q == k), ())
    if not orden or elegida in orden[:2] and elegida in listas:
        return ""
    p = next((p for p in orden if p in listas), "")
    if not p or p == elegida or elegida in listas and elegida in orden and orden.index(elegida) <= orden.index(p):
        return ""
    return p


def consejo(texto, elegida, listas, nombres, antigravity=False, calladas=()):
    """→ {"k", "para", "ia": {"id", "nombre"} o None, "util": {"t", "orden"} o None} o None"""
    k = trabajo(texto)
    if not k or k in calladas:
        return None
    ia = mejor_ia(k, elegida, listas)
    h = herramienta(k, texto, antigravity)
    if not ia and not h:
        return None
    para = "varias tareas" if k == "varias" else next(n for q, n, _r, _i in TRABAJOS if q == k)
    return {"k": k, "para": para, "ia": {"id": ia, "nombre": nombres.get(ia, ia)} if ia else None, "util": {"t": h[0], "orden": h[1]} if h else None}


_J = r"^(?:jarvis )?(?:por favor )?"
_NO = re.compile(_J + r"(?:no (?:me )?(?:sugieras|des sugerencias|muestres sugerencias|recomiendes)(?: (?:mas|que usar|herramientas|sobre que usar|de que usar|que ia usar))*|(?:quita|apaga|desactiva) (?:las )?sugerencias(?: (?:de|sobre) que usar)?)$")
_SI = re.compile(_J + r"(?:(?:sugiereme|recomiendame|dime) (?:siempre )?que (?:usar|ia usar|herramienta usar)(?: para cada (?:trabajo|cosa|tarea))?|(?:activa|enciende|pon) (?:las )?sugerencias(?: (?:de|sobre) que usar)?)$")
_CUAL = re.compile(_J + r"(?:que|cual) (?:ia|inteligencia artificial|herramienta) (?:me conviene|conviene|es mejor|uso|debo usar|me recomiendas)(?: usar)? para (?P<x>.{4,120})$")


def orden(texto):
    """→ ("si",) · ("no",) · ("cual", para qué) · None"""
    n = MN.norm(texto)
    if _NO.match(n):
        return ("no",)
    if _SI.match(n):
        return ("si",)
    m = _CUAL.match(n)
    return ("cual", m.group("x")) if m else None


BUENA_PARA = {"gemini": "imágenes y textos largos", "groq": "respuestas al instante", "anthropic": "programar y redactar", "chatgpt": "de todo un poco", "deepseek": "programar y razonar",
              "mistral": "redactar y programar", "nvidia": "modelos grandes", "openrouter": "muchos modelos", "xai": "temas de hoy", "kimi": "programar", "zai": "programar"}

__all__ = ["TRABAJOS", "BUENA_PARA", "trabajo", "herramienta", "mejor_ia", "consejo", "orden"]
