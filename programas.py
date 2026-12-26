"""12.132 (lógica pura): programas a la medida. La IA escribe un programa corto que trabaja con tus archivos.

«Une estos 20 Excel», «cámbiales el nombre a estas fotos por la fecha», «saca las páginas 3 a 8 de cada PDF». El programa lo escribe
una IA, así que se trata como algo de afuera, con dos barreras:
  1. Antes de correr se revisa: solo instrucciones de cálculo y las herramientas de abajo. Nada de abrir archivos por su cuenta,
     importar otras cosas, ni nombres que empiecen por «_».
  2. Corre en otro proceso que solo tiene COPIAS de tus archivos y una carpeta para dejar resultados. Ese proceso tiene cerrados
     internet, los demás programas y las otras carpetas, y se corta si tarda o gasta mucha memoria.
La IA no ve el contenido: recibe los nombres de los archivos, los títulos de las columnas y qué clase de datos hay.
"""
import ast
import io
import json
import os
import re
import sys
import unicodedata

TIMEOUT = 90
MAX_CODE = 9000
MAX_OUT = 6000
MAX_FILES = 300
MAX_IN = 400_000_000
MAX_SALIDA = 400_000_000
IMG = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff")
LEE = IMG + (".xlsx", ".csv", ".docx", ".pdf", ".txt", ".md", ".json", ".pptx")
ESCRIBE = (".xlsx", ".csv", ".docx", ".pdf", ".txt", ".md", ".json", ".pptx") + IMG


def norm(text):
    t = unicodedata.normalize("NFD", str(text or "").lower())
    return re.sub(r"\s+", " ", "".join(c for c in t if unicodedata.category(c) != "Mn")).strip()


# ============================================================================ QUÉ SE PIDE
_VERBOS = (r"une|unir|unas|junta\w*|combina\w*|fusiona\w*|separa\w*|divide\w*|renombra\w*|cambia(?:les?|r)?(?: el| los)? nombres?|cambiales? el nombre|convierte\w*|"
           r"extrae\w*|filtra\w*|cuenta\w*|cruza\w*|reduce\w*|achica\w*|gira\w*|numera\w*|clasifica\w*|agrupa\w*|suma\w*|promedia\w*|limpia\w*|consolida\w*")
_COSAS = r"(?:archivos|exceles?|excel|hojas? de calculo|pdfs?|fotos|imagenes|csvs?|planillas|words?|documentos(?: de word)?|tablas|listados)"
_CUALES = r"(?:estos|estas|esos|esas|todos los|todas las|los|las|mis|\d{1,3}|este|esta|ese|esa|cada)"
_RX = re.compile(rf"\b(?:{_VERBOS})\b.{{0,40}}?\b{_CUALES}\s+(?:(?:\d{{1,3}}|dos|tres|cuatro|cinco|seis|siete|ocho|diez|veinte)\s+)?{_COSAS}\b")
_EXPL = re.compile(r"^(?:(?:haz|haga|hazlo|resuelve\w*|hazme) (?:esto )?con un programa|procesa (?:estos|esos|los|mis) archivos|"
                   r"(?:haz|escribe|crea)(?:me)? un programa que (?:lea|una|junte|tome|procese|renombre|convierta|separe) (?:estos|esos|los|mis))\b[\s:,]*")
_VER = re.compile(r"^(?:muestrame|ensename|ver|dame) (?:el )?(?:programa|codigo) (?:que (?:hiciste|escribiste|usaste)(?: con (?:mis|los) archivos)?|de (?:mis|los) archivos)$")
_NO = re.compile(r"\b(?:borra\w*|elimina\w*|envia\w*|manda\w*|sube\w*|imprime\w*|que es|como se|como puedo|explica\w*|cuentame|cuanto cuesta)\b")


def pide(t):
    """¿Pide trabajar con varios archivos? t: normalizado."""
    t = re.sub(r"^jarvis\s+", "", norm(t))
    return bool(_EXPL.match(t) or (_RX.search(t) and not _NO.search(t) and len(t) < 500))


