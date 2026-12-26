"""12.131: subtítulos en vivo de la clase y el quiz de lo que se explicó. Lógica pura."""
import re

_PON = re.compile(r"^(?:jarvis )?(?:pon(?:me|les)?|activa|enciende|inicia|empieza|muestra|proyecta) (?:los |unos )?subtitulos(?: en vivo)?(?: (?:de|a|para) (?:la|esta|mi) clase| de lo que (?:digo|hablo|explico)| en (?:el proyector|la pantalla|el tablero))?(?: en vivo)?$|"
                  r"^(?:jarvis )?subtitula(?:me)? (?:(?:la|esta|mi) clase|lo que (?:digo|hablo|explico)|en vivo)$")
_QUITA = re.compile(r"^(?:jarvis )?(?:quita|apaga|desactiva|termina|para|cierra|deten) (?:los )?subtitulos(?: en vivo| de la clase)?$")
_QUIZ = re.compile(r"^(?:jarvis )?(?:haz(?:me)?|crea(?:me)?|genera(?:me)?|prepara(?:me)?|saca(?:me)?) (?:un |una )?(quiz|evaluacion|examen|taller|preguntas?)(?: (?:corto|corta|rapido|rapida))?(?: (?:de|con) (\d{1,2}|tres|cuatro|cinco|seis|ocho|diez) preguntas)?"
                   r" (?:de|con|sobre) (?:(?:la|esta) clase(?: de hoy)?(?: que (?:acabo de dar|di))?|lo que (?:(?:les )?explique|acabo de (?:explicar|decir)|dije|(?:se )?vimos)(?: hoy| en (?:la )?clase)?)$")
_RESUME = re.compile(r"^(?:jarvis )?(?:resume(?:me)?|haz(?:me)? (?:un|el) resumen de) (?:(?:la|esta) clase(?: de hoy)?|lo que (?:(?:les )?explique|acabo de (?:explicar|decir)|dije)(?: hoy| en (?:la )?clase)?)$")
_GUARDA = re.compile(r"^(?:jarvis )?(?:guarda|pasa a word|exporta) (?:el texto de (?:la|esta) clase|los subtitulos|lo que (?:explique|dije)(?: en (?:la )?clase)?)$")
_BORRA = re.compile(r"^(?:jarvis )?(?:borra|elimina|olvida) (?:el texto de la clase|los subtitulos|lo que (?:explique|dije)(?: en (?:la )?clase)?)$")
_N = {"tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "ocho": 8, "diez": 10}
_PREG = re.compile(r"^(?:qu[eé]|qui[eé]n(?:es)?|cu[aá]l(?:es)?|cu[aá]nt[oa]s?|c[oó]mo|cu[aá]ndo|d[oó]nde|por\s+qu[eé])\b", re.I)


def orden(t):
    """t normalizada → ("pon",) · ("quita",) · ("quiz", clase, n) · ("resume",) · ("guarda",) · ("borra",) · None."""
    m = _QUIZ.match(t)
    if m:
        n = m.group(2)
        return "quiz", {"taller": "taller"}.get(m.group(1), "quiz"), (int(n) if n and n.isdigit() else _N.get(n)) or (5 if m.group(1) in ("preguntas", "pregunta") else 10)
    for rx, k in ((_PON, "pon"), (_QUITA, "quita"), (_RESUME, "resume"), (_GUARDA, "guarda"), (_BORRA, "borra")):
        if rx.match(t):
            return (k,)
    return None


def frase(s):
    """El texto crudo del reconocedor, listo para leer."""
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    if not s:
        return ""
    s = s[0].upper() + s[1:]
    if not re.search(r"[.!?…]$", s):
        s = f"¿{s}?" if _PREG.match(s) and len(s.split()) <= 14 else s + "."
    return s


def recorte(texto, tope):
    """Si es muy largo, trozos parejos de toda la clase (no solo el comienzo)."""
    if len(texto) <= tope:
        return texto
    k, parte = 4, tope // 4
    paso = (len(texto) - parte) / (k - 1)
    return "\n[…]\n".join(texto[int(i * paso):int(i * paso) + parte] for i in range(k))
