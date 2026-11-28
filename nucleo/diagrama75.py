"""12.75: diagramas de flujo a partir de un programa, para la clase de Tecnología.

  · «Jarvis, haz el diagrama de flujo de este código» (con el código pegado o un archivo de código subido).
  · En el Estudio creativo › Código: el botón «Diagrama de flujo» (también para el programa que acabas de generar).
  · En la tarjeta de un archivo de código subido: «Diagrama de flujo».
Python se lee con su analizador (sin IA y sin ejecutar nada); otros lenguajes los describe la IA como estructura, que
se revisa antes de dibujar. La imagen (PNG) queda en Documentos › Jarvis › Código › Diagramas.
La lógica pura está en diagrama.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import os
import re

import codigo
import diagrama as DG
from nucleo import J
from nucleo import modocodigo as MC


def flow_build(code, name=""):
    """→ (diagramas, lenguaje, cómo se hizo: "analizador" | "ia")."""
    lang = codigo.lang_of(name, code)
    if lang == "Python" or (not name and lang in ("", "Texto")):
        try:
            return DG.from_python(code), "Python", "analizador"
        except SyntaxError:
            if lang == "Python":
                J.log_terminal("El programa tiene errores de sintaxis: el diagrama lo describe la IA.", "CÓDIGO")
    with MC._CodeTask():
        raw = J.ai_chat([{"role": "user", "content": DG.ai_prompt(code, lang or "")}], json_mode=True, max_tokens=4000)
    diagrams = DG.validate(J._extract_json(raw))
    if not diagrams:
        raise ValueError("no pude sacar los pasos de ese código")
    return diagrams, lang, "ia"


def flow_make(code, name="", title=""):
    """Dibuja el diagrama. → dict con ruta (PNG), lenguaje, via, partes (cuántos diagramas) y pasos."""
    code = str(code or "")
    if not code.strip():
        raise ValueError("no hay código para dibujar")
    diagrams, lang, via = J.flow_build(code, name)
    folder = os.path.join(J.settings["output_dir"], "Código", "Diagramas")
    os.makedirs(folder, exist_ok=True)
    base = re.sub(r"[^\w\-]+", "_", os.path.splitext(os.path.basename(name or ""))[0])[:40].strip("_") or "programa"
    path = os.path.join(folder, f"Diagrama de flujo {base} {datetime.datetime.now():%Y-%m-%d %H%M%S}.png")
    DG.render(diagrams, path, title or f"Diagrama de flujo: {name or 'el programa'}")
    J.generated_files.add(path)
    return {"ruta": path, "lenguaje": lang, "via": via, "partes": len(diagrams), "pasos": sum(DG.count(s) for _, s in diagrams)}


def flow_text(r):
    how = ("lo leí con el analizador de Python, así que es exacto" if r["via"] == "analizador" else
           "lo describió la IA; revísalo antes de usarlo en clase")
    parts = f" ({r['partes']} diagramas: el programa y sus funciones)" if r["partes"] > 1 else ""
    return (f"Listo el diagrama de flujo{parts}, con {r['pasos']} pasos: {how}. "
            "Quedó en Documentos › Jarvis › Código › Diagramas, listo para proyectar o imprimir.")


def _d75_open(path):
    if os.environ.get("JARVIS_PRUEBAS"):
        return
    try:
        os.startfile(path)                             # noqa: S606 (Windows: el visor de imágenes)
    except Exception:
        pass


def flow_job(code, name=""):
    def work():
        try:
            r = J.flow_make(code, name)
            msg = J.flow_text(r)
            _d75_open(r["ruta"])
        except J.AIError as e:
            msg = J.ai_error_reply(e)
        except Exception as e:
            J.note_error("CÓDIGO", e)
            msg = f"No pude hacer el diagrama: {str(e)[:150]}"
        J.notify(msg, "CÓDIGO")
    if getattr(J._tl, "capture", None) is not None:
        work()
    else:
        J.start_job("Dibujando el diagrama de flujo", work, "codigo")


def flow_attach(it):
    """Desde la tarjeta del archivo de código subido."""
    J.flow_job(MC._cd_read(it), it["nombre"])


_D75 = re.compile(r"\b(?:haz(?:me)?|dibuja(?:me)?|genera(?:me)?|crea(?:me)?|arma(?:me)?|saca(?:me)?|muestra(?:me)?|dame)\s+(?:el|un)\s+"
                  r"diagrama\s+de\s+flujo\s+(?:de|del|para|a partir de)\s+(?:este|el|ese|mi|esto)?\s*(?:codigo|programa|script|algoritmo)\b")


def diagrama75_voice(text, t):
    if not _D75.search(t):
        return False
    code, name = MC._code_from_text(text), ""
    if not code:
        it = MC._recent_code_file()
        if it:
            code, name = MC._cd_read(it), it["nombre"]
    if not code:
        J.reply("Pega el código después de la orden (por ejemplo «haz el diagrama de flujo de este código:» y debajo el código), "
                "súbelo con el clip, o usa el Estudio creativo › Código.", "CÓDIGO")
        return True
    J.reply(f"Dibujo el diagrama de flujo de {('«' + name + '»') if name else 'tu código'}, sin ejecutarlo…", "CÓDIGO")
    J.flow_job(code, name)
    return True


__all__ = ["flow_attach", "flow_build", "flow_job", "flow_make", "flow_text", "diagrama75_voice", "_D75"]
