"""12.158 (lógica pura): permisos por programa: cuáles no puede ver Jarvis y en cuáles pide tu «sí» para cada clic."""
import re
import unicodedata

NUNCA, PREGUNTA = "nunca", "pregunta"
ALIAS = {"word": "winword", "powerpoint": "powerpnt", "edge": "msedge", "correo": "outlook", "bloc de notas": "notepad", "explorador": "explorer", "explorador de archivos": "explorer",
         "calculadora": "calculatorapp", "google chrome": "chrome", "microsoft edge": "msedge", "teams": "ms-teams", "vs code": "code", "visual studio code": "code"}


def norm(t):
    t = "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s.-]", " ", t)).strip(" .")


def lee(texto):
    """«Nequi = nunca» por línea → [{"n", "modo"}]"""
    out, vistos = [], set()
    for ln in str(texto or "").splitlines():
        m = re.match(r"^\s*(.{2,60}?)\s*[=:]\s*(nunca|no|pregunta|preguntar|permiso)\s*$", ln, re.I)
        k = norm(m.group(1)) if m else ""
        if len(k) > 1 and k not in vistos:
            vistos.add(k)
            out.append({"n": m.group(1).strip(), "modo": NUNCA if m.group(2).lower() in ("nunca", "no") else PREGUNTA})
    return out[:40]


def escribe(reglas):
    return "\n".join(f"{r['n']} = {r['modo']}" for r in reglas)


def _encaja(n, exe, titulo):
    k, e, t = norm(n), re.sub(r"\.exe$", "", norm(exe)), norm(titulo)
    a = ALIAS.get(k, "")
    if e and (e == a or e == k or (len(k) > 3 and k.replace(" ", "") in e.replace(" ", ""))):
        return True
    return bool(t) and bool(re.search(rf"(?<!\w){re.escape(k)}(?!\w)", t))


def regla(reglas, exe="", titulo=""):
    """"nunca" · "pregunta" · "". Si coinciden dos, manda la más estricta."""
    ms = {r["modo"] for r in reglas if _encaja(r["n"], exe, titulo)}
    return NUNCA if NUNCA in ms else PREGUNTA if ms else ""


def pon(reglas, n, modo):
    return [r for r in reglas if norm(r["n"]) != norm(n)] + ([{"n": n.strip()[:60], "modo": modo}] if modo else [])


def tapa(img, ventanas, x0=0, y0=0, escala=1.0):
    """Pinta de negro lo que se ve de las ventanas prohibidas. ventanas: de la de más arriba a la de más abajo, [(x1, y1, x2, y2, ¿prohibida?)]
    en píxeles de pantalla. → (imagen, ¿tapó algo?)"""
    if not any(v[4] for v in ventanas):
        return img, False
    from PIL import Image, ImageDraw
    m = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(m)
    for x1, y1, x2, y2, no in reversed(ventanas):          # de abajo hacia arriba: la que está encima tapa a la otra
        a, b, c, e = (int((x1 - x0) * escala), int((y1 - y0) * escala), int((x2 - x0) * escala) - 1, int((y2 - y0) * escala) - 1)
        if c >= a and e >= b:
            d.rectangle((a, b, c, e), fill=255 if no else 0)
    if not m.getbbox():
        return img, False
    img = img.convert("RGB").copy()
    img.paste((0, 0, 0), (0, 0), m)
    return img, True


# ---------------------------------------------------------------- lo que se dice
_J = r"^(?:jarvis )?(?:por favor )?"
_ART = r"(?:a |al |el |la |los |las |mi |mis |lo de |en |de )*(?:programa |aplicacion |app |ventana |pagina )?(?:de |del )?(?:el |la |mi )?"
_X = r"(?P<x>[\w][\w .-]{1,50}?)"
_NOVE = re.compile(_J + rf"(?:(?:nunca|no) (?:me )?(?:mires|veas|captures|espies)(?: mas| nunca)?|prohibete (?:ver|mirar)|prohibe(?: ver| mirar)|no puedes (?:ver|mirar)) {_ART}{_X}$")
_PIDE = re.compile(_J + rf"(?:(?:pide|pideme|pregunta|preguntame)(?: permiso| aprobacion| mi permiso| mi aprobacion)? (?:en|antes de|para|por) (?:cada clic|todos los clics|cada cosa|hacer clic|tocar|dar clic|pulsar)(?: en| de| dentro de| algo en)?|"
                   rf"no (?:toques|hagas clic en|pulses nada en)(?: nada (?:en|de))?) {_ART}{_X}(?: sin (?:permiso|preguntarme|preguntar|mi permiso|avisarme))?$")
_QUITA = re.compile(_J + rf"(?:ya puedes (?:volver a )?(?:ver|mirar|tocar)|vuelve a (?:ver|mirar|tocar)|puedes volver a (?:ver|mirar|tocar)|deja de (?:pedir|pedirme|preguntar|preguntarme)(?: permiso)? (?:en|por|para)|"
                    rf"quita(?:le)? (?:el permiso|la regla|la restriccion|el bloqueo|la prohibicion) (?:de|a|para)) {_ART}{_X}(?: otra vez| de nuevo)?$|" + _J + rf"(?:deja|dejate|puedes) (?:ver|mirar|tocar) {_ART}(?P<y>[\w][\w .-]{{1,50}}?) (?:otra vez|de nuevo)$")
_LISTA = re.compile(_J + r"(?:que|cuales) (?:programas|aplicaciones|apps|ventanas) (?:no puedes|tienes prohibid[oa]s?|tienes bloquead[oa]s?|te prohibi)(?: (?:ver|mirar|tocar|de ver))?$|" + _J +
                    r"(?:muestrame |dime |cuales son )?(?:los |mis )?permisos (?:por|de los|de cada) programas?$")
_NO_ES = re.compile(r"^(?:pantalla|la pantalla|celular|telefono|camara|eso|esto|aqui|ahi|nada|hora|tele(?:vision)?|novelas?|mis? (?:cara|pantalla)|televisor|futuro|atras|asi|hacer .*|que .*)$")
ESTE = re.compile(r"^(?:este|esta|esto|este programa|esta ventana|esta aplicacion|programa|ventana|aplicacion)$")


def pide(texto):
    """→ ("nunca" | "pregunta" | "quita", nombre como lo escribiste) · ("lista", "") · None"""
    n = norm(texto)
    if re.match(_J + r"no toques (?!nada )", n) and not re.search(r" sin (?:mi )?(?:permiso|pregunt|avis)", n):
        return None                                        # «no toques música» no es un permiso
    if _LISTA.match(n):
        return "lista", ""
    for k, rx in ((NUNCA, _NOVE), (PREGUNTA, _PIDE), ("quita", _QUITA)):
        m = rx.match(n)
        x = m and (m.group("x") or m.groupdict().get("y"))
        if x and not _NO_ES.match(x):
            if re.search(r"\b(?:est[ea]|este programa|esta ventana)$", n) or ESTE.match(x):
                return k, "este"
            ws = str(texto).split()
            for i in range(len(ws)):
                for j in range(len(ws), i, -1):
                    if norm(" ".join(ws[i:j])) == x:
                        return k, " ".join(ws[i:j]).strip(" .,;:¿?¡!\"«»")
            return k, x
    return None


__all__ = ["NUNCA", "PREGUNTA", "lee", "escribe", "regla", "pon", "tapa", "pide", "norm"]
