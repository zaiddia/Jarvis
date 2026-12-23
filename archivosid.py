"""12.124: encontrar un archivo por como lo describes, aunque se llame «DOC-2026.pdf». Lógica pura.

Idea tomada de ITACHI (MIT), escrita de nuevo. Mira el nombre con flexibilidad y, si no dice nada, lee el comienzo de los
documentos más recientes, en este equipo: nada de lo leído se guarda ni se envía.
"""
import os
import re
import time
import unicodedata

TIPOS = {"pdf": (".pdf",), "word": (".docx", ".doc"), "excel": (".xlsx", ".xls", ".csv"), "presentacion": (".pptx", ".ppt"), "diapositivas": (".pptx", ".ppt"),
         "foto": (".jpg", ".jpeg", ".png", ".heic"), "imagen": (".jpg", ".jpeg", ".png", ".webp"), "video": (".mp4", ".mkv", ".mov"), "audio": (".mp3", ".m4a", ".wav", ".ogg")}
LEE = (".pdf", ".docx", ".pptx", ".txt", ".md")
_FLOJAS = set("el la los las un una de del en para por con mi mis que archivo documento llamado sobre donde esta guarde deje quede lo y a al tengo ese esa "
              "pdf word excel presentacion foto imagen video audio".split())
SALTA = {"node_modules", ".git", "__pycache__", ".venv", "venv", "bin", "obj", "appdata"}


def norm(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9ñ]+", " ", "".join(c for c in t if unicodedata.category(c) != "Mn"))).strip()


def tipo(dicho):
    return next((v for k, v in TIPOS.items() if re.search(rf"\b{k}s?\b", norm(dicho))), None)


def palabras(dicho):
    return [w for w in norm(dicho).split() if w not in _FLOJAS and (len(w) > 1 or w.isdigit())]


def encaja(ws, texto):
    """Qué parte de lo que dijiste aparece (con plurales y terminaciones distintas)."""
    if not ws:
        return 0.0
    hs = set(norm(texto).split())
    got = sum(1.0 if w in hs else 0.85 if len(w) > 4 and any(len(h) > 4 and h[:5] == w[:5] for h in hs) else 0.0 for w in ws)
    return got / len(ws)


def comienzo(path, limite=2500):
    """El principio de un documento (la primera página o los primeros párrafos)."""
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext == ".pdf":
            from pypdf import PdfReader
            r = PdfReader(path)
            return (r.pages[0].extract_text() or "")[:limite] if r.pages else ""
        if ext == ".docx":
            import docx
            d = docx.Document(path)
            return "\n".join([p.text for p in d.paragraphs[:40]] + [c.text for t in d.tables[:2] for row in t.rows[:4] for c in row.cells])[:limite]
        if ext == ".pptx":
            from pptx import Presentation
            return "\n".join(s.text_frame.text for sl in list(Presentation(path).slides)[:2] for s in sl.shapes if s.has_text_frame)[:limite]
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read(limite)
    except Exception:                                   # noqa: BLE001  (dañado, con clave o en uso: no es ese)
        return ""


def buscar(dicho, carpetas, limite=6, seg_nombres=5.0, seg_dentro=7.0, leer=comienzo):
    """→ [{"path", "score", "dentro"}], lo mejor primero. dentro=True: las palabras están adentro, no en el nombre."""
    ws, exts = palabras(dicho), tipo(dicho)
    t0, hits, docs = time.time(), [], []
    for root in carpetas:
        base = root.rstrip("\\/").count(os.sep)
        for d, subs, files in os.walk(root):
            if time.time() - t0 > seg_nombres:
                break
            subs[:] = [x for x in subs if x.lower() not in SALTA and not x.startswith(".") and d.count(os.sep) - base < 5]
            for f in files:
                stem, ext = os.path.splitext(f)
                ext = ext.lower()
                if exts and ext not in exts or f.startswith("~$"):
                    continue
                p = os.path.join(d, f)
                try:
                    st = os.stat(p)
                except OSError:
                    continue
                s = encaja(ws, stem) if ws else (0.7 if exts else 0)
                if s >= 0.6:
                    hits.append({"path": p, "score": s, "dentro": False, "t": st.st_mtime})
                if ext in LEE and st.st_size < 60_000_000:
                    docs.append((st.st_mtime, p, stem))
    if ws and all(h["score"] < 0.8 for h in hits):
        t0 = time.time()
        for t, p, stem in sorted(docs, reverse=True)[:40]:
            if time.time() - t0 > seg_dentro:
                break
            s = encaja(ws, stem + " " + leer(p))
            if s >= 0.7:
                hits = [h for h in hits if h["path"] != p] + [{"path": p, "score": s * 0.95, "dentro": True, "t": t}]
    seen, out = set(), []
    for h in sorted(hits, key=lambda h: (-round(h["score"], 1), -h["t"])):
        k = os.path.normcase(os.path.abspath(h["path"]))
        if k not in seen:
            seen.add(k)
            out.append(h)
    return out[:limite]
