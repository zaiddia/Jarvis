"""12.132 (lógica pura): tus formas de trabajo: cómo te gusta cada cosa («mis talleres llevan primero el objetivo»).

Las lecciones (lecciones.py) son reglas generales que van en todas las respuestas. Una forma de trabajo es la receta de UNA clase de
trabajo (talleres, evaluaciones, presentaciones…): solo se usa al hacer eso, mejora con cada corrección y guarda las versiones
anteriores para poder volver atrás. Lo que Jarvis deduce de una corrección se guarda solo si lo apruebas.
"""
import datetime
import json
import os
import re
import threading
import unicodedata

_lock = threading.RLock()
_path = None
data = {}                           # tipo → {"reglas": […], "antes": [[…], …], "fecha", "usos"}
MAX_REGLAS, MAX_ANTES = 12, 6
# tipo: (cómo se dice en plural, con artículo, expresión que lo reconoce)
TIPOS = {
    "taller": ("los talleres", r"taller(?:es)?|guias? de ejercicios"),
    "quiz": ("las evaluaciones", r"quiz(?:es|zes)?|quices|evaluacion(?:es)?|examen(?:es)?|previas?|parcial(?:es)?"),
    "plan": ("los planes de clase", r"plan(?:es)? de clases?|planeador(?:es)?|planeacion(?:es)?"),
    "guia": ("las guías", r"guias?(?: de (?:aprendizaje|estudio))?"),
    "rubrica": ("las rúbricas", r"rubricas?"),
    "presentacion": ("las presentaciones", r"presentacion(?:es)?|diapositivas|power ?points?"),
    "circular": ("las circulares", r"circular(?:es)?"),
    "correo": ("los correos", r"correos?|emails?"),
    "acta": ("las actas", r"actas?"),
    "informe": ("los informes", r"informes?"),
    "resumen": ("los resúmenes", r"resumen(?:es)?"),
    "historieta": ("las historietas", r"historietas?|comics?"),
    "tabla": ("las tablas de Excel", r"(?:tablas?|hojas?|planillas?) (?:de|en) (?:excel|calculo)|exceles?"),
    "archivos": ("los trabajos con archivos", r"trabajos con archivos|archivos nuevos"),
}
_KINDS = {"saber": "quiz", "evaluacion": "quiz", "planeador": "plan", "powerpoint": "presentacion", "excel": "tabla", "csv": "tabla"}


