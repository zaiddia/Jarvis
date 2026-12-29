"""12.152 (lógica pura): «muéstramelo», «quiero ver el video que hiciste», «¿dónde quedó?»: enseñar lo último que se hizo.

Entiende qué se pide (qué clase de cosa, si es la de Antigravity, de qué tema) y escoge el archivo. Solo páginas, documentos, imágenes, videos y audios:
nunca un programa.
"""
import os
import re

import maneras

CLASES = {"video": (".mp4", ".mov", ".webm", ".mkv", ".m4v", ".avi", ".gif"), "imagen": (".png", ".jpg", ".jpeg", ".webp", ".svg", ".gif"),
          "audio": (".mp3", ".wav", ".m4a", ".ogg"), "pagina": (".html", ".htm"), "presentacion": (".pptx", ".html"),
          "documento": (".docx", ".pdf", ".xlsx", ".csv", ".txt", ".md", ".pptx")}
SEGURO = tuple(sorted({e for v in CLASES.values() for e in v}))
_NOMBRES = {"video": "videos?|videito|videico|videitos?|clips?|pelis?|peliculas?|cortos?|cortometrajes?|documental(?:es)?|animacion(?:es)?|tutorial(?:es)?|grabacion",
            "imagen": "imagen(?:es)?|fotos?|fotografias?|dibujos?|ilustracion(?:es)?|afiches?|posters?|logos?|infografias?|historietas?|comics?",
            "audio": "audios?|podcast|radionovela|cancion(?:es)?", "pagina": "paginas?(?: web)?|webs?|juegos?|sitio(?: web)?|quiz interactivo",
            "presentacion": "presentacion(?:es)?|diapositivas?|powerpoint", "documento": "documentos?|word|pdf|excel|informe|taller|guia|quiz|examen|carta|circular|acta",
            "": "archivos?|trabajos?|proyectos?|resultados?|cosas?"}
_COSA = "|".join(f"(?P<k{i}>{r})" for i, r in enumerate(_NOMBRES.values()))
_VERBO = r"(?:muestra|ensena|abre|reproduce|pon|proyecta|corre|lanza|mira)(?:me|nos|les)?"
_PRO = re.compile(r"^(?P<v>muestra|ensena|abre|reproduce|pon|mira)(?:me|nos|les)?(?:lo|la|los|las)(?: (?:aqui|ya|ahora|otra vez|de nuevo|completo|completa|rapido|en (?:la )?pantalla(?: completa)?|a ver))*$|"
                  r"^(?:muestra|ensena)(?:me|nos)?(?: (?:ya|ahora|a ver|aqui))*$|^(?:dale|da|ponle) (?:play|reproducir)$|^a ver(?:lo|la)?$|^(?:a )?verlo$")
_HIZO = r"(?:hiciste|hizo|creaste|creo|creastes|hicieron|crearon|generaste|genero|generaron|hicimos|armaste|armo|me hiciste|me hizo|me creaste|me creo|acabas? de (?:hacer|crear|generar|terminar)|termino|terminaste|te pedi|le pedi|te mande a hacer|quedo|preparaste|sacaste|produjo)"
_ANTI = r"(?:google )?anti ?gravity"
_OBJ = re.compile(rf"^{_VERBO} (?:(?P<ult>(?:el|la|los|las) (?:ultim[oa]s?|nuev[oa]s?|mism[oa]))|el|la|los|las|mi|mis|ese|esa|este|esta|un|tu) (?:(?P<ult2>ultim[oa]|nuev[oa]) )?(?:{_COSA})\b(?P<r>.*)$")
_SOLO = re.compile(rf"^{_VERBO} (?:{_COSA})(?P<r>)$")                      # «ver video»
_LOQUE = re.compile(rf"^{_VERBO} (?:lo|el|la) (?:ultimo |ultima )?(?:que {_HIZO}|de {_ANTI}|resultado|ultimo)\b(?P<r>.*)$")
_DONDE = re.compile(rf"^(?:y )?(?:en )?donde (?:me |lo |la )?(?:esta|quedo|quedaron|estan|dejaste|guardaste|dejo|guardo|pusiste|quedo guardad[oa]|esta guardad[oa]|encuentro|veo)(?: guardad[oa])?(?: (?:el|la|los|las|mi|ese|esa) (?:ultim[oa] )?(?:{_COSA})\b(?P<r>.*))?$")
_YEL = re.compile(rf"^y (?:el|la|mi) (?:{_COSA})\b(?P<r>.*)$")
_FUERA = re.compile(r"\b(?:youtube|internet|google|drive|whatsapp|telegram|correo|proyector|tablero|televisor|tele|tv|celular|classroom|camara|netflix|spotify|tiktok|navegador|web de|flow|lovable|escenas|https?)\b")
_RELL = re.compile(rf"\b(?:que|de|del|con|por|sobre|la|el|los|las|lo|un|una|ya|me|te|le|se|y|en|pantalla|completa|ahora|aqui|otra|vez|nuevo|recien|jarvis|hecho|hecha|creado|creada|terminado|terminada|listo|lista|junto|ayer|hoy|{_HIZO}|{_ANTI})\b")


