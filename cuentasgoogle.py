"""12.161 (lógica pura): varias cuentas de Google (la del colegio y la personal). Una es la principal; las demás quedan al lado y también se leen.

Cada cuenta es un diccionario con los mismos ajustes que Jarvis usa para la principal, así que cambiar de cuenta es cambiar esos valores.
"""
import json
import re
import unicodedata
import uuid

MAX = 5
CAMPOS = ("classroom_refresh", "google_scopes", "email_address", "email_app_password", "drive_folder_id")


def norm(t):
    t = "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^\w@. ]+", " ", t)).strip()


def lee(txt):
    """El ajuste guardado → las otras cuentas (sin la principal)."""
    try:
        d = json.loads(txt or "[]")
    except ValueError:
        return []
    return [{**{c: "" for c in CAMPOS}, "nombre": "", **{k: str(v) for k, v in x.items() if k in CAMPOS + ("id", "nombre")}} for x in d if isinstance(x, dict) and x.get("id")][:MAX - 1] if isinstance(d, list) else []


def texto(cs):
    return json.dumps(cs, ensure_ascii=False)


def principal(s):
    """La cuenta que está puesta ahora, o None si no hay ninguna."""
    if not (s.get("classroom_refresh") or s.get("email_address")):
        return None
    return dict({c: str(s.get(c) or "") for c in CAMPOS}, id="p", nombre=str(s.get("google_name") or ""))


def rotulo(c):
    return c.get("nombre") or c.get("email_address") or "otra cuenta"


def sirve(c):
    """¿Con esta cuenta se puede leer correo?"""
    return bool(c.get("classroom_refresh") and "gmail" in c.get("google_scopes", "") or c.get("email_address") and c.get("email_app_password"))


def agrega(cs, nueva, actual=None):
    """→ (cuentas, mensaje de error). La misma dirección se reemplaza, no se repite."""
    dirs = norm(nueva.get("email_address"))
    if actual and dirs and norm(actual.get("email_address")) == dirs:
        return cs, "Esa cuenta ya es la principal."
    cs = [c for c in cs if not dirs or norm(c["email_address"]) != dirs]
    if len(cs) >= MAX - 1:
        return cs, f"Ya tienes {MAX} cuentas. Quita una primero."
    return cs + [{**{c: "" for c in CAMPOS}, "nombre": "", **nueva, "id": uuid.uuid4().hex[:8]}], ""


def cambia(s, cs, i):
    """Pone la cuenta «i» de principal. → (ajustes que cambian, las demás cuentas) o None."""
    nueva = next((c for c in cs if c["id"] == i), None)
    if not nueva:
        return None
    vieja = principal(s)
    demas = [c for c in cs if c["id"] != i]
    if vieja:
        demas.insert(0, dict(vieja, id=uuid.uuid4().hex[:8]))
    return dict({c: nueva[c] for c in CAMPOS}, google_name=nueva.get("nombre", "")), demas


_TIPO = {"colegio": r"colegio|institucional|escuela|institucion|trabajo|docente|edu", "personal": r"personal|mia|privada|casa|gmail"}


def busca(cs, dicho):
    """La cuenta de la que habla la persona: por nombre, por dirección o por tipo («la del colegio»)."""
    n = re.sub(r"^(?:la |el |mi )?(?:cuenta )?(?:de |del |la )*", "", norm(dicho))
    if not n:
        return None
    for c in cs:
        if n in (norm(c["nombre"]), norm(c["email_address"])):
            return c
    for c in cs:
        if c["nombre"] and (norm(c["nombre"]) in n or n in norm(c["nombre"])) or len(n) > 3 and n in norm(c["email_address"]):
            return c
    for rx in _TIPO.values():
        if re.search(rf"\b(?:{rx})\b", n):
            k = [c for c in cs if re.search(rf"\b(?:{rx})\b", norm(c["nombre"]))] or [c for c in cs if c["email_address"] and bool(re.search(r"\.edu|edu\.", c["email_address"])) == ("colegio" in rx)]
            if len(k) == 1:
                return k[0]
    return None


_J = r"^(?:jarvis )?(?:por favor )?"
_USA = re.compile(_J + r"(?:usa|cambia(?:te)? a|pasa(?:te)? a|pon|trabaja con) (?:la |mi )?cuenta (?:de google )?(?:de |del |la )?(.+)$")
_CUALES = re.compile(_J + r"(?:que|cuales|cuantas|muestra(?:me)?|dime)(?: son)? (?:mis )?cuentas(?: de (?:google|correo|gmail))?(?: (?:tengo|hay|estan)(?: conectadas)?)?$")
_OTRA = re.compile(_J + r"(?:conecta|agrega|anade|suma) (?:otra|una segunda|una|mi otra) cuenta(?: de (?:google|gmail|correo))?$")
_QUITA = re.compile(_J + r"(?:quita|desconecta|olvida|borra) (?:la |mi )?cuenta (?:de google )?(?:de |del |la )?(.+)$")
_LLAMA = re.compile(_J + r"(?:llama|nombra) (?:a )?(?:esta|la|mi) cuenta(?: (?:de google|principal|actual))? (?:como )?(.+)$")


def orden(t):
    n = norm(t).replace("?", "").strip(" .")
    for k, rx in (("cuales", _CUALES), ("otra", _OTRA), ("nombra", _LLAMA), ("quita", _QUITA), ("usa", _USA)):
        m = rx.match(n)
        if m:
            return k, (m.group(1).strip() if m.re.groups else "")
    return None
