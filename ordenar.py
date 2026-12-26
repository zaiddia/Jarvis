"""12.131: ordenar Descargas o el Escritorio. Lógica pura: a qué carpeta va cada archivo. Nunca borra nada."""
import os
import re
import unicodedata

TIPOS = (("Imágenes", "jpg jpeg png gif webp heic bmp svg tif tiff"), ("Videos", "mp4 mkv mov avi webm m4v"), ("Audio", "mp3 wav ogg m4a aac flac opus"),
         ("Presentaciones", "ppt pptx odp pps ppsx key"), ("Hojas de cálculo", "xls xlsx xlsm ods csv"), ("Documentos", "doc docx odt rtf txt md pages"), ("PDF", "pdf"),
         ("Libros", "epub mobi azw3"), ("Instaladores", "exe msi msix apk dmg appx"), ("Comprimidos", "zip rar 7z tar gz"), ("Código", "py ipynb html js css java c cpp json xml sb3 ino"))
_EXT = {"." + e: n for n, es in TIPOS for e in es.split()}
NO_TOCAR = {".crdownload", ".part", ".partial", ".tmp", ".lnk", ".url", ".ini", ".download", ".opdownload"}
_PIDE = re.compile(r"^(?:jarvis )?(?:ordena|organiza|acomoda|limpia)(?:me)? (?:(?:mis?|las?|el|los) )?(?:carpeta (?:de )?)?(descargas|escritorio)$")
_VUELVE = re.compile(r"^(?:jarvis )?(?:devuelve los archivos(?: a (?:donde|su sitio)(?: estaban)?)?|desordena (?:las )?(?:descargas|(?:el )?escritorio)|deja (?:las descargas|el escritorio) como (?:estaban?|antes))$")


def norm(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]|_", " ", "".join(c for c in t if unicodedata.category(c) != "Mn"))).strip()


def pide(t):
    m = _PIDE.match(t)
    return m.group(1) if m else ""


def vuelve(t):
    return bool(_VUELVE.match(t))


def curso_de(nombre, cursos):
    """El curso que dice el nombre del archivo («Notas 7A.xlsx», «taller_7-a.docx»). Solo si es uno."""
    n = "".join(x for x in unicodedata.normalize("NFD", str(nombre).lower()) if unicodedata.category(x) != "Mn")

    def rx(k):                                          # «7A» también es «7-a», «7_A» o «7°A»; «7 a 8» no
        return re.sub(r"(\d)(?=[a-z])", r"\1[-_°º]?", r"[-_ ]?".join(re.escape(p) for p in norm(k).split()))
    c = [k for k in cursos if norm(k) and re.search(rf"(?<![a-z0-9]){rx(k)}(?![a-z0-9])", n)]
    return c[0] if len(c) == 1 else ""


def planear(archivos, cursos=(), materias=()):
    """archivos: [{"nombre", "bytes", "huella": ""|hash}] en orden de fecha. → [{"nombre", "a": carpeta, "por"}]"""
    out, vistos = [], {}
    for f in archivos:
        base, ext = os.path.splitext(f["nombre"])
        ext = ext.lower()
        if ext in NO_TOCAR or f["nombre"].startswith((".", "~$")) or not ext:
            continue
        h = f.get("huella")
        if h and h in vistos:
            out.append({"nombre": f["nombre"], "a": "Repetidos", "por": f"es igual a «{vistos[h]}»"})
            continue
        if h:
            vistos[h] = f["nombre"]
        c = curso_de(base, cursos)
        tipo = _EXT.get(ext, "Otros")
        if c and tipo not in ("Instaladores", "Comprimidos"):
            out.append({"nombre": f["nombre"], "a": f"Cursos/{c}", "por": "el nombre dice el curso"})
            continue
        n = " " + norm(base) + " "
        m = [x for x in materias if len(norm(x)) > 3 and f" {norm(x)} " in n]
        if len(m) == 1 and tipo not in ("Instaladores", "Comprimidos"):
            out.append({"nombre": f["nombre"], "a": f"Materias/{m[0]}", "por": "el nombre dice la materia"})
        else:
            out.append({"nombre": f["nombre"], "a": tipo, "por": "por el tipo de archivo"})
    return out


def contar(plan):
    r = {}
    for p in plan:
        r[p["a"]] = r.get(p["a"], 0) + 1
    return "; ".join(f"{k}, {v}" for k, v in sorted(r.items(), key=lambda x: -x[1]))


def libre(carpeta, nombre, existe=os.path.exists):
    b, e = os.path.splitext(nombre)
    p, i = os.path.join(carpeta, nombre), 2
    while existe(p):
        p, i = os.path.join(carpeta, f"{b} ({i}){e}"), i + 1
    return p