def quiere_ver(t):
    return bool(_VER.match(norm(re.sub(r"[¿?.,!¡]", "", t))))


_CARPETA = re.compile(r"\b(?:de|en|que (?:hay|estan) en) (?:la |mi |el )?(?:carpeta (?:de )?(?:la |mi |el )?)?(descargas|escritorio|documentos)\b(?! de word)")
_CARPETA_N = re.compile(r"\bcarpeta (?:llamada |que se llama )?[«\"“]?([a-z0-9ñ][a-z0-9ñ ._-]{0,50}?)[»\"”]?(?=$|[,.;:]| y | para | por | en (?:un[oa]?|el|excel|pdf|word)\b| con )")


def carpeta(text):
    """→ ("conocida"|"nombre", cuál) o None: la carpeta que mencionaste."""
    t = norm(text)
    m = _CARPETA.search(t)
    if m:
        return "conocida", m.group(1)
    m = _CARPETA_N.search(t)
    return ("nombre", m.group(1).strip()) if m else None


def extensiones(text):
    """Qué clase de archivos nombraste. → tupla de extensiones (todas las que se leen, si no dijiste)."""
    t = norm(text)
    out = ()
    for rx, ex in ((r"\b(?:exceles?|hojas? de calculo|planillas)\b", (".xlsx", ".csv")), (r"\bcsvs?\b", (".csv",)), (r"\bpdfs?\b", (".pdf",)),
                   (r"\b(?:fotos|imagenes)\b", IMG), (r"\bwords?\b", (".docx",))):
        m = re.search(rx, t)
        if m and not re.search(r"\b(?:a|en|como|un(?: solo)?)\s+$", t[:m.start()]):      # «pasa las fotos a PDF»: el PDF es el resultado
            out += ex
    return tuple(dict.fromkeys(out)) or LEE


# ============================================================================ LO QUE SE LE DICE A LA IA
API = """archivos()                              → lista con los nombres de los archivos
info(nombre)                            → {"nombre","tipo","bytes","fecha" ("2026-03-15 08:20"),"ancho","alto","paginas"} (ancho/alto en imágenes, paginas en PDF)
hojas(nombre)                           → lista con los nombres de las hojas de un Excel
leer_tabla(nombre, hoja=None)           → lista de filas (cada fila, una lista de valores) de un Excel o CSV; vacías = None
leer_texto(nombre)                      → el texto de un Word, PDF, PowerPoint o archivo de texto
paginas(nombre)                         → lista con el texto de cada página de un PDF
guardar_tabla(nuevo, filas)             → crea un .xlsx o .csv; la primera fila son los títulos
guardar_libro(nuevo, {"Hoja": filas})   → crea un .xlsx con varias hojas
guardar_word(nuevo, titulo, parrafos)   → crea un .docx
guardar_texto(nuevo, texto)             → crea un .txt, .md, .csv o .json
copiar(nombre, nuevo)                   → el mismo archivo con otro nombre (para renombrar)
imagen(nombre, nuevo, ancho=0, girar=0, grises=False, calidad=88) → guarda la imagen cambiada (el formato sale del nombre nuevo)
unir_pdf(lista, nuevo)                  → junta PDF e imágenes en un solo PDF, en ese orden
sacar_paginas(nombre, [1,2,3], nuevo)   → un PDF con esas páginas (la primera es la 1)"""
MODS = {
    "math": None, "itertools": None,
    "statistics": "mean fmean median mode multimode stdev pstdev variance pvariance quantiles".split(),
    "re": "compile sub search match findall finditer split fullmatch escape IGNORECASE I MULTILINE M DOTALL S".split(),
    "datetime": "date datetime timedelta time".split(),
    "collections": "Counter defaultdict OrderedDict deque".split(),
    "random": "choice choices shuffle sample randint random seed uniform".split(),
    "unicodedata": "normalize category combining".split(),
    "functools": "reduce partial cmp_to_key".split(),
    "json": "dumps loads".split(),
}


