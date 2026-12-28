"""12.146: «crea en Lovable una aplicación para practicar fracciones»: Jarvis escribe la instrucción, le quita los nombres de tus estudiantes y la deja escrita en Lovable.

Tú la revisas y pulsas enviar con tu cuenta. La lógica está en lovable.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import os
import secrets
import time

import animar
import lovable as LV
import skills
from nucleo import J, consumo

lv146 = {"busy": False, "texto": "", "codigos": {}}
_O146 = "LOVABLE"


def lv146_limpio(txt):
    """Sin los nombres de tus listas, aunque tengas apagado el ajuste que los oculta: esto va a un sitio de terceros."""
    return consumo._scrub_text(txt, {"by": {}, "back": {}}) if len(consumo._plain(txt)) == len(txt) else ("" if J.privacy_names_in(txt) else txt)


@J.app.route("/lovable/<code>")
def lovable146(code):
    """El salto a Lovable. Windows corta los enlaces largos, así que el navegador lo recibe de aquí; cada código sirve una vez."""
    from flask import abort, redirect
    u = lv146["codigos"].pop(code, "")
    if not u:
        abort(404)
    r = redirect(u, 302)
    r.headers["Cache-Control"] = "no-store"
    r.headers["Referrer-Policy"] = "no-referrer"
    return r


def _abre146(txt):
    """Abre Lovable con el texto escrito. → True si además quedó copiado."""
    code = secrets.token_urlsafe(8)
    lv146["codigos"] = {code: LV.enlace(txt)}
    J.webbrowser.open(J.URL + f"/lovable/{code}")
    try:
        skills.pyperclip.copy(txt)
        return True
    except Exception as e:                                   # noqa: BLE001
        J.log_terminal(f"Lovable: no pude copiar ({str(e)[:80]}).", "AVISO")
        return False


def lv146_hace(idea):
    """→ la instrucción completa y si la IA la amplió. ValueError si no se le pudieron quitar los nombres."""
    idea, cuerpo = lv146_limpio(idea), ""
    if not idea:
        raise ValueError("la idea trae nombres de estudiantes que no pude quitar")
    if J.state.get("ai") == "ok":
        try:
            cuerpo = J.ai_chat([{"role": "user", "content": LV.prompt(idea)}], max_tokens=2500)
        except J.AIError as e:
            J.log_terminal(f"Lovable: la IA no amplió la idea ({e.why}).", "AVISO")
    cuerpo = str(cuerpo or "").strip()
    txt = lv146_limpio(LV.arma(idea, cuerpo))
    if not txt:
        raise ValueError("la instrucción trae nombres de estudiantes que no pude quitar")
    return txt, len(cuerpo) >= 150


def lovable146_voice(text, t):
    o = LV.orden(t)
    if not o:
        return False
    if getattr(J._tl, "remote", False):
        J.reply("Eso lo hacemos frente al computador: abro Lovable allá y tú lo envías con tu cuenta.", _O146)
        return True
    q, idea = o
    if q == "abre":
        J.webbrowser.open("https://lovable.dev/dashboard")
        J.reply("Abrí Lovable.", _O146)
        return True
    if q == "otra":
        if not lv146["texto"]:
            J.reply("Todavía no hay ninguna. Dime «crea en Lovable una aplicación para practicar fracciones».", _O146)
        else:
            _abre146(lv146["texto"])
            J.reply("Abrí Lovable otra vez con la misma instrucción.", _O146)
        return True
    if lv146["busy"]:
        J.reply("Estoy escribiendo la instrucción anterior. Te aviso al terminar.", _O146)
        return True
    if J.is_offline():
        J.reply("Para abrir Lovable necesito internet.", _O146)
        return True
    from collage import _tal_cual
    idea = _tal_cual(text, idea)
    aviso = " Ojo: no pongas ahí notas ni datos reales de estudiantes; le pido que use datos inventados." if LV.pide_datos(idea) else ""
    J.reply(f"Escribo la instrucción para Lovable y te la abro.{aviso}", _O146)

    def work():
        lv146["busy"] = True
        try:
            txt, amplia = lv146_hace(idea)
        except ValueError as e:
            J.notify(f"No la mandé: {e}. Repítemela sin nombres.", _O146)
            return
        finally:
            lv146["busy"] = False
        lv146["texto"] = txt
        try:
            d = os.path.join(J.settings["output_dir"], "Lovable")
            os.makedirs(d, exist_ok=True)
            p = os.path.join(d, animar.safe_name(idea)[:50] + time.strftime(" %Y-%m-%d %H%M%S") + ".txt")
            with open(p, "w", encoding="utf-8") as f:
                f.write(txt)
            J.generated_files.add(p)
        except OSError as e:
            J.log_terminal(f"Lovable: no pude guardar la instrucción ({e}).", "AVISO")
        cop = _abre146(txt)
        J.notify("Abrí Lovable con la instrucción escrita" + ("" if amplia else ", en versión corta porque la IA no respondió") + ". Revísala y pulsa enviar: ahí empieza a construir y gasta tus créditos." +
                 (" Si no aparece, pégala con Ctrl+V." if cop else " Si no aparece, está en Documentos, Jarvis, Lovable."), _O146)
    J.start_job("Escribiendo la instrucción para Lovable", work, "lovable")
    return True


__all__ = ["lv146", "lv146_hace", "lv146_limpio", "lovable146_voice"]
