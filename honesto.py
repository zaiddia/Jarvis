"""12.135 (lógica pura): que la IA de conversación no diga «¡hecho!» cuando nadie hizo nada, y que las fórmulas lleguen enteras.

Cuando una orden no la reconoce ninguna función, responde la IA de conversación, que no puede tocar nada del equipo. A veces, igual, contesta
«¡Hecho! He agregado…». Eso es falso siempre que hable de algo de afuera (un archivo, un trabajo, la agenda…), y aquí se cambia por la verdad.
"""
import re
import unicodedata


def norm(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return re.sub(r"\s+", " ", "".join(c for c in t if unicodedata.category(c) != "Mn")).strip()


_HICE = (r"(?:incluido|agregado|anadido|adicionado|creado|guardado|enviado|mandado|abierto|cerrado|cambiado|actualizado|modificado|corregido|borrado|eliminado|programado|anotado|registrado|configurado|"
         r"instalado|puesto|quitado|movido|renombrado|descargado|impreso|publicado|subido|ajustado|activado|desactivado|insertado|reemplazado)")
_DICE = re.compile(rf"\b(?:ya )?(?:he|hemos) {_HICE}\b|\bya (?:esta|quedo|quedaron|estan) {_HICE[:-1]}|lista?s?|hech[oa]s?)\b|^\W*(?:ya )?(?:hecho|listo)\b(?! para)")
_ORDEN = re.compile(r"^(?:(?:jarvis|ahora|y|tambien|por favor|oye|bueno)[\s,]+)*(?:quiero que |necesito que |puedes |podrias |me )?(?:agreg|anad|inclu|adicion|pon|quit|cambi|corrig|corrij|modific|actualiz|guard|envi|mand|abr|cierr|cerr|borr|elimin|"
                    r"program|anot|registr|configur|instal|muev|mov|renombr|descarg|imprim|public|sub[ei]|ajust|activ|desactiv|insert|reempla|coloc|met[ae]|crea|haz|hag|arregl)\w*\b")
_AFUERA = re.compile(r"\b(?:trabajos?|archivos?|documentos?|paginas?|carpetas?|agenda|calendario|recordatorios?|alarmas?|correos?|mensajes?|whatsapp|telegram|antigravity|word|excel|power ?point|presentacion|"
                     r"planillas?|programas?|aplicacion|ventana|equipo|computador|pc|juego|proyecto|ajustes|configuracion|notas|tareas?|lista|drive|impresora|volumen|brillo|escritorio|descargas|bandeja|navegador)\b")
_TEXTO = re.compile(r"\b(?:cuentos?|poemas?|historias?|cartas?|chistes?|cancion|resumen|oracion|frases?|parrafos?|versos?|adivinanzas?|discurso|ensayo|explicacion)\b")
VERDAD = "Eso no lo hice: no reconocí la orden y no quiero decirte que quedó cuando no es así. Dímelo de otra forma"


def promesa(pedido, respuesta):
    """¿Dice que hizo algo de afuera que nadie hizo?"""
    p, r = norm(pedido), norm(respuesta)
    if len(r) > 900 or not _ORDEN.match(p) or p.endswith("?") or _TEXTO.search(p):       # escribir un texto en el chat sí lo hace la IA
        return False
    return bool(_DICE.search(r[:400]) and _AFUERA.search(p + " " + r))


def corregir(pedido, respuesta):
    if not promesa(pedido, respuesta):
        return respuesta
    if "gravity" in norm(pedido):
        return VERDAD + ", por ejemplo: «Antigravity, agrégale dos ejercicios»."
    return VERDAD + ", empezando por lo que quieres que haga y con el nombre del archivo o del programa."


# ============================================================================ FÓRMULAS DENTRO DE UN JSON
# La IA escribe «\frac» con una sola barra: en JSON eso es «salto de página» + «rac». Se dobla la barra de las órdenes de LaTeX.
_LATEX = re.compile(r"(?<!\\)((?:\\\\)*)\\(?=(?:frac|dfrac|tfrac|forall|flat|beta|bar|binom|begin|boxed|bullet|big|bot|backslash|times|theta|text(?:bf|it|rm)?|tan|tanh|tau|triangle|therefore|top|"
                    r"nabla|neq|notin|neg|rho|right|rightarrow|rangle|rceil|rfloor|rm|bf|frown)(?![a-z]))")
_MALA = re.compile(r'(?<!\\)((?:\\\\)*)\\(?!["\\/bfnrt]|u[0-9a-fA-F]{4})')


def latex_json(raw):
    if not isinstance(raw, str) or "\\" not in raw:
        return raw
    return _MALA.sub(lambda m: m.group(1) + "\\\\", _LATEX.sub(lambda m: m.group(1) + "\\\\", raw))