def prompt(pedido, archivos, extra=""):
    return ("Escribe un programa corto en Python 3 que haga lo que pide el usuario con SUS archivos.\n"
            f"Pedido: «{str(pedido)[:1500]}»\n\nArchivos (de cada tabla ves los títulos y qué clase de datos hay; los datos no se muestran):\n{archivos[:7000]}\n\n"
            f"Estas funciones YA existen (no las importes); son la única forma de leer y guardar:\n{API}\n\n"
            f"Puedes importar solo: {', '.join(MODS)}. Prohibido: open(), clases, «with», «global», decoradores, nombres o atributos que empiecen por «_».\n"
            "Reglas: usa los nombres de archivo que da archivos(), no los adivines; no supongas que una celda es número (puede venir vacía o como texto con coma decimal); "
            "si algo no cuadra (falta una columna, un archivo está vacío), sáltalo y dilo con print(). Los originales no cambian: lo que guardas es nuevo. "
            "Al final usa print() para decir en una o dos frases, en español, qué salió (cuántos archivos, filas, qué encontraste). Si el usuario hizo una pregunta, responde con print().\n"
            f"{extra}"
            'Responde SOLO un JSON: {"codigo": "...", "que_hace": "frase corta"}')


def prompt_arreglar(base, codigo, error):
    return f"{base}\n\nTu programa anterior falló.\nPrograma:\n{codigo[:6000]}\nError: {error}\nCorrígelo con las mismas reglas."


def leer_respuesta(d):
    if not isinstance(d, dict):
        return "", ""
    c = re.sub(r"^```(?:python)?\s*|\s*```$", "", str(d.get("codigo") or d.get("code") or "").strip())
    return c[:MAX_CODE + 1], str(d.get("que_hace") or "").strip()[:200]


def error_limpio(err):
    """El error que se le muestra a la IA para que corrija: sin lo que venga entre comillas (puede ser un dato de tu archivo)."""
    e = str(err or "")[:600]
    if e.startswith(("revisión: ", "API: ")):
        return e[:300]
    return re.sub(r"'[^']*'|\"[^\"]*\"|«[^»]*»", "«…»", e)[:300]


# ============================================================================ PRIMERA BARRERA: REVISAR
_NODOS = (
    ast.Module, ast.Expr, ast.Assign, ast.AugAssign, ast.AnnAssign, ast.For, ast.While, ast.If, ast.Break, ast.Continue, ast.Pass, ast.Delete, ast.Del,
    ast.FunctionDef, ast.Return, ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp, ast.comprehension, ast.BinOp, ast.UnaryOp, ast.BoolOp,
    ast.Compare, ast.Call, ast.Name, ast.Load, ast.Store, ast.Constant, ast.List, ast.Tuple, ast.Set, ast.Dict, ast.Subscript, ast.Slice, ast.IfExp, ast.JoinedStr,
    ast.FormattedValue, ast.Attribute, ast.keyword, ast.arguments, ast.arg, ast.Import, ast.ImportFrom, ast.alias, ast.Starred, ast.Try, ast.ExceptHandler,
    ast.Raise, ast.Assert, ast.NamedExpr, ast.operator, ast.unaryop, ast.boolop, ast.cmpop, ast.expr_context)
_MALOS = {"open", "exec", "eval", "compile", "globals", "locals", "vars", "getattr", "setattr", "delattr", "input", "help", "breakpoint", "exit", "quit", "memoryview", "dir",
          "type", "object", "super", "classmethod", "staticmethod", "property", "os", "sys", "subprocess", "builtins"}
_ATR = {"gi_frame", "gi_code", "gi_yieldfrom", "f_globals", "f_locals", "f_back", "f_builtins", "tb_frame", "tb_next", "cr_frame", "ag_frame", "mro", "func_globals", "format_map",
        "with_traceback"}


def formato_seguro(s):
    """«{0.algo}».format(x) deja mirar por dentro de los objetos: solo se admite un formato sin puntos ni corchetes en el campo."""
    return not re.search(r"\{[^{}:!]*[.\[]", s) and not re.search(r"\{[^{}]*\{", s.replace("{{", ""))


