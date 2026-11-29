"""12.76: respuestas al instante para las preguntas de datos que no cambian en el día. Lógica pura.

Solo preguntas de saber general («¿qué es la fotosíntesis?», «¿cuál es la capital de Perú?», «¿cuántos centímetros
tiene un metro?»). Nunca lo personal, lo de hoy (clima, noticias, precios, el dólar), ni lo que depende de lo que se
venía hablando («¿y eso?»). Se guarda unas horas, solo en la memoria (al cerrar Jarvis se borra).
"""
import re
import time
import unicodedata

TTL = 12 * 3600
MAX = 200

_FACT = re.compile(r"^(?:jarvis\s+)?(?:que es (?:un|una|el|la|lo)?|que son (?:los|las)?|que significa|cual es (?:la|el) (?:capital|formula|definicion|"
                   r"diferencia|significado|plural|raiz|sinonimo|antonimo|unidad)|cuales son (?:los|las) (?:partes|tipos|caracteristicas|"
                   r"planetas|continentes|oceanos|estados)|cuantos? (?:centimetros|metros|gramos|kilos|litros|mililitros|segundos|minutos|"
                   r"dias|lados|grados|huesos|planetas|continentes|departamentos|paises)|en que (?:ano|siglo) (?:se|fue|nacio|murio|descubri|invent)|"
                   r"quien (?:fue|invento|descubrio|escribio|pinto|compuso)|como se dice|como se escribe|define|definicion de|"
                   r"para que sirve (?:el|la|un|una)|por que (?:el cielo|la luna|el mar|las plantas))\b")
_NOT = re.compile(r"\b(?:mi|mis|me|yo|tengo|nosotros|nuestro|nuestra|hoy|ahora|manana|ayer|esta (?:semana|tarde|noche)|actual|actualmente|"
                  r"ultimo|ultima|ultimos|reciente|precio|precios|cuesta|vale|dolar|euro|clima|temperatura|noticias?|presidente|alcalde|"
                  r"gobernador|ministro|ceo|resultado|partido|marcador|eso|esto|ese|esa|aquello|anterior|lo mismo|estudiante|estudiantes|"
                  r"alumno|alumna|curso|grado|nota|notas|horario|clase)\b")


def _norm(text):
    t = unicodedata.normalize("NFD", str(text or "").lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", t)).strip()


def cacheable(text):
    t = _norm(text)
    return 8 <= len(t) <= 160 and bool(_FACT.search(t)) and not _NOT.search(t)


def key(text, provider=""):
    return f"{provider}|{_norm(text)}"


class Cache:
    def __init__(self, ttl=TTL, cap=MAX):
        self.ttl, self.cap, self.d = ttl, cap, {}

    def get(self, text, provider="", now=None):
        if not cacheable(text):
            return None
        now = time.time() if now is None else now
        hit = self.d.get(key(text, provider))
        if hit and now - hit[0] < self.ttl:
            return hit[1]
        return None

    def put(self, text, answer, provider="", now=None):
        a = str(answer or "").strip()
        if not cacheable(text) or len(a) < 2 or len(a) > 4000 or re.search(r"no (?:estoy seguro|se|pude)|error", a.lower()[:80]):
            return False
        if len(self.d) >= self.cap:
            self.d.pop(min(self.d, key=lambda k: self.d[k][0]))
        self.d[key(text, provider)] = (time.time() if now is None else now, a)
        return True

    def clear(self):
        self.d.clear()


__all__ = ["TTL", "MAX", "cacheable", "key", "Cache"]
