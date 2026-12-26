"""12.132 (lógica pura): buscar DENTRO de tus archivos: «¿en qué documento hablé de la salida al museo?».

Un índice en este equipo (SQLite, sin internet y sin IA) con el texto de los documentos de las carpetas que autorices. Se actualiza solo con lo
que cambió. No lee archivos ocultos, los que están solo en la nube, ni los que por el nombre parecen guardar claves.
"""
import os
import re
import sqlite3
import threading
import time
import unicodedata

import archivosid as AR

LEE = (".pdf", ".docx", ".pptx", ".xlsx", ".csv", ".txt", ".md")
MAX_BYTES = 40_000_000
MAX_TEXTO = 400_000
TROZO = 1200
MAX_FILES = 20000
_CLAVES = re.compile(r"contrasen|password|passwd|\bclaves?\b|\bpines?\b|credencial|\btoken|secreto|recovery|wallet|semilla")
_lock = threading.RLock()


def norm(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return re.sub(r"\s+", " ", "".join(c for c in t if unicodedata.category(c) != "Mn")).strip()


# ============================================================================ QUÉ SE PIDE
_Q = (re.compile(r"^(?:en|de) (?:que|cual) (?:de mis )?(?:documentos?|archivos?|words?|pdfs?|excel(?:es)?) (?:es (?:donde |que )?)?(?:hable|hablo|hablamos|dice|sale|esta|menciono|mencione|escribi|puse|aparece|tengo|guarde|se habla)\s*(?:de |sobre |lo de |algo de |algo sobre |que )?(.{3,200})$"),
      re.compile(r"^(?:que|cual|cuales) (?:de mis )?(?:documentos?|archivos?|words?|pdfs?)(?: mios?)? (?:hablan?|dicen?|mencionan?|tratan?) (?:de |sobre |algo de )?(.{3,200})$"),
      re.compile(r"^(?:donde|en donde) (?:escribi|mencione) (?:lo de |sobre |algo de |algo sobre )?(.{3,200})$"),
      re.compile(r"^busca(?:me)? (?:dentro de|adentro de|en el contenido de) (?:mis|los) (?:archivos|documentos) (?:lo de |sobre |que (?:digan?|hablen? de|dice) )?(.{3,200})$"))
_AUT = re.compile(r"^(?:autoriza|indexa|agrega|incluye) (?:la carpeta |mi carpeta )?(?:de )?(.{3,80}?) (?:para buscar(?: (?:adentro|dentro))?|al (?:indice|buscador))$|^(?:busca tambien dentro de|autoriza (?:buscar|a buscar) (?:en|dentro de)|indexa) (?:la carpeta |mi carpeta )?(.{3,80})$")
_CUALES = re.compile(r"^(?:en que carpetas buscas|que carpetas (?:lees|tienes autorizadas|estan autorizadas)|como va el indice(?: de archivos)?)$")
_QUITA = re.compile(r"^(?:deja de buscar (?:en|dentro de)|quita del indice|saca del indice|desautoriza) (?:la carpeta |mi carpeta )?(.{3,80})$")
_BORRA = re.compile(r"^borra (?:el|todo el) indice(?: de (?:mis )?archivos)?$")


def orden(texto):
    """→ ("busca", qué) · ("autoriza", carpeta) · ("quita", carpeta) · ("cuales",) · ("borra",) · None"""
    t = re.sub(r"^jarvis\s+", "", norm(re.sub(r"[¿?¡!.,«»\"]", " ", str(texto))))
    for rx in _Q:
        m = rx.match(t)
        if m:
            return "busca", m.group(1).strip()
    if _BORRA.match(t):
        return ("borra",)
    if _CUALES.match(t):
        return ("cuales",)
    m = _QUITA.match(t)
    if m:
        return "quita", m.group(1).strip()
    m = _AUT.match(t)
    return ("autoriza", (m.group(1) or m.group(2)).strip()) if m else None


# ============================================================================ EL ÍNDICE
def abrir(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    con = sqlite3.connect(path, timeout=10)
    con.execute("CREATE TABLE IF NOT EXISTS arch(path TEXT PRIMARY KEY, m REAL, s INTEGER, nombre TEXT)")
    con.execute("CREATE VIRTUAL TABLE IF NOT EXISTS tro USING fts5(texto, nombre, path UNINDEXED, tokenize='unicode61 remove_diacritics 2')")
    return con


def dentro(p, carpetas):
    p = os.path.normcase(os.path.abspath(p))
    return any(p == c or p.startswith(c.rstrip("\\/") + os.sep) for c in (os.path.normcase(os.path.abspath(x)) for x in carpetas))


def lista(carpetas, para=lambda: False):
    """Los documentos que se pueden leer. → {ruta: (modificado, tamaño)}"""
    out = {}
    for root in carpetas:
        for d, subs, files in os.walk(root):
            if para() or len(out) >= MAX_FILES:
                return out
            subs[:] = [x for x in subs if x.lower() not in AR.SALTA and not x.startswith((".", "$")) and not _CLAVES.search(norm(x))]
            for f in files:
                if not f.lower().endswith(LEE) or f.startswith(("~$", ".")) or _CLAVES.search(norm(f)):
                    continue
                p = os.path.join(d, f)
                try:
                    st = os.lstat(p)
                except OSError:
                    continue
                if getattr(st, "st_file_attributes", 0) & (0x2 | 0x4 | 0x1000 | 0x400000) or not 0 < st.st_size <= MAX_BYTES or os.path.islink(p):
                    continue                                    # oculto, de sistema, un enlace o solo en la nube (no se descarga)
                out[p] = (st.st_mtime, st.st_size)
    return out


def trozos(texto):
    t, out, i = re.sub(r"[ \t]+", " ", str(texto)[:MAX_TEXTO]).strip(), [], 0
    while i < len(t):
        fin = min(len(t), i + TROZO)
        if fin < len(t):
            corte = max(t.rfind("\n", i + TROZO // 2, fin), t.rfind(". ", i + TROZO // 2, fin))
            fin = corte + 1 if corte > i else fin
        out.append(t[i:fin])
        i = fin
    return out


def actualizar(db, carpetas, leer, para=lambda: False, seg=0, paso=lambda n, tot: None):
    """Lee lo nuevo y lo que cambió, y olvida lo que ya no está. seg: tiempo máximo (0 = sin límite).
    → {"total", "leidos", "faltan"}"""
    t0, n = time.time(), 0
    hay = lista(carpetas, para)
    with _lock:
        con = abrir(db)
        try:
            ya = {p: (m, s) for p, m, s in con.execute("SELECT path, m, s FROM arch")}
            for p in ya:
                if p not in hay and not para():
                    con.execute("DELETE FROM tro WHERE path=?", (p,))
                    con.execute("DELETE FROM arch WHERE path=?", (p,))
            con.commit()
        finally:
            con.close()
    faltan = sorted((p for p, ms in hay.items() if ya.get(p) != ms), key=lambda p: -hay[p][0])      # lo más reciente, primero
    for p in faltan:
        if para() or seg and time.time() - t0 > seg:
            break
        try:
            texto = leer(p)
        except Exception:                                       # noqa: BLE001  (dañado, con clave o en uso)
            texto = ""
        nombre = os.path.splitext(os.path.basename(p))[0]
        with _lock:
            con = abrir(db)
            try:
                con.execute("DELETE FROM tro WHERE path=?", (p,))
                con.executemany("INSERT INTO tro(texto, nombre, path) VALUES(?,?,?)", [(x, nombre, p) for x in trozos(texto) or [""]])
                con.execute("INSERT OR REPLACE INTO arch VALUES(?,?,?,?)", (p, *hay[p], nombre))
                con.commit()
            finally:
                con.close()
        n += 1
        paso(n, len(faltan))
    return {"total": len(hay), "leidos": n, "faltan": len(faltan) - n}


_FLOJAS = set("cuando donde quien algo todo toda todos hable hablo dice esta estan fue era hay muy mas menos ano dia vez sus les nos eso esa ese como cual".split())


def palabras(q):
    return [w for w in dict.fromkeys(re.findall(r"[a-z0-9ñ]+", norm(AR.norm(q)))) if w not in AR._FLOJAS and w not in _FLOJAS and (len(w) > 2 or w.isdigit())][:12]


def _raiz(w):
    return w if w.isdigit() or len(w) < 5 else w[:max(4, len(w) - 2)]


def buscar(db, q, carpetas, limite=5):
    """→ [{"path", "nombre", "trozo", "t"}], lo mejor primero. Todas las palabras; si no hay, la mayoría."""
    ws = palabras(q)
    if not ws or not os.path.exists(db):
        return []
    with _lock:
        con = abrir(db)
        try:
            for op in (" AND ", " OR "):
                expr = op.join(f'"{_raiz(w)}"*' for w in ws)
                filas = con.execute("SELECT tro.path, tro.nombre, tro.texto, bm25(tro, 1.0, 4.0), arch.m FROM tro JOIN arch ON arch.path = tro.path WHERE tro MATCH ? ORDER BY bm25(tro, 1.0, 4.0) LIMIT 80",
                                    (expr,)).fetchall()
                out, vistos = [], set()
                for p, nom, tx, _pt, m in filas:
                    if p in vistos or not dentro(p, carpetas) or not os.path.exists(p):
                        continue
                    n = norm(nom + " " + tx)
                    if op == " OR " and sum(bool(re.search(rf"\b{_raiz(w)}", n)) for w in ws) < max(2, round(len(ws) * 0.6)):
                        continue
                    vistos.add(p)
                    out.append({"path": p, "nombre": os.path.basename(p), "trozo": recorte(tx, ws), "t": m})
                    if len(out) >= limite:
                        break
                if out or len(ws) == 1:
                    return out
            return []
        finally:
            con.close()


def recorte(texto, ws, largo=170):
    """La parte del texto donde sale lo que buscas."""
    x = re.sub(r"\s+", " ", texto).strip()
    n = "".join(unicodedata.normalize("NFD", c)[0] if c else c for c in x.lower())      # misma longitud que x
    best = (0, 0)
    for m in re.finditer("|".join(rf"\b{re.escape(_raiz(w))}" for w in ws), n):
        v = n[max(0, m.start() - 60):m.start() + 110]
        best = max(best, (sum(bool(re.search(rf"\b{re.escape(_raiz(w))}", v)) for w in ws), -m.start()))
    i = max(0, -best[1] - 60)
    if i:
        i = x.find(" ", i) + 1
    s = x[i:i + largo]
    return ("…" if i else "") + (s.rsplit(" ", 1)[0] + "…" if i + largo < len(x) else s)


def quitar(db, carpetas):
    """Olvida todo lo que no esté en estas carpetas."""
    if not os.path.exists(db):
        return
    with _lock:
        con = abrir(db)
        try:
            for (p,) in con.execute("SELECT path FROM arch").fetchall():
                if not dentro(p, carpetas):
                    con.execute("DELETE FROM tro WHERE path=?", (p,))
                    con.execute("DELETE FROM arch WHERE path=?", (p,))
            con.commit()
            con.execute("VACUUM")
        finally:
            con.close()


def cuantos(db):
    if not os.path.exists(db):
        return 0
    with _lock:
        con = abrir(db)
        try:
            return con.execute("SELECT COUNT(*) FROM arch").fetchone()[0]
        finally:
            con.close()