def _clase(m):
    for i, k in enumerate(_NOMBRES):
        if m.groupdict().get(f"k{i}"):
            return k, m.group(f"k{i}")
    return None, ""


def pide(texto):
    """→ {"clase": "video"|…|"" (cualquiera), "anti", "propio", "tema": [palabras], "donde", "pronombre"} · None"""
    t0 = maneras.norm(texto)
    for t in [t0] + [maneras.norm(v) for v in maneras.variantes(texto)]:
        r = _pide(t)
        if r:
            return r
    return None


def _pide(t):
    anti = bool(re.search(rf"\b{_ANTI}\b", t))
    if _FUERA.search(re.sub(rf"\b{_ANTI}\b", "", t)):
        return None
    if _PRO.match(t):
        return {"clase": "", "anti": False, "propio": True, "tema": [], "donde": False, "pronombre": True, "nombre": ""}
    m = _LOQUE.match(t)
    if m:
        return {"clase": "", "anti": anti, "propio": True, "tema": _tema(m.group("r")), "donde": False, "pronombre": False, "nombre": ""}
    m = _OBJ.match(t) or _SOLO.match(t)
    donde = False
    if not m:
        m = _DONDE.match(t)
        donde = bool(m)
    if not m:
        m = _YEL.match(t)
    if not m:
        return None
    k, nombre = _clase(m)
    r = m.group("r") or ""
    if donde and k is None:
        return {"clase": "", "anti": anti, "propio": True, "tema": [], "donde": True, "pronombre": True, "nombre": ""}
    propio = anti or bool(re.search(rf"\b{_HIZO}\b", r)) or any(m.groupdict().get(x) for x in ("ult", "ult2")) or bool(re.search(r"\b(?:recien|hech[oa]|cread[oa]) ?", r))
    if nombre in ("word", "excel", "powerpoint", "guia", "resultado", "resultados", "grabacion") and not propio:
        return None                                                      # «ábreme el Excel» es el programa
    return {"clase": k or "", "anti": anti, "propio": propio, "tema": _tema(r), "donde": donde, "pronombre": False, "nombre": nombre}


def _tema(r):
    return [w for w in _RELL.sub(" ", r or "").split() if len(w) > 2]


def sirve(ruta, clase):
    return ruta.lower().endswith(CLASES.get(clase) or SEGURO)


def con_tema(ruta, tema, base=""):
    """¿El nombre del archivo o de su carpeta habla de eso? Vale el singular y el plural."""
    try:
        r = os.path.relpath(ruta, base) if base else ruta
    except ValueError:
        r = ruta
    n = re.sub(r"[_\-./\\]", " ", maneras.norm(r.replace(os.sep, " ")))
    return all(re.search(rf"\b{re.escape(re.sub('(?:es|s)$', '', w))}", n) for w in tema)


_SALTA = {"clips", "fotos", "tomas", "node_modules", "__pycache__", "partes", "tmp", "work"}


def recientes(carpeta, limite=6000):
    """Los archivos que se pueden enseñar, del más nuevo al más viejo. → [(hora, ruta)] (sin las piezas sueltas de las películas)"""
    out, n = [], 0
    for d, subs, fs in os.walk(carpeta):
        subs[:] = [s for s in subs if s.lower() not in _SALTA and not s.startswith(".")]
        for f in fs:
            n += 1
            if f.lower().endswith(SEGURO) and not f.startswith((".", "~")) and ".parte." not in f:
                p = os.path.join(d, f)
                try:
                    out.append((os.path.getmtime(p), p))
                except OSError:
                    pass
        if n > limite:
            break
    return sorted(out, reverse=True)
