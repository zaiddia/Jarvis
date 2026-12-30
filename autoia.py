"""12.155: elegir sola la IA que conviene para cada trabajo. Lógica pura (sin red ni archivos).

  · Con internet: la tuya si tiene cupo; si no, la siguiente que lo tenga. Si la tuya va muy lenta, una más rápida.
  · Sin internet, o con todas las de internet sin cupo: la IA de tu equipo que mejor haga ESE trabajo y que quepa en la
    memoria. Para conversar, una rápida; para programar o hacer una página web, la que mejor programe; para lo largo, la
    más capaz.
"""
import json
import re
import urllib.parse

import ligero

CHARLA, ORDEN, CODIGO, LARGO = "charla", "orden", "codigo", "largo"
LARGO_TOKENS = 1500
# Las que tienen nivel gratis primero; después las de pago; las de servidores en China, al final y sin nombres de estudiantes
NUBE_ORDEN = ("gemini", "groq", "mistral", "iteracompute", "nvidia", "openrouter", "deepseek", "chatgpt", "anthropic", "xai", "kimi")
NUBE_CN = ("zai", "sensenova")
# Segundos que suele tardar una respuesta corta, mientras no se haya medido la tuya
NUBE_SEG = {"groq": 0.8, "gemini": 1.5, "mistral": 1.6, "chatgpt": 2.2, "xai": 2.2, "anthropic": 2.5, "iteracompute": 3.0,
            "openrouter": 3.0, "sensenova": 3.0, "nvidia": 4.0, "zai": 4.0, "deepseek": 4.0, "kimi": 4.0}
LENTA = 5.0                     # a partir de estos segundos de media vale la pena mirar si hay otra más rápida

_NO_TEXTO = re.compile(r"embed|\bbge\b|moondream|llava|bakllava|minicpm-?v|whisper|[-_.]ocr|rerank|[:-]cloud\b", re.I)
_SIN_CENSURA = re.compile(r"uncensor|ablit|abliter|sin.?censura|dolphin|heretic", re.I)
_CODER = re.compile(r"cod(?:er|e|ing|estral)|starcoder|devstral|deepcoder", re.I)
_PIENSA = re.compile(r"deepseek-r1|\bqwq\b|-r1\b|reason|thinking|magistral", re.I)
_FAMILIA = ((re.compile(r"qwen-?(?:3\.[5-9]|[4-9])|gemma-?[4-9]|gpt-oss|llama-?[4-9]", re.I), 1.2),
            (re.compile(r"qwen-?3|gemma-?3|phi-?4|mistral-small|granite-?4", re.I), 1.1),
            (re.compile(r"llama-?2(?!\d)|gemma(?!-?[2-9])|\bphi\b|orca|vicuna|tinyllama", re.I), 0.7))
_ACTIVOS = re.compile(r"[-_]a(\d+(?:\.\d+)?)b", re.I)
_LOCAL = re.compile(r"^(?:127\.\d+\.\d+\.\d+|localhost|::1|0\.0\.0\.0)$")


# ============================================================================ QUÉ TRABAJO ES
def trabajo(es_codigo=False, json_mode=False, max_tokens=None):
    if es_codigo:
        return CODIGO
    if (max_tokens or 0) >= LARGO_TOKENS:
        return LARGO
    return ORDEN if json_mode else CHARLA


# ============================================================================ LAS DE INTERNET
def nube(elegida, con_cupo, medidas=None, primera="", con_nombres=False):
    """[proveedores] en el orden en que conviene usarlos. con_cupo: los que tienen clave y no están descansando.
    medidas: {proveedor: (segundos de media, veces)}. primera: la de respaldo que escogiste."""
    medidas = medidas or {}
    otras = [p for p in ((primera,) if primera else ()) + NUBE_ORDEN + (() if con_nombres else NUBE_CN) if p in con_cupo and p != elegida]
    otras = list(dict.fromkeys(otras))
    if elegida not in con_cupo:
        return otras
    s, n = medidas.get(elegida, (0, 0))
    if n >= 3 and s > LENTA:                           # la tuya va lenta: ¿otra al menos el doble de rápida?
        def seg(p):
            return medidas[p][0] if p in medidas else NUBE_SEG.get(p, 9.0)
        rap = [p for p in otras if seg(p) < s * 0.5]
        if rap:
            r = min(rap, key=seg)
            return [r, elegida] + [p for p in otras if p != r]
    return [elegida] + otras


