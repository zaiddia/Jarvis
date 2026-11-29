"""12.76: la Biblioteca de referencia: los documentos de tu colegio que TÚ guardas, para que Jarvis responda con ellos.

  · Sube un archivo (PDF, Word, texto…) y en su tarjeta toca «Guardar en mi biblioteca», o di «guárdalo en mi biblioteca».
  · Pregunta normal: si la respuesta está en tus documentos, Jarvis los usa y dice de cuál salió
    («según el manual de convivencia, ¿qué pasa con tres llegadas tarde?»).
  · «¿Qué hay en mi biblioteca?» · «busca en mi biblioteca …» · «quita el PEI de la biblioteca».
Solo lo que subes y guardas a propósito: Jarvis nunca busca ni abre otros archivos de tu computador.
Se guarda en la carpeta de Jarvis (biblioteca). La lógica pura está en biblioref.py.
"""
import datetime
import json
import os
import re
import uuid

import adjuntos
import biblioref as BR
from nucleo import J

bib76 = {"docs": None}
BIB_MAX_DOCS = 40


def _bib_dir():
    return os.path.join(J.CONFIG_DIR, "biblioteca")


def bib_docs():
    if bib76["docs"] is None:
        docs = []
        if os.path.isdir(_bib_dir()):
            for f in sorted(os.listdir(_bib_dir())):
                if f.endswith(".json"):
                    try:
                        with open(os.path.join(_bib_dir(), f), encoding="utf-8") as fh:
                            d = json.load(fh)
                        d["_t"] = [set(BR.terms(c)) for c in d.get("chunks", [])]     # para buscar rápido
                        docs.append(d)
                    except (OSError, ValueError):
                        pass
        bib76["docs"] = docs
    return bib76["docs"]


