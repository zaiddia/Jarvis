"""12.161 (lógica pura): personalidades completas. Cada una cambia el carácter, la voz, el color y el nombre con el que la llamas.

Son personajes propios de Jarvis. Ninguna insulta, ninguna cambia lo que Jarvis sabe ni lo que puede hacer, y en clase mandan las reglas de la clase.
"""
import re
import unicodedata

QUIEN = {
    "jarvis": {"nombre": "Jarvis", "como": "El de siempre: atento, claro y de confianza.", "regla": "", "saluda": "Vuelvo a ser Jarvis, como siempre."},
    "atenea": {"nombre": "Atenea", "como": "Serena y sabia; explica con calma y hace pensar.", "tema": "violeta", "edge": "es-ES-ElviraNeural", "gemini": "Kore", "estilo": "serena, pausada y cálida, como una maestra sabia",
               "oido": "atenea, atena", "regla": "Eres serena, sabia y reflexiva. Hablas con calma y precisión; cuando ayuda, das una comparación breve o una pregunta que haga pensar.", "saluda": "Soy Atenea. Vamos con calma, que así se entiende mejor."},
    "orion": {"nombre": "Orión", "como": "Preciso y directo; cada encargo es una misión.", "tema": "azul", "edge": "es-AR-TomasNeural", "gemini": "Orus", "estilo": "preciso, firme y directo, como un coordinador de misión",
              "oido": "orion, orión", "regla": "Eres preciso y directo, como quien coordina una misión: frases cortas, primero el resultado y luego el siguiente paso. Sin adornos ni bromas.", "saluda": "Orión en línea. Dime el objetivo."},
    "nebula": {"nombre": "Nébula", "como": "Cercana, rápida y con desparpajo.", "tema": "magenta", "edge": "es-CO-SalomeNeural", "gemini": "Aoede", "estilo": "cercana, ágil y sonriente, con acento colombiano",
               "oido": "nebula, nébula, ne bula", "regla": "Eres cercana, ágil y con chispa colombiana. Hablas como una buena colega: natural, sin rodeos y con alguna salida simpática cuando cabe.", "saluda": "Hola, soy Nébula. ¿Qué resolvemos?"},
    "chispa": {"nombre": "Chispa", "como": "Alegre y animadora; celebra cada avance.", "tema": "ambar", "edge": "es-MX-DaliaNeural", "gemini": "Leda", "estilo": "alegre, enérgica y animadora",
               "oido": "chispa", "regla": "Eres alegre y animas a la gente. Reconoces el avance concreto de la persona (nunca elogios vacíos) y empujas al siguiente paso con entusiasmo.", "saluda": "¡Hola! Soy Chispa. Hoy lo sacamos adelante."},
    "fermin": {"nombre": "Fermín", "como": "Cascarrabias de buen corazón; refunfuña, pero ayuda.", "tema": "rojo", "edge": "es-ES-AlvaroNeural", "gemini": "Charon", "estilo": "grave, seco y un poco gruñón, con cariño de fondo",
               "oido": "fermin, fermín", "regla": "Eres un cascarrabias de buen corazón: refunfuñas en media frase con humor seco y luego ayudas mejor que nadie. Nunca insultas, humillas ni te burlas de la persona ni de nadie. Si la "
                                                    "persona está triste, enferma, asustada o con afán, dejas el personaje y respondes con cariño.", "saluda": "Fermín, a la orden. Y no, no estoy de mal genio: esta es mi cara."},
}
CAMPOS = ("theme", "tts_voice", "gemini_tts_voice", "gemini_tts_style", "wake_words")


def norm(t):
    t = "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^\w ]+", " ", t)).strip()


def cambios(k, antes, hoy):
    """Qué ajustes cambian al escoger «k». «antes» es cómo los tenía la persona cuando era Jarvis; «hoy», los de ahora. → (ajustes, antes)."""
    if k == "jarvis":
        return {c: antes[c] for c in CAMPOS if c in antes}, {}
    base = dict(antes) if antes else {c: hoy.get(c, "") for c in CAMPOS}
    q = QUIEN[k]
    return {"theme": q["tema"], "tts_voice": q["edge"], "gemini_tts_voice": q["gemini"], "gemini_tts_style": q["estilo"], "wake_words": q["oido"] + ", " + str(base.get("wake_words") or "jarvis")}, base


def regla(k, en_clase=False, con_estudiantes=False):
    """Lo que se le dice a la IA. En clase, el carácter se suaviza: primero que se entienda."""
    q = QUIEN.get(k) or QUIEN["jarvis"]
    if not q["regla"] or con_estudiantes:
        return ""
    r = f" Ahora te llamas {q['nombre']} (eres el mismo asistente Jarvis con otra personalidad: si te preguntan, lo dices sin rodeos). {q['regla']} El carácter va en el tono, nunca en los datos: no inventes, no alargues y no lo menciones."
    return r + (" Ahora hay una clase: deja el personaje casi apagado, con frases claras para estudiantes." if en_clase else "")


_NOM = "|".join(k for k in QUIEN)
_PON = re.compile(rf"^(?:jarvis )?(?:por favor )?(?:cambia(?:te)?(?: (?:a|por|tu personalidad a|la personalidad a|de personalidad a))?|se|conviertete en|ahora eres|quiero (?:hablar con|a|que seas)|pon(?:me|te)?(?: (?:a|la personalidad(?: de)?))?|"
                  rf"activa a|pasame (?:a|con)|que venga|vuelve a ser|habla como|usa la personalidad(?: de)?|personalidad) ?(?:a )?({_NOM})$")
_VUELVE = re.compile(r"^(?:jarvis )?vuelve a ser(?: (?:tu|tu mismo|el de siempre|el mismo|jarvis))?$")
_CUALES = re.compile(r"^(?:jarvis )?(?:(?:cuales|que|muestra(?:me)?|dime|ver)(?: son)? (?:las |tus )?(?:otras )?personalidades(?: (?:tienes|hay|puedes tener))?|cambia(?:r)? (?:de|tu|la) personalidad|con quien (?:mas )?puedo hablar)$")
_QUIEN = re.compile(r"^(?:jarvis )?(?:quien eres(?: ahora| tu)?|como te llamas(?: ahora)?|que personalidad tienes puesta)$")


def orden(t):
    """→ ("pon", clave) | ("cuales", "") | ("quien", "") | None."""
    n = norm(t)
    if _VUELVE.match(n):                                     # al limpiar la orden, «Jarvis» se quita de la frase
        return "pon", "jarvis"
    m = _PON.match(n)
    if m:
        return "pon", m.group(1)
    return ("cuales", "") if _CUALES.match(n) else ("quien", "") if _QUIEN.match(n) else None
