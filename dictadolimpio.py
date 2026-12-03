"""12.81: dictado limpio. Lógica pura.

Lo que se dicta llega con muletillas («eh», «em», «este…»), palabras repetidas por la duda («que que») y sin
signos. Esto lo deja como texto: quita las muletillas, junta las repeticiones, entiende «coma», «punto», «punto y
aparte» y pone mayúscula al empezar cada frase. Rápido y sin IA. No toca el dictado de matemáticas.
"""
import re

FILLERS = re.compile(r"(?i)(?<![\wáéíóúñ])(?:e+h+|e+m+|m+h*m+|e+hm+|a+h+|u+m+|ehh*m*)(?![\wáéíóúñ])[,.]?\s*")
START_FILLERS = re.compile(r"(?i)^\s*(?:(?:o sea|pues|bueno pues|este(?=,|\s+(?:eh+|em+|pues|o sea)\b)|eh+|em+)[,]?\s+)+")
SHORT = {"el", "la", "los", "las", "que", "de", "en", "y", "a", "un", "una", "es", "lo", "se", "me", "te", "le", "por",
         "para", "con", "mi", "su", "del", "al", "yo", "tu", "este", "esta", "pero", "como", "cuando", "si", "o"}
_DUP = re.compile(r"(?i)\b([\wáéíóúñ]+)(?:\s+\1\b)+")
PUNCT = [
    (re.compile(r"(?i)\s*\bpunto y aparte\b\s*"), ".\n"),
    (re.compile(r"(?i)\s*\bpunto y coma\b\s*"), "; "),
    (re.compile(r"(?i)\s*\bpunto y seguido\b\s*"), ". "),
    (re.compile(r"(?i)\s*\bpunto final\b\s*$"), "."),
    (re.compile(r"(?i)\s*\bpunto\s*$"), "."),                     # «punto» solo al final: «el punto de encuentro» no
    (re.compile(r"(?i)\s*\bcoma\b\s*"), ", "),
    (re.compile(r"(?i)\s*\bsigno de pregunta\s*$|\s*\bcierra (?:la )?pregunta\s*$"), "?"),
]


def _cap_after(text):
    return re.sub(r"([.?!]\s+|\n)([a-zñáéíóú])", lambda m: m.group(1) + m.group(2).upper(), text)


def clean(text, sentence_start=True):
    """→ (texto limpio, termina_frase). sentence_start: si lo anterior acabó en punto (o es el comienzo)."""
    s = str(text or "").strip()
    if not s:
        return "", sentence_start
    s = START_FILLERS.sub("", s)
    s = FILLERS.sub(" ", s)
    s = _DUP.sub(lambda m: m.group(1) if m.group(1).lower() in SHORT else m.group(0), s)
    for rx, rep in PUNCT:
        s = rx.sub(rep, s)
    s = re.sub(r"[ \t]{2,}", " ", s)
    s = re.sub(r"\s+([,.;?])", r"\1", s)
    s = re.sub(r"([,;])(?=[^\s])", r"\1 ", s)
    s = re.sub(r"^[,;.\s]+", "", s).rstrip(" ")
    if not s.strip():
        return "", sentence_start
    if sentence_start:
        s = re.sub(r"^(\W*)([a-zñáéíóú])", lambda m: m.group(1) + m.group(2).upper(), s, count=1)
    s = _cap_after(s)
    if s.endswith("?") and not re.search(r"¿[^?]*\?$", s):
        start = max(s.rfind(". "), s.rfind("\n"), s.rfind("; "))
        k = start + 2 if start >= 0 and s[start] in ".;" else (start + 1 if start >= 0 else 0)
        s = s[:k] + "¿" + s[k:]
    return s, bool(re.search(r"[.?!]\s*$|\n$", s))


__all__ = ["FILLERS", "START_FILLERS", "SHORT", "PUNCT", "clean"]