def bib_add(it):
    """Guarda un archivo subido en la biblioteca. → (ok, mensaje)."""
    text = adjuntos.text_of(it, BR.MAX_CHARS)
    if len(text.strip()) < 200:
        return False, (f"No pude sacar el texto de «{it['nombre']}» (¿es una foto o un PDF escaneado?). "
                       "Pásalo primero por «Sacar el texto» y guarda ese resultado.")
    J.esc_scan(text, f"el archivo «{it['nombre']}»")
    docs = J.bib_docs()
    name = os.path.splitext(it["nombre"])[0][:80]
    for d in list(docs):                               # el mismo documento otra vez: se reemplaza
        if J.normalize(d["nombre"]) == J.normalize(name):
            J.bib_remove(d["id"])
    if len(docs) >= BIB_MAX_DOCS:
        return False, f"La biblioteca ya tiene {BIB_MAX_DOCS} documentos; quita alguno primero («quita … de la biblioteca»)."
    doc = {"id": uuid.uuid4().hex[:10], "nombre": name, "archivo": it["nombre"], "fecha": datetime.date.today().isoformat(),
           "chars": len(text), "chunks": BR.chunks(text)}
    os.makedirs(_bib_dir(), exist_ok=True)
    with open(os.path.join(_bib_dir(), doc["id"] + ".json"), "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False)
    doc["_t"] = [set(BR.terms(c)) for c in doc["chunks"]]
    docs.append(doc)
    return True, (f"Guardé «{name}» en tu biblioteca ({len(doc['chunks'])} partes). Cuando preguntes algo que ese documento "
                  "responda, lo uso y te digo que salió de ahí.")


def bib_remove(doc_id):
    docs = J.bib_docs()
    for d in list(docs):
        if d["id"] == doc_id:
            docs.remove(d)
            try:
                os.remove(os.path.join(_bib_dir(), doc_id + ".json"))
            except OSError:
                pass
            return d
    return None


def bib_ctx(prompt):
    """El contexto para la IA con los fragmentos que responden la pregunta ("" si la biblioteca no la responde)."""
    docs = J.bib_docs()
    if not docs or len(str(prompt or "")) < 8:
        return ""
    hits = BR.search(docs, prompt, k=3, min_score=3.0 if not BR.names_in(docs, prompt) else 1.2)
    if not hits:
        return ""
    for _, name, frag in hits:
        J.esc_scan(frag, f"tu documento «{name}»")
    J.log_terminal("Biblioteca: " + ", ".join(sorted({n for _, n, _ in hits})), "BIBLIOTECA")
    return BR.context(hits)


def bib_attach(it):
    ok, msg = J.bib_add(it)
    J.notify(msg, "BIBLIOTECA")


_BIB_LIST = re.compile(r"\bque (?:hay|tengo|documentos hay|documentos tengo|guardaste) en (?:mi|la) biblioteca\b|\b(?:muestrame|lista) (?:mi|la) biblioteca\b")
_BIB_SAVE = re.compile(r"^(?:jarvis\s+)?(?:guarda(?:lo|la|los|las)?|agrega(?:lo|la)?|anade(?:lo|la)?|mete(?:lo|la)?)\s+(?:este (?:archivo|documento)\s+)?"
                       r"(?:en|a)\s+(?:mi|la)\s+biblioteca(?:\s+de referencia)?$")
_BIB_DEL = re.compile(r"^(?:jarvis\s+)?(?:quita|saca|borra|elimina)\s+(?:el|la|los|las)?\s*(.{2,80}?)\s+de\s+(?:mi|la)\s+biblioteca$")
_BIB_FIND = re.compile(r"^(?:jarvis\s+)?(?:busca|consulta|mira)\s+en\s+(?:mi|la)\s+biblioteca\s+(?:que dice\s+(?:de|sobre)\s+|sobre\s+|de\s+)?(.{3,300})$")


def biblio76_voice(text, t):
    if _BIB_LIST.search(t):
        docs = J.bib_docs()
        J.reply(("En tu biblioteca hay " + str(len(docs)) + (" documento: " if len(docs) == 1 else " documentos: ") +
                 ", ".join(f"«{d['nombre']}»" for d in docs[:12]) + ".") if docs else
                "Tu biblioteca está vacía. Sube un documento (el PEI, el manual de convivencia…) y toca «Guardar en mi biblioteca».",
                "BIBLIOTECA")
        return True
    if _BIB_SAVE.match(t):
        its = adjuntos.recent(1800)
        if not its:
            J.reply("Primero sube el documento (con el clip o arrastrándolo) y luego dime «guárdalo en mi biblioteca».", "BIBLIOTECA")
        else:
            ok, msg = J.bib_add(its[-1])
            J.reply(msg, "BIBLIOTECA")
        return True
    m = _BIB_DEL.match(t)
    if m:
        want = J.normalize(m.group(1))
        doc = next((d for d in J.bib_docs() if want and (want in J.normalize(d["nombre"]) or J.normalize(d["nombre"]) in want)), None)
        if doc:
            J.bib_remove(doc["id"])
            J.reply(f"Quité «{doc['nombre']}» de tu biblioteca.", "BIBLIOTECA")
        else:
            J.reply("No encontré ese documento en tu biblioteca. Di «¿qué hay en mi biblioteca?» para ver la lista.", "BIBLIOTECA")
        return True
    m = _BIB_FIND.match(t)
    if m:
        hits = BR.search(J.bib_docs(), m.group(1), k=3, min_score=0.8)
        if not hits:
            J.reply("No encontré nada sobre eso en tu biblioteca.", "BIBLIOTECA")
            return True
        try:
            ans = J.ai_chat([{"role": "system", "content": J.settings["system_prompt"] + J.VOICE_RULE + BR.context(hits)},
                             {"role": "user", "content": m.group(1) + " (responde solo con lo que dicen los documentos y di de cuál sale)"}],
                            max_tokens=500).strip()
        except Exception:
            ans = "Esto es lo que encontré: " + " … ".join(f"En «{n}»: {f[:200]}" for _, n, f in hits[:2])
        J.reply(ans, "BIBLIOTECA")
        return True
    return False


__all__ = ["BIB_MAX_DOCS", "bib76", "bib_add", "bib_attach", "bib_ctx", "bib_docs", "bib_remove", "biblio76_voice",
           "_BIB_DEL", "_BIB_FIND", "_BIB_LIST", "_BIB_SAVE"]
