"""12.87: modo intérprete y «mira esto con la cámara».

  · Modo intérprete: «sé mi intérprete al inglés», «modo intérprete al portugués», «traduce todo lo que diga al
    francés». Desde ahí, cada cosa que digas Jarvis la dice en ese idioma (con voz de ese idioma) y la muestra en el
    chat y el proyector, hasta «para el intérprete». Con «intérprete entre español e inglés» va en las dos direcciones:
    lo que se diga en español lo pasa al inglés y lo que se diga en inglés, al español (depende de que tu
    reconocimiento de voz entienda el otro idioma). Se apaga solo tras 15 minutos sin hablar.
    Usa la escucha de siempre: no graba nada aparte. Necesita la IA conectada.
  · «Mira esto con la cámara», «¿qué ves por la cámara?»: toma una foto con la cámara y te dice lo que ve (antes miraba
    la pantalla).
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import os
import re
import threading
import time

from nucleo import J

ip87 = {"on": False, "lang": "", "both": False, "last": 0.0, "n": 0}
IP87_IDLE = 15 * 60

_IP_LANGS = r"(ingles|frances|portugues|italiano|aleman|japones|chino|coreano|ruso|arabe|holandes|catalan|hindi|turco|polaco|ucraniano|griego|sueco|rumano|vietnamita|hebreo|indonesio)"
_IP_ON = re.compile(rf"^(?:se|seas|actua como|hazme de|haz de|funciona como|sirveme de) (?:mi )?interprete (?:al|en|de|para el) {_IP_LANGS}$|"
                    rf"^(?:modo|activa el modo|pon el modo|inicia el modo) interprete(?: (?:al|en) {_IP_LANGS})?$|"
                    rf"^(?:traduce|traduceme|interpreta) (?:todo )?(?:lo que (?:diga|digo|hable|vaya diciendo)|todo) (?:al|en) {_IP_LANGS}$|"
                    rf"^(?:interprete|modo interprete) (?:entre )?(?:el )?espanol (?:y|e) (?:el )?{_IP_LANGS}$|"
                    rf"^(?:se|seas) (?:mi )?interprete entre (?:el )?espanol (?:y|e) (?:el )?{_IP_LANGS}$")
_IP_OFF = re.compile(r"^(?:para|pare|deten|detener|termina|apaga|quita|cierra|desactiva|sal del|salir del) (?:el )?(?:modo )?interprete$|"
                     r"^(?:deja de|ya no) (?:traducir|traduzcas|interpretar|interpretes)$|^(?:fin|ya|listo) (?:del )?interprete$|"
                     r"^(?:modo normal|vuelve al espanol|ya puedes dejar de traducir)$")


def ip87_prompt(lang_name, both):
    if both:
        return (f"Eres un intérprete entre español y {lang_name}. Si el texto está en español, tradúcelo al {lang_name}; si está en "
                f"{lang_name} o en otro idioma, tradúcelo al español. Responde SOLO con la traducción, natural y fiel, sin comillas, sin "
                "explicar y sin repetir el original. Al principio pon [ES] si tu traducción está en español o [XX] si está en "
                f"{lang_name}.")
    return (f"Eres un intérprete. Traduce al {lang_name} lo que te dan, natural y fiel, como lo diría una persona. Responde SOLO con "
            "la traducción, sin comillas, sin explicar y sin repetir el original.")


def ip87_parse(raw):
    """→ (texto, va_al_español?)"""
    s = str(raw or "").strip().strip('"«»').strip()
    m = re.match(r"^\[(ES|XX)\]\s*", s, re.I)
    to_es = bool(m and m.group(1).upper() == "ES")
    if m:
        s = s[m.end():]
    return s.split("\n")[0].strip().strip('"«»'), to_es


def ip87_start(lang, both=False):
    LANGS = J.LANGS
    if J.state.get("ai") != "ok":
        return "Para ser tu intérprete necesito la IA conectada (Ajustes › Inteligencia artificial)."
    ip87.update(on=True, lang=lang, both=both, last=time.time(), n=0)
    name = LANGS[lang][0]
    if both:
        conj = "e" if name.startswith(("i", "hi")) else "y"
        return (f"Modo intérprete entre español {conj} {name}. Lo que digan en español lo digo en {name} y lo que digan en {name}, "
                "en español. Para terminar: «para el intérprete».")
    return f"Modo intérprete al {name}. Todo lo que digas lo digo en {name}. Para terminar: «para el intérprete»."


def ip87_stop(why=""):
    n = ip87["n"]
    J.si160_cierra()                                      # 12.160
    ip87.update(on=False, lang="", both=False)
    return (why or "Listo, dejé de interpretar.") + (f" Traduje {n} frase{'s' if n != 1 else ''}." if n else "")


def ip87_say(text):
    lang = ip87["lang"]
    name, voice = J.LANGS[lang]
    try:
        raw = J.ai_chat([{"role": "system", "content": ip87_prompt(name, ip87["both"])},
                         {"role": "user", "content": text}], max_tokens=300)
    except J.AIError as e:
        J.reply(J.ai_error_reply(e), "INTÉRPRETE")
        return
    out, to_es = ip87_parse(raw)
    if not out:
        return
    ip87["n"] += 1
    J.push_chat("jarvis", f"«{text}»\n\n**{out}**", "INTÉRPRETE")
    if to_es or not voice or J.is_offline() or J.edge_tts is None:
        J.speak(out)
    else:
        J.speak(out, voice=voice, backend="edge")


def interprete87_voice(text, t):
    """Va antes que todo: con el intérprete encendido, lo que se diga se traduce (salvo «para el intérprete»)."""
    if any(getattr(J._tl, k, False) for k in ("remote", "live", "nl_pass")):
        return False
    m = _IP_ON.match(t)
    if m:
        lang = next((g for g in m.groups() if g), "ingles")
        both = " entre " in f" {t} " or bool(re.search(r"\bespanol (?:y|e)\b", t))
        msg = ip87_start(lang, both=both)
        vivo = ip87["on"] and J.si160_puede(lang)               # 12.160: traduce mientras hablas
        J.reply(msg + (" Traduzco mientras hablas" + (": para que no me oiga a mí mismo, usa audífonos o habla por turnos." if both and not J.settings.get("live_headset") else ".") if vivo else ""), "INTÉRPRETE")
        if vivo:
            threading.Thread(target=J.si160_abre, args=(lang, both), daemon=True).start()
        return True
    if not ip87["on"]:
        return False
    if time.time() - ip87["last"] > IP87_IDLE:
        ip87_stop()
        J.log_terminal("Modo intérprete apagado: 15 minutos sin hablar.", "INTÉRPRETE")
        return False
    if _IP_OFF.match(t):
        J.reply(ip87_stop(), "INTÉRPRETE")
        return True
    ip87["last"] = time.time()
    J.ip87_say(text.strip())
    return True


# ---------------------------------------------------------------- cámara
_CAM = re.compile(r"^(?:mira|mirame|observa|ve|revisa) (?:esto |lo que tengo |lo que te muestro |aqui |este objeto |esta hoja )?"
                  r"(?:con|por|en) la (?:camara|webcam)$|^que (?:ves|hay|tengo) (?:en|por|frente a) la (?:camara|webcam)$|"
                  r"^(?:lee|leeme) (?:esto|lo que tengo|esta hoja) (?:con|por) la (?:camara|webcam)$|"
                  r"^que es esto que (?:tengo en la mano|te muestro)(?: en la camara)?$")


def ip87_camera(pregunta):
    cfg, err = J._vision_cfg()
    if not cfg:
        J.reply(err, "CÁMARA")
        return
    J.reply("Muéstramelo frente a la cámara…", "CÁMARA")

    def work():
        path = None
        try:
            path = J.capture_camera(wait=1.5)
            prompt = ("Describe en español, breve y claro, lo que se ve en esta foto tomada con la cámara del computador. Si hay texto, "
                      f"léelo. Lo que te pidió el usuario: «{pregunta}».")
            full = "".join(J._vision_chunks(cfg, prompt, path)).strip()
            J.reply(full or "No logré ver nada claro. Acércalo un poco más a la cámara y vuelve a pedírmelo.", "CÁMARA")
        except ValueError as e:
            J.reply(str(e), "CÁMARA")
        except Exception as e:
            J.reply(f"No pude usar la cámara: {str(e)[:120]}", "CÁMARA")
        finally:
            if path:
                try:
                    os.remove(path)
                except OSError:
                    pass
    threading.Thread(target=work, daemon=True).start()


def camara87_voice(text, t):
    if _CAM.match(t):
        J.ip87_camera(text.strip())
        return True
    return False


__all__ = ["ip87", "IP87_IDLE", "ip87_prompt", "ip87_parse", "ip87_start", "ip87_stop", "ip87_say", "interprete87_voice",
           "ip87_camera", "camara87_voice", "_IP_ON", "_IP_OFF"]
