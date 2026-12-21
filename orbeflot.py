"""12.89: el orbe flotante. Lógica pura (sin ventanas): dónde va el orbe, hacia dónde sale el panel, la forma de la
ventana y las frases para manejarlo.

Coordenadas en píxeles FÍSICOS de Windows (los de GetCursorPos y SetWindowPos); `s` es la escala de la pantalla
(1.0 = 100 %, 1.25 = 125 %…). Las medidas de abajo están en píxeles lógicos y se multiplican por `s`.
Jarvis solo LEE dónde está el puntero: nunca lo mueve.
"""
import math
import re

ORB = 120            # diámetro de la zona del orbe
GAP = 10             # entre el orbe y el panel
PANEL_W = 300        # ancho del panel de la respuesta
WIN_W = ORB + GAP + PANEL_W
WIN_H = 190          # alto de la ventana (el panel cabe en este alto)
PANEL_MIN_H = 64
TETHER = 230         # el orbe no se mueve mientras el puntero esté a menos de esto (así se le puede hacer clic)
OFFSET = 70          # cuando sí te sigue, queda a esta distancia del puntero (abajo a la derecha)
EDGE_PEEK = .42      # modo «borde»: qué parte del orbe se ve cuando está quieto

MODES = ("sigue", "fijo", "borde")
MODE_TEXT = {"sigue": "le sigue a una distancia corta", "fijo": "queda quieto donde lo deje",
             "borde": "espera en el borde derecho y sale cuando le habla"}

COLORS = {             # núcleo, medio, borde
    "aurora": ("#5ef2ff", "#7c5cff", "#c86bff"),
    "violeta": ("#c7a6ff", "#6a3dff", "#ff7ad9"),
    "esmeralda": ("#7dffb0", "#12c2a0", "#2f80ff"),
    "fuego": ("#ffd36e", "#ff7a3d", "#ff3d6e"),
    "rosa": ("#ff9ad8", "#b84dff", "#5ef2ff"),
    "dorado": ("#fff1b0", "#ffc94d", "#ff8a3d"),
}
COLOR_WORDS = {"aurora": "aurora", "azul": "aurora", "cian": "aurora", "celeste": "aurora", "violeta": "violeta",
               "morado": "violeta", "lila": "violeta", "purpura": "violeta", "verde": "esmeralda", "esmeralda": "esmeralda",
               "rojo": "fuego", "naranja": "fuego", "fuego": "fuego", "anaranjado": "fuego", "rosa": "rosa", "rosado": "rosa",
               "fucsia": "rosa", "dorado": "dorado", "oro": "dorado", "amarillo": "dorado"}


# ── la ventana: el orbe a un lado y el panel al otro ────────────────────────────────────────────────────────────
def orb_local(side):
    """Esquina superior izquierda del orbe dentro de la ventana (lógico). side = lado del PANEL: «der» o «izq»."""
    return (0 if side == "der" else PANEL_W + GAP), (WIN_H - ORB) / 2


def panel_local(side, h):
    """Rectángulo del panel dentro de la ventana (lógico): (l, t, r, b), centrado en la altura del orbe."""
    h = max(PANEL_MIN_H, min(WIN_H, h))
    t = (WIN_H - h) / 2
    l = ORB + GAP if side == "der" else 0
    return l, t, l + PANEL_W, t + h


def regions(side, panel_h, show_panel, s=1.0):
    """La forma de la ventana (en sus píxeles físicos): el círculo del orbe y, si hay respuesta, el panel redondeado."""
    ox, oy = orb_local(side)
    out = [("elipse", round(ox * s), round(oy * s), round((ox + ORB) * s), round((oy + ORB) * s), 0)]
    if show_panel:
        l, t, r, b = panel_local(side, panel_h)
        out.append(("redondeado", round(l * s), round(t * s), round(r * s), round(b * s), round(36 * s)))
    return out


def win_pos(cx, cy, side, s=1.0):
    """Dónde poner la ventana para que el CENTRO del orbe quede en (cx, cy)."""
    ox, oy = orb_local(side)
    return round(cx - (ox + ORB / 2) * s), round(cy - (oy + ORB / 2) * s)