def norm(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return re.sub(r"\s+", " ", "".join(c for c in t if unicodedata.category(c) != "Mn")).strip()


def configure(config_dir):
    global _path
    _path = os.path.join(config_dir, "formas.json")
    try:
        with open(_path, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        d = {}
    with _lock:
        data.clear()
        for k, v in (d.items() if isinstance(d, dict) else ()):
            if k in TIPOS and isinstance(v, dict) and isinstance(v.get("reglas"), list):
                data[k] = {"reglas": [str(x)[:220] for x in v["reglas"]][:MAX_REGLAS], "antes": [a for a in v.get("antes") or [] if isinstance(a, list)][-MAX_ANTES:],
                           "fecha": str(v.get("fecha") or ""), "usos": int(v.get("usos") or 0)}


def save():
    if not _path:
        return
    try:
        os.makedirs(os.path.dirname(_path), exist_ok=True)
        with open(_path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(_path + ".tmp", _path)
    except OSError:
        pass


def tipo_de(texto):
    """La clase de trabajo de la que habla una frase (la que se nombra primero). → tipo o ""."""
    if texto in TIPOS or texto in _KINDS:
        return _KINDS.get(texto, texto)
    t, best = norm(texto), (10 ** 6, 0, "")
    for k, (_n, rx) in TIPOS.items():
        m = re.search(rf"\b(?:{rx})\b", t)
        if m:
            best = min(best, (m.start(), -len(m.group(0)), k))
    return best[2]


def limpia(regla):
    r = re.sub(r"\s+", " ", str(regla or "")).strip(" .,;:-")
    return (r[:1].upper() + r[1:])[:220]


def poner(tipo, reglas):
    """Deja estas reglas como la forma de hacer ese trabajo y guarda la versión anterior. → True si cambió algo."""
    rs, vistos = [], set()
    for r in reglas:
        r = limpia(r)
        if len(r.split()) >= 2 and norm(r) not in vistos:
            vistos.add(norm(r))
            rs.append(r)
    if tipo not in TIPOS or not rs:
        return False
    with _lock:
        d = data.get(tipo)
        if d and d["reglas"] == rs[:MAX_REGLAS]:
            return False
        antes = (d["antes"] + [d["reglas"]])[-MAX_ANTES:] if d else [[]]
        data[tipo] = {"reglas": rs[:MAX_REGLAS], "antes": antes, "fecha": datetime.date.today().isoformat(), "usos": d["usos"] if d else 0}
        save()
    return True


def sumar(tipo, regla):
    return poner(tipo, reglas(tipo) + [regla])


def reglas(tipo):
    return list(data.get(tipo, {}).get("reglas") or [])


def volver(tipo):
    """Regresa a la versión anterior. → las reglas que quedan, o None si no hay a cuál volver."""
    with _lock:
        d = data.get(tipo)
        if not d or not d["antes"]:
            return None
        rs = d["antes"].pop()
        if rs:
            d["reglas"] = rs
        else:
            data.pop(tipo)
        save()
        return rs


def olvidar(tipo):
    with _lock:
        ok = data.pop(tipo, None) is not None
        if ok:
            save()
        return ok


def contexto(texto, tipo=""):
    """Lo que se le agrega a la IA cuando va a hacer un trabajo de esa clase."""
    k = tipo_de(tipo) if tipo else tipo_de(texto)
    rs = reglas(k)
    if not rs:
        return ""
    with _lock:
        data[k]["usos"] += 1
    return f"\nCómo hace el usuario {TIPOS[k][0]} (síguelo siempre, salvo que este pedido diga otra cosa): " + " ".join(f"({i}) {r}." for i, r in enumerate(rs, 1)) + "\n"


# ============================================================================ LO QUE SE DICE
_ALT = "|".join(rx for _n, rx in TIPOS.values())
_ENSENA = re.compile(rf"^(?:jarvis[\s,]+)?(?:aprende|recuerda|guarda) (?:como|la forma (?:en|de) (?:que )?|mi forma de) ?(?:hago|hacer|me gustan|quiero) (?:los |las |mis )?({_ALT})\s*[:,]\s*(.{{5,}})$")
_MIS = re.compile(rf"^(?:jarvis[\s,]+)?(?:no,? )?(?:asi no,? )?(?:mis|los|las|todos mis|todas mis) ({_ALT}) (?:siempre )?((?:llevan|van con|tienen que|deben|empiezan|terminan|siempre|nunca|no llevan|los quiero|las quiero|se hacen)\b.{{3,}})$")
_LISTA = re.compile(r"^(?:jarvis\s+)?(?:(?:cuales son |que |muestrame |dime )?(?:mis )?formas de trabajo(?: tienes| conoces| aprendiste)?|que recetas de trabajo tienes)$")
_COMO = re.compile(rf"^(?:jarvis\s+)?como te ensene a hacer (?:los |las |mis )?({_ALT})$")
_OLVIDA = re.compile(rf"^(?:jarvis\s+)?olvida (?:como (?:hago|te ensene a hacer)|mi forma de hacer) (?:los |las |mis )?({_ALT})$")
_VUELVE = re.compile(rf"^(?:jarvis\s+)?vuelve a (?:la|mi) forma anterior de (?:hacer )?(?:los |las |mis )?({_ALT})$")


def _original(texto, trozo):
    """El mismo final de la frase, con sus tildes y mayúsculas."""
    o = re.sub(r"\s+", " ", str(texto)).strip()
    return o[len(o) - len(trozo):] if len(norm(o)) == len(o) and norm(o).endswith(trozo) else trozo


def orden(texto):
    """→ ("ensena"|"corrige", tipo, regla) · ("lista",) · ("como"|"olvida"|"vuelve", tipo) · None"""
    crudo = re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(texto))).strip(" .¡!¿?")
    t = norm(crudo)
    m = _ENSENA.match(t)
    if m:
        return "ensena", tipo_de(m.group(1)), limpia(_original(crudo, m.group(2)))
    m = _MIS.match(t)
    if m and not re.search(r"^llevan .*\b(?:dias?|semanas?|mes(?:es)?|tiempo|rato|horas?|retraso)\b", m.group(2)) and not str(texto).strip().endswith("?"):
        return "corrige", tipo_de(m.group(1)), limpia(_original(crudo, m.group(2)))
    if _LISTA.match(t):
        return ("lista",)
    for rx, k in ((_COMO, "como"), (_OLVIDA, "olvida"), (_VUELVE, "vuelve")):
        m = rx.match(t)
        if m:
            return k, tipo_de(m.group(1))
    return None


def prompt_corregir(tipo, pedido, respuesta, correccion):
    ya = "\n".join(f"- {r}" for r in reglas(tipo)) or "(ninguna)"
    return (f"Un asistente le hizo al usuario un trabajo ({TIPOS[tipo][0]}) y el usuario lo corrigió. Decide qué aprender.\n"
            f"Pedido: «{str(pedido)[:400]}»\nRespuesta del asistente: «{str(respuesta)[:600]}»\nCorrección: «{str(correccion)[:400]}»\n"
            f"Reglas que ya tiene para {TIPOS[tipo][0]}:\n{ya}\n"
            f"- Si la corrección dice cómo le gusta al usuario ese trabajo, devuelve en «reglas» la lista COMPLETA ya mejorada: conserva las que siguen valiendo, cambia la que contradiga y agrega la nueva. "
            "Cada una corta, concreta y general (sirve para otros temas y cursos). No inventes gustos que no dijo.\n"
            "- Si es una regla que vale para todo lo que haga el asistente, déjala en «leccion» (máximo 25 palabras) y «reglas» vacía.\n"
            "- Si solo sirve para este caso (cambiar el tema, el curso, un dato), deja las dos vacías.\n"
            'Devuelve SOLO JSON: {"reglas": ["…"], "leccion": ""}')


def cambios(tipo, nuevas):
    """Para mostrarte qué cambia antes de aprobar. → (agrega, quita)"""
    a, b = {norm(limpia(x)): limpia(x) for x in reglas(tipo)}, {norm(limpia(x)): limpia(x) for x in nuevas if limpia(x)}
    return [v for k, v in b.items() if k not in a], [v for k, v in a.items() if k not in b]