def revisar(code):
    """Lanza ValueError si el programa trae algo que no debe."""
    if not code or len(code) > MAX_CODE:
        raise ValueError("programa vacío o demasiado largo")
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError, RecursionError, MemoryError) as e:
        raise ValueError(f"error de sintaxis: {getattr(e, 'msg', 'no se entiende')} (línea {getattr(e, 'lineno', '?')})") from None
    for n in ast.walk(tree):
        if not isinstance(n, _NODOS):
            raise ValueError(f"instrucción no permitida: {type(n).__name__}")
        if isinstance(n, ast.Name) and (n.id.startswith("_") and n.id != "_" or n.id in _MALOS):
            raise ValueError(f"nombre no permitido: {n.id}")
        if isinstance(n, ast.Attribute):
            if n.attr.startswith("_") or n.attr in _ATR:
                raise ValueError(f"atributo no permitido: {n.attr}")
            if not isinstance(n.ctx, ast.Load):
                raise ValueError(f"no se puede cambiar {n.attr}")
            if n.attr == "format" and not (isinstance(n.value, ast.Constant) and isinstance(n.value.value, str) and formato_seguro(n.value.value)):
                raise ValueError("usa f-strings en vez de .format()")
        if isinstance(n, ast.FunctionDef) and (n.decorator_list or n.name.startswith("_")) or isinstance(n, ast.arg) and n.arg.startswith("_") and n.arg != "_":
            raise ValueError("función no permitida")
        if isinstance(n, ast.keyword) and (n.arg or "").startswith("_"):
            raise ValueError("argumento no permitido")
        if isinstance(n, ast.ExceptHandler) and (n.name or "").startswith("_"):
            raise ValueError("nombre no permitido")
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name not in MODS or (a.asname or "").startswith("_"):
                    raise ValueError(f"no se puede importar {a.name}")
        if isinstance(n, ast.ImportFrom):
            for a in n.names:
                if n.module not in MODS or n.level or a.name == "*" or a.name.startswith("_") or (a.asname or "").startswith("_") or MODS[n.module] and a.name not in MODS[n.module]:
                    raise ValueError(f"no se puede importar {n.module}.{a.name}")
    return True


# ============================================================================ EN EL PROCESO APARTE
def nombre_limpio(n, exts=ESCRIBE):
    base = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "-", str(n or "")).strip(" .")
    base, ext = os.path.splitext(base)
    if ext.lower() not in exts:
        raise ValueError(f"API: el nombre nuevo debe terminar en una de estas: {' '.join(exts)}")
    base = base.strip(" .")[:110] or "archivo"
    if re.fullmatch(r"(?i)con|prn|aux|nul|com\d|lpt\d", base):
        base += "_"
    return base + ext.lower()


_FORMULA_MALA = re.compile(r"(?i)webservice|hyperlink|import|dde|call\s*\(|register|\||\[")


