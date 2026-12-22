"""12.119: encontrar los motores de IA local que ya están instalados y abiertos en el equipo.

Idea tomada de Locally Uncensored (LU): en vez de instalar otro motor, mirar cuáles ya hay corriendo (Ollama, LM Studio,
Jan, KoboldCpp, llama.cpp, LocalAI, vLLM, GPT4All o la «Local API» de LU) y ofrecer usarlos. No se copió código de LU
(su licencia es AGPL): solo se tocan las direcciones estándar de cada motor, en este mismo equipo (127.0.0.1).

Lógica pura: qué puertos mirar y cómo leer lo que responden. jarvis hace las peticiones.
"""
import json
import re
import unicodedata

# (id, nombre, puerto, ruta, tipo). tipo «ollama»: se usa con el proveedor Ollama; «openai»: con «API personalizada».
ENGINES = (
    ("ollama", "Ollama", 11434, "/api/tags", "ollama"),
    ("lmstudio", "LM Studio", 1234, "/v1/models", "openai"),
    ("jan", "Jan", 1337, "/v1/models", "openai"),
    ("koboldcpp", "KoboldCpp", 5001, "/v1/models", "openai"),
    ("llamacpp", "llama.cpp o LocalAI", 8080, "/v1/models", "openai"),
    ("vllm", "vLLM", 8000, "/v1/models", "openai"),
    ("gpt4all", "GPT4All", 4891, "/v1/models", "openai"),
    ("lu", "Locally Uncensored (Local API)", 8129, "/v1/models", "openai"),
)
SKIP_PORTS = {5000, 8091, 8092}       # el HUD de Jarvis y su propio motor (no son «otros» motores)


def url(port, path, host="127.0.0.1"):
    return f"http://{host}:{port}{path}"


def base_url(port, host="127.0.0.1"):
    return f"http://{host}:{port}/v1"


def parse_models(kind, body):
    """La respuesta del motor → la lista de modelos que tiene (nombres)."""
    try:
        d = json.loads(body or "{}")
    except ValueError:
        return []
    if kind == "ollama":
        return [m.get("name") or m.get("model") for m in d.get("models") or [] if m.get("name") or m.get("model")]
    return [m.get("id") for m in d.get("data") or [] if isinstance(m, dict) and m.get("id")]


_EMBED = re.compile(r"embed|bge|e5-|nomic|rerank|whisper|clip|tts", re.I)


def chat_models(models):
    """Sin los modelos que no conversan (los de vectores, voz o imágenes)."""
    return [m for m in models if not _EMBED.search(m)]


def found(eid, status, body):
    """Una respuesta del puerto → lo encontrado, o None si ahí no hay ese motor.
    status 401/403: el motor está, pero pide una clave (se pone en Ajustes, nunca por chat)."""
    spec = next((e for e in ENGINES if e[0] == eid), None)
    if not spec or status is None:
        return None
    _eid, name, port, _path, kind = spec
    if status in (401, 403):
        return {"id": eid, "nombre": name, "puerto": port, "tipo": kind, "modelos": [], "clave": True}
    if status != 200:
        return None
    models = chat_models(parse_models(kind, body))
    if kind != "ollama" and not models and '"data"' not in str(body or ""):
        return None                                  # respondió algo, pero no es un motor de IA
    return {"id": eid, "nombre": name, "puerto": port, "tipo": kind, "modelos": models, "clave": False}


def spoken(items):
    if not items:
        return ("No encontré motores de IA abiertos en este equipo (Ollama, LM Studio, Jan, KoboldCpp, llama.cpp, LocalAI, "
                "vLLM o GPT4All). Si tiene uno, ábralo y vuelva a preguntarme. Jarvis también trae su propia IA local en Ajustes.")
    parts = []
    for it in items:
        if it["clave"]:
            parts.append(f"{it['nombre']} (pide una clave: póngala en Ajustes, sección de la IA)")
        elif it["modelos"]:
            more = f" y {len(it['modelos']) - 2} más" if len(it["modelos"]) > 2 else ""
            parts.append(f"{it['nombre']} con {', '.join(it['modelos'][:2])}{more}")
        else:
            parts.append(f"{it['nombre']} (abierto, pero sin modelos cargados)")
    head = "Encontré " + ("este motor" if len(items) == 1 else f"{len(items)} motores") + " de IA en su equipo: "
    return head + "; ".join(parts) + ". Para usarlo, dígame «usa " + items[0]["nombre"].split(" (")[0] + "»."


def norm(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s.]", " ", "".join(c for c in t if unicodedata.category(c) != "Mn"))).strip()


_ALIASES = {"ollama": "ollama", "lm studio": "lmstudio", "lmstudio": "lmstudio", "jan": "jan", "kobold": "koboldcpp",
            "koboldcpp": "koboldcpp", "kobold cpp": "koboldcpp", "llama.cpp": "llamacpp", "llama cpp": "llamacpp",
            "localai": "llamacpp", "local ai": "llamacpp", "vllm": "vllm", "gpt4all": "gpt4all", "gpt 4 all": "gpt4all",
            "locally uncensored": "lu"}
_SCAN = re.compile(r"^(?:que|cuales) (?:motores|ias?|modelos) (?:de ia )?(?:locales )?(?:tengo|hay)(?: instalad[oa]s| abiert[oa]s)?"
                   r"(?: en (?:mi|el|este) (?:equipo|computador|pc|portatil))?$"
                   r"|^(?:busca|detecta|encuentra|escanea)(?:me)? (?:los |las )?(?:motores|ias?) (?:de ia )?(?:locales|en (?:mi|el|este) "
                   r"(?:equipo|computador|pc|portatil))(?: en (?:mi|el|este) (?:equipo|computador|pc|portatil))?$"
                   r"|^(?:hay|tengo) (?:algun|algún)? ?motor(?:es)? de ia (?:local|en (?:mi|el|este) (?:equipo|computador|pc))$")
_USE = re.compile(r"^(?:usa|usar|conecta(?:te)?(?: con| a)?|cambia(?:te)? a|pasate a) (?:el motor (?:de )?|la ia de )?"
                  r"(ollama|lm ?studio|jan|kobold(?: ?cpp)?|llama\.? ?cpp|local ?ai|vllm|gpt ?4 ?all|locally uncensored)"
                  r"(?: como (?:ia|cerebro))?$")


def parse(t):
    """→ ("buscar",) | ("usar", id) | None"""
    t = norm(t)
    if _SCAN.match(t):
        return ("buscar",)
    m = _USE.match(t)
    if m:
        key = m.group(1).replace("  ", " ")
        eid = _ALIASES.get(key) or _ALIASES.get(key.replace(" ", "")) or _ALIASES.get(re.sub(r"\s+", " ", key))
        if eid:
            return ("usar", eid)
    return None


def settings_for(it):
    """Qué guardar en Ajustes para usar ese motor como la IA de Jarvis."""
    model = (it.get("modelos") or [""])[0]
    if it["tipo"] == "ollama":
        out = {"ai_provider": "ollama", "ollama_host": f"http://127.0.0.1:{it['puerto']}"}
        if model:
            out["ollama_model"] = model
        return out
    out = {"ai_provider": "openai", "openai_base_url": base_url(it["puerto"])}
    if model:
        out["openai_model"] = model
    return out
