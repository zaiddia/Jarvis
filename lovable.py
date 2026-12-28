"""12.146 (lógica pura): «crea en Lovable una aplicación para…». De una idea corta a una instrucción completa y su enlace oficial.

El enlace solo deja el texto escrito en Lovable: quien lo envía, y gasta sus créditos, es la persona. Las reglas de privacidad las pone este
archivo, no la IA, porque muchas aplicaciones hechas así han dejado datos de estudiantes a la vista.
"""
import re
import urllib.parse

import agenteweb as AW

norm = AW.norm
TOPE = 7000
_V = r"(?:crea|creame|haz|hazme|construye|construyeme|arma|armame|genera|generame|prepara|preparame|disena|diseñame|disename)"
_EN = r"(?:en|con|usando) lovable"
_CREA = [re.compile(rf"^(?:jarvis )?{_V} {_EN} (.+)$"), re.compile(rf"^(?:jarvis )?{_V} (.+?) {_EN}$"),
         re.compile(r"^(?:jarvis )?(?:pidele|dile|solicitale) a lovable (?:que (?:me )?(?:haga|cree|construya|arme|genere) |crear |hacer |construir )?(.+)$")]
_OTRAS = (("abre", re.compile(r"^(?:jarvis )?(?:abre|abreme|entra a) lovable$")),
          ("otra", re.compile(r"^(?:jarvis )?(?:abre|repite|vuelve a abrir|copia|muestrame) (?:otra vez )?(?:la |mi )?(?:ultima )?instruccion (?:de|para|en) lovable$")))
_DATOS = re.compile(r"\b(?:notas|calificaciones|asistencia|boletin(?:es)?|planilla|observador|datos de (?:mis |los )?(?:estudiantes|alumnos)|lista de (?:mis |los )?(?:estudiantes|alumnos)|acudientes|padres de familia|registro de estudiantes)\b")
REGLAS = """REGLAS QUE NO PUEDES CAMBIAR
- Toda la interfaz en español de Colombia, clara para estudiantes, y cómoda en celulares sencillos.
- No pidas, guardes ni muestres datos personales reales: ni nombres completos, ni documentos, ni correos, ni fotos, ni teléfonos. Si hace falta distinguir a alguien, usa un apodo inventado.
- Usa solo datos de ejemplo claramente ficticios.
- No agregues inicio de sesión, base de datos, pagos ni servicios externos, salvo que la descripción de arriba los pida de forma expresa. Lo que haya que recordar, guárdalo en el navegador.
- Si la descripción pide base de datos: activa seguridad por filas en todas las tablas, que nadie sin permiso pueda leer ni cambiar nada, y no dejes claves en el código de la página.
- Haz primero una versión pequeña que funcione completa. No agregues secciones que no se pidieron."""


def orden(t):
    """→ ("crea", idea) | ("abre", "") | ("otra", "") o None."""
    n = norm(t)
    for k, r in _OTRAS:
        if r.match(n):
            return k, ""
    for r in _CREA:
        m = r.match(n)
        if m and len(m.group(1)) >= 6:
            return "crea", m.group(1).strip()
    return None


def pide_datos(idea):
    """¿La idea necesita datos de estudiantes? Entonces se advierte."""
    return bool(_DATOS.search(norm(idea)))


def prompt(idea):
    return f"""Un docente de colegio en Colombia quiere que un constructor de aplicaciones con IA le haga esto: «{idea}».
Escribe la descripción que se le va a entregar a ese constructor, en español, en texto corrido con títulos cortos y viñetas, de 250 a 450 palabras:
- Qué es y para quién, en una frase.
- Pantallas (máximo 4) y qué se hace en cada una.
- Cómo funciona paso a paso: reglas, ejercicios o cálculos, con 2 o 3 ejemplos concretos y correctos del tema.
- Qué ve la persona cuando acierta, se equivoca o termina.
- Aspecto: un estilo definido y colores que tengan que ver con el tema, sin personajes ni marcas conocidas.
No inventes funciones que no se deduzcan de lo pedido, no menciones nombres de personas y no hables de precios ni de créditos.
Responde solo con la descripción."""


def arma(idea, cuerpo=""):
    """La instrucción final: la descripción (de la IA o, si no hubo, la idea) y las reglas fijas."""
    c = re.sub(r"\n{3,}", "\n\n", re.sub(r"^```\w*\n?|```$", "", str(cuerpo or "").strip(), flags=re.M)).strip()
    if len(c) < 150:
        c = "Explica cada paso con ejemplos correctos y dale a la persona una respuesta clara cuando acierta y cuando se equivoca."
    return f"Construye esta aplicación: {idea}.\n\n{c[:TOPE - 2000]}\n\n{REGLAS}"


def enlace(texto):
    return "https://lovable.dev/#prompt=" + urllib.parse.quote(texto[:TOPE], safe="")


__all__ = ["orden", "pide_datos", "prompt", "arma", "enlace", "REGLAS"]