class Api:
    """Las únicas manos del programa: leen de una carpeta con copias y escriben en otra vacía."""
    def __init__(self, entrada, salida):
        self.ent, self.sal = entrada, salida
        self.nombres = sorted(os.listdir(entrada))

    def _de(self, n):
        n = str(n)
        if n not in self.nombres:
            k = [x for x in self.nombres if norm(x) == norm(n)]
            if len(k) != 1:
                raise ValueError("API: no hay un archivo con ese nombre; usa los que da archivos()")
            n = k[0]
        return os.path.join(self.ent, n)

    def _a(self, n, exts=ESCRIBE):
        fs = os.listdir(self.sal)
        if len(fs) >= 1000 or sum(os.path.getsize(os.path.join(self.sal, f)) for f in fs) > MAX_SALIDA:
            raise ValueError("API: demasiados resultados")
        n = nombre_limpio(n, exts)
        b, e = os.path.splitext(n)
        i, low = 1, {f.lower() for f in fs}
        while n.lower() in low:                             # dos resultados con el mismo nombre no se pisan
            i += 1
            n = f"{b} ({i}){e}"
        return os.path.join(self.sal, n)

    def archivos(self):
        return list(self.nombres)

    def info(self, nombre):
        import datetime
        p = self._de(nombre)
        ext = os.path.splitext(p)[1].lower()
        d = {"nombre": os.path.basename(p), "tipo": ext[1:], "bytes": os.path.getsize(p), "fecha": datetime.datetime.fromtimestamp(os.path.getmtime(p)).strftime("%Y-%m-%d %H:%M"),
             "ancho": 0, "alto": 0, "paginas": 0}
        if ext in IMG:
            from PIL import Image
            with Image.open(p) as im:
                d["ancho"], d["alto"] = im.size
                tomada = str((im.getexif() or {}).get(36867) or (im.getexif() or {}).get(306) or "")
                if re.match(r"\d{4}:\d\d:\d\d \d\d:\d\d", tomada):
                    d["fecha"] = tomada[:10].replace(":", "-") + tomada[10:16]
        elif ext == ".pdf":
            from pypdf import PdfReader
            d["paginas"] = len(PdfReader(p).pages)
        return d

    def hojas(self, nombre):
        from openpyxl import load_workbook
        wb = load_workbook(self._de(nombre), read_only=True, data_only=True)
        try:
            return list(wb.sheetnames)
        finally:
            wb.close()

    def leer_tabla(self, nombre, hoja=None):
        p = self._de(nombre)
        if p.lower().endswith(".csv"):
            return leer_csv(p)
        if not p.lower().endswith(".xlsx"):
            raise ValueError("API: leer_tabla es para .xlsx y .csv")
        from openpyxl import load_workbook
        wb = load_workbook(p, read_only=True, data_only=True)
        try:
            if hoja is not None and hoja not in wb.sheetnames:
                raise ValueError("API: ese Excel no tiene esa hoja; usa hojas(nombre)")
            ws = wb[hoja] if hoja is not None else wb.worksheets[0]
            out = [list(r) for r in ws.iter_rows(values_only=True)]
        finally:
            wb.close()
        while out and all(v is None for v in out[-1]):
            out.pop()
        return out

    def paginas(self, nombre):
        from pypdf import PdfReader
        return [(pg.extract_text() or "").strip() for pg in PdfReader(self._de(nombre)).pages]

    def leer_texto(self, nombre):
        p = self._de(nombre)
        ext = os.path.splitext(p)[1].lower()
        if ext == ".pdf":
            return "\n\n".join(self.paginas(nombre))
        if ext == ".docx":
            import docx
            d = docx.Document(p)
            return "\n".join([x.text for x in d.paragraphs] + [" | ".join(c.text.strip() for c in r.cells) for t in d.tables for r in t.rows])
        if ext == ".pptx":
            from pptx import Presentation
            return "\n\n".join("\n".join(s.text_frame.text for s in sl.shapes if s.has_text_frame) for sl in Presentation(p).slides)
        if ext in (".txt", ".md", ".csv", ".json"):
            with open(p, "rb") as f:
                return decodifica(f.read())
        raise ValueError("API: leer_texto no sirve para ese tipo de archivo")

    def guardar_libro(self, nuevo, hojas):
        from openpyxl import Workbook
        from openpyxl.styles import Font
        from openpyxl.utils import get_column_letter
        dest = self._a(nuevo, (".xlsx",))
        if not isinstance(hojas, dict) or not hojas:
            raise ValueError("API: guardar_libro necesita {\"nombre de la hoja\": filas}")
        wb, vistos = Workbook(), set()
        wb.remove(wb.active)
        for nom, filas in hojas.items():
            t = re.sub(r"[\[\]:*?/\\']", " ", str(nom)).strip()[:28] or "Hoja"
            k, i = t, 1
            while k.lower() in vistos:
                i += 1
                k = f"{t[:25]} {i}"
            vistos.add(k.lower())
            ws, anchos = wb.create_sheet(k), {}
            for r, fila in enumerate(filas, 1):
                for c, v in enumerate(list(fila) if isinstance(fila, (list, tuple)) else [fila], 1):
                    if isinstance(v, (list, tuple, dict, set)):
                        v = str(v)
                    if isinstance(v, str):
                        v = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", v)[:32000]
                    if v is None:
                        continue
                    cel = ws.cell(r, c)
                    if isinstance(v, str) and v.startswith("=") and _FORMULA_MALA.search(v):
                        cel.value, cel.data_type = v, "s"      # una fórmula que llama afuera se guarda como texto
                    else:
                        cel.value = v
                    if r == 1:
                        cel.font = Font(bold=True)
                    if r < 200:
                        anchos[c] = max(anchos.get(c, 8), min(48, len(str(v)) + 2))
            for c, a in anchos.items():
                ws.column_dimensions[get_column_letter(c)].width = a
            ws.freeze_panes = "A2"
        wb.save(dest)
        return os.path.basename(dest)

    def guardar_tabla(self, nuevo, filas):
        filas = [list(f) if isinstance(f, (list, tuple)) else [f] for f in filas]
        if str(nuevo).lower().endswith(".csv"):
            import csv
            dest = self._a(nuevo, (".csv",))
            with open(dest, "w", encoding="utf-8-sig", newline="") as f:
                csv.writer(f, delimiter=";").writerows([["" if v is None else v for v in r] for r in filas])
            return os.path.basename(dest)
        return self.guardar_libro(nuevo, {"Datos": filas})

    def guardar_word(self, nuevo, titulo, parrafos):
        import docx
        dest = self._a(nuevo, (".docx",))
        limpio = lambda s: re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(s))      # noqa: E731
        d = docx.Document()
        if titulo:
            d.add_heading(limpio(titulo), 1)
        for x in ([parrafos] if isinstance(parrafos, str) else parrafos):
            d.add_paragraph(limpio(x))
        d.save(dest)
        return os.path.basename(dest)

    def guardar_texto(self, nuevo, texto):
        dest = self._a(nuevo, (".txt", ".md", ".csv", ".json"))
        with open(dest, "w", encoding="utf-8") as f:
            f.write(str(texto))
        return os.path.basename(dest)

    def copiar(self, nombre, nuevo):
        import shutil
        p = self._de(nombre)
        ext = os.path.splitext(p)[1].lower()
        nuevo = str(nuevo)
        if os.path.splitext(nuevo)[1].lower() != ext:
            nuevo += ext                                    # renombrar no cambia de formato
        dest = self._a(nuevo, (ext,))
        shutil.copyfile(p, dest)
        st = os.stat(p)
        os.utime(dest, (st.st_atime, st.st_mtime))
        return os.path.basename(dest)

    def _abrir_img(self, nombre):
        from PIL import Image, ImageOps
        im = ImageOps.exif_transpose(Image.open(self._de(nombre)))
        return im

    def imagen(self, nombre, nuevo, ancho=0, girar=0, grises=False, calidad=88):
        from PIL import Image
        im = self._abrir_img(nombre)
        dest = self._a(nuevo, (".png", ".jpg", ".jpeg", ".webp"))
        if girar:
            im = im.rotate(-float(girar), expand=True)
        if ancho and 0 < int(ancho) < 12000 and int(ancho) != im.width:
            im = im.resize((int(ancho), max(1, round(im.height * int(ancho) / im.width))), Image.LANCZOS)
        if grises:
            im = im.convert("L")
        icc = im.info.get("icc_profile")
        if dest.endswith((".jpg", ".jpeg")):
            if im.mode in ("RGBA", "LA", "P"):
                im = im.convert("RGBA")
                f = Image.new("RGB", im.size, "white")
                f.paste(im, mask=im.getchannel("A"))
                im = f
            elif im.mode not in ("RGB", "L"):
                im, icc = im.convert("RGB"), None
        kw = {} if dest.endswith(".png") else {"quality": max(20, min(95, int(calidad)))}
        im.save(dest, **kw, **({"icc_profile": icc} if icc and im.mode == "RGB" else {}))
        return os.path.basename(dest)

    def unir_pdf(self, lista, nuevo):
        from pypdf import PdfReader, PdfWriter
        w = PdfWriter()
        for n in lista:
            p = self._de(n)
            if p.lower().endswith(".pdf"):
                r = PdfReader(p)
            elif p.lower().endswith(IMG):
                b = io.BytesIO()
                im = self._abrir_img(n).convert("RGB")
                im.save(b, "PDF", resolution=max(72, im.width / 8.0))      # a lo ancho de una hoja carta
                r = PdfReader(io.BytesIO(b.getvalue()))
            else:
                raise ValueError("API: unir_pdf junta PDF e imágenes")
            for pg in r.pages:
                w.add_page(pg)
        dest = self._a(nuevo, (".pdf",))
        with open(dest, "wb") as f:
            w.write(f)
        return os.path.basename(dest)

    def sacar_paginas(self, nombre, cuales, nuevo):
        from pypdf import PdfReader, PdfWriter
        r, w = PdfReader(self._de(nombre)), PdfWriter()
        for i in cuales:
            if 1 <= int(i) <= len(r.pages):
                w.add_page(r.pages[int(i) - 1])
        if not len(w.pages):
            raise ValueError("API: ese PDF no tiene esas páginas")
        dest = self._a(nuevo, (".pdf",))
        with open(dest, "wb") as f:
            w.write(f)
        return os.path.basename(dest)