def choose_side(cx, area, s=1.0, current="der"):
    """El panel sale a la derecha del orbe si cabe; si no, a la izquierda. area = (l, t, r, b) útil del monitor."""
    need = (ORB / 2 + GAP + PANEL_W) * s
    fits_r, fits_l = cx + need <= area[2], cx - need >= area[0]
    if current == "der" and fits_r or current == "izq" and fits_l:
        return current
    return "der" if fits_r or not fits_l else "izq"


def clamp_center(cx, cy, area, s=1.0, margin=6):
    r = ORB / 2 * s + margin
    return min(max(cx, area[0] + r), area[2] - r), min(max(cy, area[1] + r), area[3] - r)


# ── el movimiento ────────────────────────────────────────────────────────────────────────────────────────────
def follow_target(cursor, center, area, s=1.0, chase=False):
    """Modo «sigue»: mientras el puntero esté cerca, el orbe no se mueve (se le puede hacer clic). Si se aleja,
    el orbe va (y sigue yendo hasta llegar, chase=True) a quedar un poco abajo a la derecha del puntero."""
    if not chase and math.dist(cursor, center) <= TETHER * s:
        return center
    off = OFFSET * s
    tx = cursor[0] + off if cursor[0] + off + ORB / 2 * s <= area[2] else cursor[0] - off
    ty = cursor[1] + off if cursor[1] + off + ORB / 2 * s <= area[3] else cursor[1] - off
    return clamp_center(tx, ty, area, s)


def edge_center(area, cy, s=1.0, out=False):
    """Modo «borde»: pegado al borde derecho; asomado cuando espera y afuera del todo cuando habla o escucha."""
    if out:
        cx = area[2] - ORB / 2 * s - 12 * s
    else:
        cx = area[2] + ORB / 2 * s - ORB * EDGE_PEEK * s
    return cx, min(max(cy, area[1] + ORB / 2 * s), area[3] - ORB / 2 * s)


def step(cur, target, k=.2):
    """Un paso suave hacia el objetivo (se llama ~30 veces por segundo)."""
    dx, dy = target[0] - cur[0], target[1] - cur[1]
    if abs(dx) < .6 and abs(dy) < .6:
        return target
    return cur[0] + dx * k, cur[1] + dy * k


def next_center(center, cursor, area, s, mode, active, hold, saved=None, chase=False):
    """Un paso del orbe. hold: hay un panel abierto (no se mueve en modo «sigue»). active: Jarvis escucha, piensa o
    habla (en modo «borde» sale del todo). chase: ya iba en camino. → (nuevo centro, sigue en camino)."""
    if mode == "fijo":
        target = clamp_center(*(saved or center), area, s)
    elif mode == "borde":
        target = edge_center(area, (saved or center)[1], s, out=active or hold)
    else:
        target = center if hold else follow_target(cursor, center, area, s, chase)
    new = step(center, target, .2 if mode != "sigue" else .16)
    return new, mode == "sigue" and not hold and math.dist(new, target) > 1.5


def area_anchor(mode, cursor, center, saved, s=1.0):
    """Qué monitor manda: en «sigue», el del puntero (el orbe pasa de pantalla con usted); en «fijo», el de donde
    lo dejó; en «borde», el de la parte del orbe que se ve (la que asoma, no la que queda fuera)."""
    if mode == "sigue" or center is None and not saved:
        return cursor
    if mode == "fijo":
        return saved or center
    return (center or saved)[0] - ORB * s, (center or saved)[1]


def start_center(area, s=1.0, saved=None):
    """Dónde aparece el orbe la primera vez: donde lo dejaste o abajo a la derecha."""
    if saved:
        return clamp_center(*saved, area, s)
    return area[2] - (ORB / 2 + 40) * s, area[3] - (ORB / 2 + 40) * s


def parse_pos(txt):
    m = re.fullmatch(r"\s*(-?\d+)\s*,\s*(-?\d+)\s*", str(txt or ""))
    return (int(m.group(1)), int(m.group(2))) if m else None


