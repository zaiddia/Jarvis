"""12.124: las manos de Jarvis en los programas de Windows. Lógica pura (qué botón es y si hace falta permiso).

Idea tomada de ITACHI (github.com/techgptoffical/ITACHI, licencia MIT), escrita de nuevo para Jarvis: Windows describe cada
botón y cada campo (UI Automation), así que se pulsa el botón de verdad y no unas coordenadas. Con dos iguales, se pregunta.
"""
import re

import agenteweb as AW

norm = AW.norm
# Lo que llega a otras personas, cuesta o no se deshace: siempre con tu «sí», aunque lo hayas dicho.
GRAVE = re.compile(r"\b(?:envi\w*|send|submit|public\w*|post|compart\w*|elimin\w*|borr\w*|delete|remove|suprimir|quitar|vaciar|formatear|format|instal\w*|"
                   r"desinstal\w*|install|uninstall|transfer\w*|firm\w*|sign|restablecer|reset|restaurar|sobrescribir|reemplazar|replace|overwrite|"
                   r"no guardar|don t save|descart\w*|discard|autoriz\w*|permitir|allow|aceptar terminos|radicar|cerrar sesion|sign out|apagar|reiniciar|"
                   r"deshabilitar|desactivar|darse de baja|finalizar tarea|end task|ejecutar de todos modos)\b")
PROTEGIDOS = {"consent", "credentialuibroker", "logonui", "lockapp", "1password", "bitwarden", "keepass", "keepassxc", "securityhealthsystray", "sechealthui",
              "windowssecurity", "easyanticheat", "beservice", "regedit"}
_RELLENO = {"el", "la", "los", "las", "de", "del", "en", "un", "una", "boton", "opcion", "que", "dice", "a", "y", "por", "favor", "mi"}
TECLAS = {"enter", "intro", "escape", "esc", "tab", "tabulador", "espacio", "control", "alt", "shift", "mayuscula", "suprimir", "play", "pausa"}


def encaja(dicho, nombre):
    """Qué tan bien describe lo que dijiste al botón, de 0 a 1."""
    a, b = norm(dicho), norm(nombre)
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    ws = [w for w in a.split() if w not in _RELLENO] or a.split()
    hs = b.split()
    got = 0.0
    for w in ws:
        got += max((1.0 if w == h else 0.9 if len(w) > 3 and len(h) > 3 and (h.startswith(w) or w.startswith(h)) else 0.0) for h in hs)
    return round(0.85 * got / len(ws) + 0.13 * min(1.0, len(ws) / len(hs)), 3)


def escoger(items, dicho):
    """items: [{"nombre", "tipo", "x", "y", …}] → ("uno", item) | ("varios", [items]) | ("nada", [])."""
    m = re.search(r"\b(?:el |la )?(primer|segund|tercer|cuart|ultim)[oa]?\b", norm(dicho))
    if m and not any(encaja(dicho, i["nombre"]) >= 0.72 for i in items):
        dicho = norm(dicho).replace(m.group(0), " ").strip()      # «el segundo eliminar» → el segundo de los «eliminar»
    con = sorted(((encaja(dicho, i["nombre"]), i) for i in items), key=lambda t: -t[0])
    con = [(s, i) for s, i in con if s >= 0.72]
    if not con:
        return "nada", []
    top = [i for s, i in con if con[0][0] - s < 0.03]
    vistos, uniq = set(), []
    for i in sorted(top, key=lambda i: (i["y"], i["x"])):
        k = (i["x"] // 4, i["y"] // 4)
        if k not in vistos:
            vistos.add(k)
            uniq.append(i)
    if len(uniq) == 1:
        return "uno", uniq[0]
    if m:
        n = {"primer": 0, "segund": 1, "tercer": 2, "cuart": 3, "ultim": len(uniq) - 1}[m.group(1)]
        if n < len(uniq):
            return "uno", uniq[n]
    return "varios", uniq


def permiso(item):
    """"ok" · "permiso" · "tuyo" (pagos y claves: eso lo haces tú)."""
    n = norm(item.get("nombre"))
    if item.get("clave") or AW.PAGAR.search(n):
        return "tuyo"
    return "permiso" if GRAVE.search(n) else "ok"


_PRESS = re.compile(r"^(?:jarvis[, ]+)?(?:pulsa|presiona|oprime|haz clic en|hazle clic a|dale clic (?:a|en)|da clic en|clic en)\s+(.+?)\s*$", re.I)
_TYPE = re.compile(r"^(?:jarvis[, ]+)?(?:escribe|digita)\s+[«\"“]?(.+?)[»\"”]?\s+en\s+(?:el|la)\s+(?:campo|casilla|cuadro|recuadro)\s+(?:de\s+)?(.+?)\s*$", re.I)
_LIST = re.compile(r"^(?:jarvis\s+)?(?:que|cuales) botones (?:hay|tiene|tengo|ves)(?: (?:en|esta) .+)?$")


def orden(text, t):
    """→ ("pulsar", qué) · ("escribir", texto, campo) · ("listar",) · None."""
    if _LIST.match(t):
        return ("listar",)
    m = _TYPE.match(text.strip())
    if m:
        return "escribir", m.group(1), m.group(2)
    m = _PRESS.match(text.strip())
    if not m:
        return None
    q = re.sub(r"^(?:el|la|los|las)\s+", "", m.group(1).strip(" .«»\""), flags=re.I)
    q = re.sub(r"^(?:bot[oó]n|opci[oó]n|pesta[ñn]a|casilla|enlace|men[uú])\s+(?:de\s+|que dice\s+)?", "", q, flags=re.I).strip(" «»\"")
    if not q or (set(norm(q).split()) <= TECLAS | {"mas", "la", "tecla"}) or re.match(r"^(?:la )?tecla\b|^(?:control|ctrl|alt|shift|windows)\b", norm(q)):
        return None                                    # «presiona enter»: eso es una tecla
    return "pulsar", q