def decodifica(b):
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            pass
    return b.decode("latin-1")


def leer_csv(p):
    import csv
    with open(p, "rb") as f:
        t = decodifica(f.read())
    d = max(";,\t|", key=lambda c: t[:4000].count(c))
    out = []
    for r in csv.reader(io.StringIO(t), delimiter=d):
        fila = []
        for v in r:
            v = v.strip()
            fila.append(None if v == "" else int(v) if re.fullmatch(r"-?(?:0|[1-9]\d{0,14})", v) else float(v) if re.fullmatch(r"-?(?:0|[1-9]\d{0,14})\.\d+", v) else v)
        out.append(fila)
    return out


def _entorno(api, out):
    import builtins
    import importlib
    import types
    mods = {}
    for m, ok in MODS.items():
        real, ns = importlib.import_module(m), types.SimpleNamespace()
        for k in ok or [x for x in dir(real) if not x.startswith("_") and not isinstance(getattr(real, x), types.ModuleType)]:
            setattr(ns, k, getattr(real, k))
        mods[m] = ns

    def importa(name, globals=None, locals=None, fromlist=(), level=0):
        if level or name not in mods:
            raise ImportError("no se puede importar eso")
        return mods[name]

    def imprime(*a, sep=" ", end="\n", **k):
        if out.tell() < MAX_OUT * 3:
            out.write(str(sep).join(str(x) for x in a) + str(end))
    ok = ("abs all any bin bool bytes chr complex dict divmod enumerate filter float format frozenset hash hex int isinstance iter len list map max min next oct ord pow range repr "
          "reversed round set slice sorted str sum tuple zip ValueError TypeError KeyError IndexError AttributeError ZeroDivisionError ArithmeticError OverflowError Exception "
          "StopIteration LookupError RuntimeError True False None").split()
    b = {k: getattr(builtins, k) for k in ok}
    b.update(__import__=importa, print=imprime)
    return {"__builtins__": b, "__name__": "programa", **{k: getattr(api, k) for k in dir(Api) if not k.startswith("_")}}