# ── el texto del panel ───────────────────────────────────────────────────────────────────────────────────────
def bubble_text(text, limit=420):
    """La respuesta como texto corto para el panel: sin dibujos, sin marcas y cortada en una frase completa."""
    try:
        import visual
        text = visual.strip(str(text or ""), readable=False)
    except Exception:                                   # noqa: BLE001
        text = re.sub(r"```.*?(```|$)", " ", str(text or ""), flags=re.S)
    text = re.sub(r"[*_`#>]+", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= limit:
        return text
    cut = text[:limit]
    end = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "))
    return (cut[:end + 1] if end > limit * .5 else cut.rsplit(" ", 1)[0]) + " …"


# ── las frases ───────────────────────────────────────────────────────────────────────────────────────────────
_ORB = r"(?:el\s+)?(?:modo\s+)?orbe(?:\s+flotante)?"
_ON = re.compile(r"^(?:activa|activame|enciende|prende|pon|ponme|muestra|muestrame|mostrar|mostrarme|ensena|ensename|saca|sacame|abre|"
                 r"abreme|trae|traeme|quiero|quiero ver|ver|aparece|que aparezca|haz aparecer|despliega)\s+(?:el\s+|un\s+|tu\s+)?"
                 r"(?:modo\s+)?orbe(?:\s+flotante)?(?P<d3>\s+(?:en\s+)?(?:3\s*d|tres\s+d|tridimensional))?$"
                 r"|^(?:modo\s+)?orbe flotante$|^modo orbe$|^conviertete en (?:un\s+)?orbe(?: flotante)?$"
                 r"|^(?:quiero|pon|ponme) (?:el|un) orbe que me siga$")
_PANEL_OFF = re.compile(r"^(?:solo|solamente|unicamente) (?:el )?orbe(?: solo)?$|^el orbe solo$|^(?:quita|esconde|oculta|sin) (?:el )?(?:recuadro gris|cuadro gris|"
                        r"(?:recuadro|panel|cuadro|texto)(?: gris)? del orbe)$|^que el orbe no muestre (?:las |mis |tus )?respuestas$|^no muestres (?:las )?respuestas en el orbe$")
_PANEL_ON = re.compile(r"^que el orbe muestre (?:las |tus )?respuestas$|^muestra (?:las |tus )?respuestas (?:en|junto al) (?:el )?orbe$"
                       r"|^(?:pon|activa) el panel del orbe$")
_FIG_TIME = re.compile(r"^(?:(?:muestrame|muestra|ensename|ensena|pon|ponme|dibuja|dibujame|forma) )?(?:la )?hora en el orbe$"
                       r"|^que el orbe (?:me )?(?:muestre|diga|dibuje|forme) la hora$|^el orbe con la hora$")
_FIG_WEATHER = re.compile(r"^(?:(?:muestrame|muestra|ensename|ensena|pon|ponme|dibuja|dibujame|forma) )?(?:el )?(?:clima|tiempo) en el orbe$"
                          r"|^que el orbe (?:me )?(?:muestre|diga|dibuje|forme) el clima$|^el orbe con el clima$")
_BIG = re.compile(r"^(?:el )?orbe (?:mas|un poco mas) grande$|^(?:agranda|agrandame|aumenta|haz mas grande|crece) (?:el |al )?orbe$"
                  r"|^(?:pon|ponme|haz) (?:el )?orbe mas grande$")
_SMALL = re.compile(r"^(?:el )?orbe (?:mas|un poco mas) (?:pequeno|chico|chiquito)$|^(?:achica|achicame|reduce|encoge|haz mas pequeno) (?:el |al )?orbe$"
                    r"|^(?:pon|ponme|haz) (?:el )?orbe mas (?:pequeno|chico)$")
_NORMAL = re.compile(r"^(?:el )?orbe (?:de |a su |en su )?tamano normal$|^(?:pon|deja|vuelve) (?:el )?orbe (?:de |a su |en su |al )?tamano normal$")
_SPLIT = re.compile(r"\b(muestra|ensena|pon|saca|abre|trae|activa|quita) me\b")
_OFF = re.compile(rf"^(?:quita|quitame|desactiva|apaga|cierra|oculta|esconde)\s+{_ORB}$|^sin orbe(?: flotante)?$")
_FOLLOW = re.compile(r"^(?:orbe\s+)?(?:sigueme|siguenme)$|^que el orbe me siga$|^orbe sigue (?:al|el) (?:raton|mouse|cursor|puntero)$"
                     r"|^(?:pon|activa)\s+(?:el\s+)?orbe\s+(?:que me siga|en modo seguir)$")
_FOLLOW_BARE = re.compile(r"^(?:sigueme|siguenme)$")
_STILL = re.compile(r"^orbe (?:quieto|fijo)$|^(?:deja|pon)\s+(?:el\s+)?orbe\s+(?:quieto|fijo)$|^(?:orbe\s+)?(?:deja de seguirme|no me sigas)$")
_STILL_BARE = re.compile(r"^(?:deja de seguirme|no me sigas)$")
_EDGE = re.compile(r"^(?:pon\s+|manda\s+|lleva\s+|esconde\s+)?(?:el\s+)?orbe\s+(?:al|en el)\s+borde$|^orbe escondete$")
_COLOR = re.compile(r"^(?:pon\s+(?:el\s+)?orbe|orbe|cambia el color del orbe a|el orbe)\s+(?:de\s+)?(?:color\s+)?(\w+)$")


def parse(t, orb_on=False):
    """→ ("on",) | ("on3d",) | ("off",) | ("panel", bool) | ("figura", "hora"|"clima") | ("tamano", -1|0|1) | ("modo", m) | ("color", c) | None. t ya viene normalizado (sin tildes, minúsculas)."""
    t = re.sub(r"\s+", " ", str(t or "")).strip()
    t = _SPLIT.sub(r"\1me", t)                          # 12.112: el reconocedor a veces separa «muestra me», «pon me»…
    if _OFF.match(t):
        return ("off",)
    if _FIG_TIME.match(t):                              # 12.116: las partículas forman la hora o el clima
        return ("figura", "hora")
    if _FIG_WEATHER.match(t):
        return ("figura", "clima")
    if _BIG.match(t):                                   # 12.116: el tamaño del orbe
        return ("tamano", 1)
    if _SMALL.match(t):
        return ("tamano", -1)
    if _NORMAL.match(t):
        return ("tamano", 0)
    if _PANEL_OFF.match(t):                             # 12.113: el orbe solo, sin el recuadro de la respuesta
        return ("panel", False)
    if _PANEL_ON.match(t):
        return ("panel", True)
    if _FOLLOW.match(t) and (orb_on or not _FOLLOW_BARE.match(t)):
        return ("modo", "sigue")
    if _STILL.match(t) and (orb_on or not _STILL_BARE.match(t)):
        return ("modo", "fijo")
    if _EDGE.match(t):
        return ("modo", "borde")
    m = _COLOR.match(t)
    if m and m.group(1) in COLOR_WORDS:
        return ("color", COLOR_WORDS[m.group(1)])
    m = _ON.match(t)
    if m:
        if m.group("d3"):                                  # 12.112: «muéstrame el orbe 3D» lo abre ya en 3D
            return None if re.match(r"(?:activa|enciende|pon|ponme|prende)\b|quiero (?:el|un)\b", t) else ("on3d",)   # «pon el orbe 3D»: 12.110
        return ("on",)
    return None


__all__ = ["ORB", "GAP", "PANEL_W", "WIN_W", "WIN_H", "TETHER", "OFFSET", "MODES", "MODE_TEXT", "COLORS", "COLOR_WORDS",
           "orb_local", "panel_local", "regions", "win_pos", "choose_side", "clamp_center", "follow_target", "edge_center",
           "step", "next_center", "area_anchor", "start_center", "parse_pos", "bubble_text", "parse"]


SIZE_STEP, SIZE_MIN, SIZE_MAX = .2, .6, 1.8


def next_size(cur, step):
    """El tamaño del orbe tras «más grande» (1), «más pequeño» (-1) o «normal» (0)."""
    if step == 0:
        return 1.0
    try:
        cur = float(cur)
    except (TypeError, ValueError):
        cur = 1.0
    return round(max(SIZE_MIN, min(SIZE_MAX, cur + step * SIZE_STEP)), 2)