# ============================================================================ LAS DE TU EQUIPO
def sirve_texto(nombre):
    return not _NO_TEXTO.search(str(nombre or ""))


def sin_censura(nombre):
    return bool(_SIN_CENSURA.search(str(nombre or "")))


def _params(it):
    p = ligero.params_b(it["nombre"])
    if p is None and it.get("gb"):
        p = it["gb"] / 0.62
    return p or 4.0


def _tps(it, medidas):
    """Palabras-token por segundo: lo medido o, si no, lo que suele dar un PC sin tarjeta gráfica con ese tamaño."""
    v = (medidas or {}).get(it["id"])
    if v:
        return v
    m = _ACTIVOS.search(it["nombre"])
    gb = float(m.group(1)) * 0.62 if m else it.get("gb") or _params(it) * 0.62
    return 45.0 / max(0.4, gb)


def cabe(it, ram_gb):
    gb = it.get("gb") or _params(it) * 0.62
    return not ram_gb or gb * 1.15 + 2.0 <= ram_gb


def nota(it, trab, medidas=None):
    """Qué tan bien haría ese trabajo (más es mejor): capacidad y rapidez, según lo que pese cada una."""
    n = it["nombre"]
    fam = next((v for rx, v in _FAMILIA if rx.search(n)), 1.0)
    cap = min(_params(it), 32.0) ** 0.5 * fam
    vel = min(_tps(it, medidas), 25.0) / 25.0
    if trab == CODIGO:
        return cap * (1.6 if _CODER.search(n) else 1.0) + vel
    if trab == LARGO:
        return cap * (0.85 if _CODER.search(n) else 1.0) + vel * 1.4
    s = cap * 0.5 + vel * (3.0 if trab == CHARLA else 3.4)
    return s * (0.8 if _CODER.search(n) else 1.0) * (0.5 if _PIENSA.search(n) else 1.0)


def locales(items, trab, ram_gb=0, pref="", cargado="", medidas=None, malas=()):
    """Las IA de tu equipo, de la que mejor hace ese trabajo a la que peor. pref: la que escogiste (id): para conversar
    manda ella; para programar o lo largo solo cuenta un poco más. Las que acaban de fallar no salen."""
    buenas = [i for i in items if i["id"] not in malas and sirve_texto(i["nombre"]) and (i["id"] == pref or not sin_censura(i["nombre"]))]
    caben = [i for i in buenas if cabe(i, ram_gb)] or sorted(buenas, key=_params)[:1]

    def total(i):
        s = nota(i, trab, medidas)
        if i["id"] == pref:
            s += 100.0 if trab in (CHARLA, ORDEN) else 0.3
        return s + (0.4 if i["id"] == cargado else 0.0)
    return sorted(caben, key=total, reverse=True)


# ============================================================================ OLLAMA: DIRECCIÓN, MEMORIA Y QUÉ FALLÓ
def host_ollama(h, defecto="http://127.0.0.1:11434"):
    """La dirección tal como la pondría cualquiera («0.0.0.0», «localhost:11434», sin http…) → una que sirve."""
    h = str(h or "").strip().strip('"').rstrip("/")
    if not h:
        return defecto
    if "://" not in h:
        h = "http://" + h
    try:
        p = urllib.parse.urlsplit(h)
        name, port = p.hostname or "127.0.0.1", p.port
    except ValueError:
        return defecto
    if name in ("0.0.0.0", "::"):
        name = "127.0.0.1"
    if ":" in name:
        name = f"[{name}]"
    return f"{p.scheme}://{name}:{port or 11434}"


def es_de_aqui(url):
    try:
        return bool(_LOCAL.match(urllib.parse.urlsplit(url).hostname or ""))
    except ValueError:
        return False