def cerrar(entrada, salida, tmp, app=""):
    """Segunda barrera: desde aquí este proceso no puede usar internet, abrir programas ni tocar otras carpetas."""
    import mimetypes
    import sysconfig
    mimetypes.init()                                        # (lee el registro de Windows: antes de cerrar)
    for m in ("openpyxl", "docx", "pypdf", "PIL.Image", "PIL.ImageOps", "PIL.PdfImagePlugin", "pptx", "csv", "openpyxl.styles", "encodings.cp1252", "encodings.latin_1"):
        try:
            __import__(m)
        except ImportError:
            pass
    if "PIL.Image" in sys.modules:
        im = sys.modules["PIL.Image"]
        im.MAX_IMAGE_PIXELS = 90_000_000
        im.init()
    c = lambda p: os.path.normcase(os.path.realpath(p))      # noqa: E731
    escribe = [c(salida) + os.sep, c(tmp) + os.sep]
    lee = escribe + [c(entrada) + os.sep] + [c(p) + os.sep for p in {sys.prefix, sys.base_prefix, sys.exec_prefix, *sysconfig.get_paths().values(), *sys.path, getattr(sys, "_MEIPASS", ""), app} if p]
    carpetas = {x.rstrip(os.sep) for x in lee}
    # Lo que un programa de estos nunca necesita. Se niega por familia de eventos.
    cerrado = ("socket.", "subprocess.", "os.system", "os.exec", "os.posix_spawn", "os.spawn", "os.fork", "os.startfile", "os.kill", "os.link", "os.symlink",
               "os.chmod", "os.chown", "os.putenv", "os.unsetenv", "shutil.rmtree", "shutil.move", "winreg.", "ctypes.dlopen", "ctypes.dlsym", "ctypes.call_function", "ctypes.string_at", "ctypes.addressof",
               "webbrowser.", "urllib.", "ftplib.", "smtplib.", "http.client.", "signal.", "pty.", "sys.settrace", "sys.setprofile", "code.__new__", "msvcrt.", "_winapi.")

    def vigila(ev, args):
        if ev.startswith(cerrado):
            raise PermissionError("eso está cerrado para este programa")
        if ev == "open":
            p, modo, flags = (list(args) + [None] * 3)[:3]
            if isinstance(p, int):
                return
            r = c(os.fsdecode(p))
            w = bool(isinstance(modo, str) and set(modo) & set("wax+") or isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
            if os.path.basename(r).startswith(".env") or not (r + os.sep).startswith(tuple(escribe if w else lee)):
                raise PermissionError("esa carpeta está cerrada para este programa")
        elif ev in ("os.remove", "os.rmdir", "os.rename"):      # solo sus propios temporales
            if not all((c(os.fsdecode(a)) + os.sep).startswith(tuple(escribe)) for a in args[:2 if ev == "os.rename" else 1]):
                raise PermissionError("esa carpeta está cerrada para este programa")
        elif ev in ("os.listdir", "os.scandir", "os.mkdir", "os.utime", "os.truncate"):
            r = c(os.fsdecode(args[0])) if args and args[0] is not None and not isinstance(args[0], int) else ""
            if not (r + os.sep).startswith(tuple(lee)) and r not in carpetas:
                raise PermissionError("esa carpeta está cerrada para este programa")
    sys.addaudithook(vigila)


def correr(code, entrada, salida):
    """Corre el programa YA revisado (solo en el proceso aparte). → (lo que imprimió, error)."""
    revisar(code)
    out = io.StringIO()
    env = _entorno(Api(entrada, salida), out)
    err = ""
    try:
        exec(compile(code, "<programa>", "exec"), env)          # noqa: S102 (revisado arriba, en un proceso aparte y cerrado)
    except BaseException as e:                                  # noqa: BLE001
        linea, tb = 0, e.__traceback__
        while tb:
            if tb.tb_frame.f_code.co_filename == "<programa>":
                linea = tb.tb_lineno
            tb = tb.tb_next
        err = str(e)[:400] if str(e).startswith("API: ") else f"{type(e).__name__}: {e}"[:400]
        err += f" (línea {linea})" if linea else ""
    return out.getvalue()[:MAX_OUT], err


def main(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    try:
        revisar(d["codigo"])
        os.environ["TMP"] = os.environ["TEMP"] = os.environ["TMPDIR"] = d["tmp"]
        cerrar(d["entrada"], d["salida"], d["tmp"], os.path.dirname(os.path.abspath(__file__)))
        s, e = correr(d["codigo"], d["entrada"], d["salida"])
    except ValueError as x:
        s, e = "", f"revisión: {x}"
    with open(os.path.join(d["tmp"], "fin.json"), "w", encoding="utf-8") as f:
        json.dump({"salida": s, "error": e}, f, ensure_ascii=False)
    return 0


if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[1] == "--run":
    sys.exit(main(sys.argv[2]))
