"""12.129: dictar en cualquier programa con Ctrl+Alt+D, y tu diccionario («cuando dicte zeti escribe Zeti»). Lógica pura."""
import re
import unicodedata

_PON = re.compile(r"^\W*(?:jarvis\W+)?cuando\s+(?:yo\s+)?(?:dicte|diga|dicto|digo)\s+[«\"“]?(.+?)[»\"”]?,?\s+(?:escribe|pon|escr[ií]belo\s+como|escr[ií]belo|se\s+escribe)\s+[«\"“]?(.+?)[»\"”]?\s*\.?$", re.I)
_QUITA = re.compile(r"^\W*(?:jarvis\W+)?(?:quita|borra|elimina)\s+[«\"“]?(.+?)[»\"”]?\s+de(?:l| mi)\s+diccionario\W*$", re.I)


def norm(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return re.sub(r"\s+", " ", "".join(c for c in t if unicodedata.category(c) != "Mn")).strip()


def orden(text, t):
    """→ ("pon", dicho, escrito) · ("quita", dicho) · ("lista",) · ("pega",) · None."""
    m = _PON.match(str(text or "").strip())
    if m and len(m.group(1)) <= 60 and len(m.group(2)) <= 200:
        return "pon", m.group(1).strip(), m.group(2).strip()
    m = _QUITA.match(str(text or "").strip())
    if m:
        return "quita", m.group(1).strip()
    if re.match(r"^(?:jarvis )?(?:(?:muestra|que hay en|dime) )?(?:mi|el) diccionario(?: de dictado)?$", t):
        return ("lista",)
    if re.match(r"^(?:jarvis )?(?:pega|escribe|repite) (?:otra vez )?(?:el |mi )?ultimo dictado$", t):
        return ("pega",)
    return None


def aplicar(texto, dic):
    """Cambia cada palabra del diccionario por como se escribe, sin tocar pedazos de otras palabras ni importar tildes o mayúsculas."""
    if not dic or not texto:
        return texto
    plano, pos = "", []
    for i, c in enumerate(texto):                       # el texto sin tildes, recordando de dónde sale cada letra
        for d in unicodedata.normalize("NFD", c.lower()):
            if unicodedata.category(d) != "Mn":
                plano += d
                pos.append(i)
    hechos = []
    for k in sorted(dic, key=len, reverse=True):
        for m in re.finditer(rf"(?<!\w){re.escape(norm(k))}(?!\w)", plano):
            a, b = pos[m.start()], pos[m.end() - 1] + 1
            if not any(x < b and a < y for x, y, _ in hechos):
                hechos.append((a, b, dic[k]))
    for a, b, v in sorted(hechos, reverse=True):
        texto = texto[:a] + v + texto[b:]
    return texto