def contexto(caracteres, max_tokens, ram_gb=8):
    """(num_ctx, num_predict) para que quepan la pregunta y la respuesta; 0 = con el de siempre alcanza."""
    lee = int(caracteres / 3.2) + 64
    pide = int(max_tokens or 0)
    if lee + pide <= 3500:
        return 0, pide
    tope = 16384 if ram_gb >= 14 else 8192
    ctx = min(tope, (lee + pide + 1023) // 1024 * 1024)
    return max(4096, ctx), max(512, min(pide, ctx - lee)) if pide else pide


def causa_ollama(error, modelo="", instalado=True):
    """(kind, why) en español claro para un fallo de Ollama."""
    low = str(error or "").lower()
    if "not found" in low and ("model" in low or "pull" in low):
        return "model", f"Ollama no tiene descargado el modelo «{modelo}»"
    if "memory" in low or "memoria" in low:
        return "mem", f"«{modelo}» no cabe en la memoria de este equipo"
    if "timed out" in low or "timeout" in low:
        return "server", f"«{modelo}» tardó demasiado en responder"
    if not instalado:
        return "net", "Ollama no está instalado en este equipo"
    if "connect" in low or "refused" in low or "10061" in low or "disconnected" in low:
        return "net", "Ollama está instalado pero no arrancó"
    return "server", "Ollama falló: " + str(error or "no respondió").strip()[:120]


def es_cupo_diario(texto):
    return bool(re.search(r"per[ _-]?day|perday|daily|\bRPD\b|\bTPD\b|por d[ií]a", str(texto or ""), re.I))


def resumen(probadas):
    """«Gemini: sin cupo; Ollama: …» para decir por qué ninguna pudo."""
    out = []
    for n, why in probadas:
        s = f"{n}: {str(why).strip().rstrip('.')}"
        if s not in out:
            out.append(s)
    return "; ".join(out[:4])


# ============================================================================ 12.157: RESPUESTAS QUE DEBÍAN VENIR EN JSON
class RespuestaMala(json.JSONDecodeError):
    """La IA no contestó en el formato pedido. Dicho en español: nunca «Expecting value: line 1 column 1»."""

    def __init__(self, doc=""):
        super().__init__("la IA respondió algo incompleto; pídemelo otra vez", str(doc or ""), 0)

    def __str__(self):
        return self.msg

    def __reduce__(self):
        return RespuestaMala, (self.doc,)


def lee_json(texto):
    """El JSON de una respuesta, aunque venga con explicaciones, en un bloque de código o con comas de más. RespuestaMala si no hay."""
    s = str(texto or "").strip().lstrip("\ufeff")
    s = re.sub(r"<think(?:ing)?>.*?</think(?:ing)?>", "", s, flags=re.S | re.I).strip()
    try:
        return json.loads(s)
    except ValueError:
        pass
    a, b = s.find("{"), s.rfind("}")
    if a >= 0:
        try:                                           # el objeto de afuera, completo; lo que venga después no importa
            return json.JSONDecoder().raw_decode(s, a)[0]
        except ValueError:
            pass
        try:
            return json.loads(re.sub(r",\s*([}\]])", r"\1", s[a:b + 1]))
        except ValueError:
            pass
    raise RespuestaMala(texto)                         # uno cortado no se adivina: se vuelve a pedir


def es_json(texto):
    try:
        lee_json(texto)
        return True
    except ValueError:
        return False


# ============================================================================ CÓDIGO QUE NO VINO EN EL FORMATO PEDIDO
def rescata_codigo(raw, lang=""):
    """Una IA pequeña a veces manda el código suelto en vez del JSON pedido. → el código completo o ""."""
    s = str(raw or "")
    m = re.search(r"<!doctype html.*?</html\s*>|<html\b.*?</html\s*>", s, re.S | re.I)
    if m and '\\n' not in m.group(0)[:200]:
        return m.group(0).strip()
    bl = re.findall(r"```[\w+#-]*[ \t]*\n(.*?)\n?```", s, re.S)
    bl = [b for b in bl if not b.lstrip().startswith("{\"codigo\"")]
    return max(bl, key=len).strip() if bl else ""


__all__ = ["CHARLA", "ORDEN", "CODIGO", "LARGO", "NUBE_ORDEN", "NUBE_CN", "trabajo", "nube", "sirve_texto", "sin_censura", "cabe", "nota", "locales",
           "host_ollama", "es_de_aqui", "contexto", "causa_ollama", "es_cupo_diario", "resumen", "rescata_codigo", "RespuestaMala", "lee_json", "es_json"]
