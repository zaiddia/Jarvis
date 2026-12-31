"""12.160: el intérprete traduce mientras hablas (Gemini Live Translate, con tu clave de Gemini). Lo enciende el mismo «sé mi intérprete al inglés»; si
no puede (sin clave, sin internet, sin cupo), sigue el intérprete de siempre, que espera a que termines la frase.
En las dos direcciones abre dos traductores, y mientras suena la traducción no escucha (para no traducirse a sí mismo), salvo con audífonos.
Los nombres globales se usan como J.<nombre>."""
import threading
import time

import envivo
from nucleo import J

MODELOS160 = ("gemini-4-live-translate", "gemini-3.5-live-translate-preview")
COD160 = {"ingles": "en", "frances": "fr", "portugues": "pt-BR", "italiano": "it", "aleman": "de", "japones": "ja", "chino": "zh", "coreano": "ko", "ruso": "ru", "arabe": "ar", "holandes": "nl",
          "catalan": "ca", "hindi": "hi", "turco": "tr", "polaco": "pl", "ucraniano": "uk", "griego": "el", "sueco": "sv", "rumano": "ro", "vietnamita": "vi", "hebreo": "he", "indonesio": "id"}
_O160S = "INTÉRPRETE"
si160 = {"on": False, "sess": {}, "player": None, "in": "", "out": "", "t": 0.0, "vez": 0, "sin": 0.0, "caidas": 0}
_si_lock160 = threading.RLock()


def si160_setup(modelo, cod):
    return {"setup": {"model": f"models/{modelo}", "generationConfig": {"responseModalities": ["AUDIO"], "inputAudioTranscription": {}, "outputAudioTranscription": {},
                                                                    "translationConfig": {"targetLanguageCode": cod, "echoTargetLanguage": False}}}}


def si160_puede(lang):
    return bool(J.settings.get("live_translate", True) and COD160.get(lang) and not J.is_offline() and J._ws_installed() and time.time() >= si160["sin"] and J._live_key("gemini"))


def _si_sesion160(cod, vez):
    cb = {"on_audio": lambda pcm: _si_audio160(pcm, vez), "on_input_text": lambda x: _si_texto160("in", x, vez, cod), "on_output_text": lambda x: _si_texto160("out", x, vez, cod),
          "on_closed": lambda why: _si_cae160(cod, vez, why)}
    s = envivo.LiveSession(J._live_key("gemini"), url=J.LIVE_URL, **cb)
    s.start([(m, "", si160_setup(m, cod)) for m in MODELOS160])
    return s


def si160_abre(lang, both):
    """→ ¿quedó traduciendo en simultáneo?"""
    if not si160_puede(lang):
        return False
    with _si_lock160:
        si160_cierra()
        si160["vez"] += 1
        vez = si160["vez"]
        try:
            ses = {c: _si_sesion160(c, vez) for c in ([COD160[lang], "es"] if both else [COD160[lang]])}
        except Exception as e:                              # noqa: BLE001
            quota = getattr(e, "kind", "") in ("quota", "key", "model")
            si160["sin"] = time.time() + (900 if quota else 60)
            J.log_terminal(f"La traducción simultánea no está disponible ({str(e)[:120]}): uso el intérprete de siempre.", _O160S)
            return False
        si160.update(on=True, sess=ses, player=envivo.Player(), t=time.time(), caidas=0, **{"in": "", "out": ""})
    threading.Thread(target=_si_vigila160, args=(vez,), daemon=True, name="simultaneo").start()
    J.log_terminal("Intérprete simultáneo encendido: traduce mientras hablas.", _O160S)
    return True


def si160_cierra():
    with _si_lock160:
        si160.update(on=False, vez=si160["vez"] + 1)
        ses, pl = list(si160["sess"].values()), si160["player"]
        si160.update(sess={}, player=None)
    for s in ses:
        s.close("intérprete apagado")
    if pl is not None:
        pl.close()


def si160_feed(data):
    """Cada trozo del micrófono. En las dos direcciones y con parlantes, lo que suena de la propia traducción no se manda."""
    pl = si160["player"]
    eco = J.tts_playing.is_set() or len(si160["sess"]) > 1 and pl is not None and pl.playing() and not J.settings.get("live_headset", False)
    for s in list(si160["sess"].values()):
        s.send_audio(b"\x00" * len(data) if eco else data)


def _si_audio160(pcm, vez):
    if si160["on"] and si160["vez"] == vez:
        try:
            si160["player"].write(pcm)
        except Exception as e:                              # noqa: BLE001
            J.note_error(_O160S, e)


def _si_texto160(k, x, vez, cod):
    if not si160["on"] or si160["vez"] != vez:
        return
    if k == "in" and len(si160["sess"]) > 1 and cod == "es":
        return                                              # los dos oyen lo mismo: basta con apuntarlo una vez
    si160[k] += x
    si160["t"] = J.ip87["last"] = time.time()
    if k == "in" and J._IP_OFF.match(J.normalize(si160["in"].split(".")[-1] or si160["in"])) or J._IP_OFF.match(J.normalize(si160["in"])):
        threading.Thread(target=lambda: J.reply(J.ip87_stop(), _O160S), daemon=True).start()


def _si_muestra160():
    a, b = si160["in"].strip(), si160["out"].strip()
    si160.update(**{"in": "", "out": ""})
    if b:
        J.ip87["n"] += 1
        J.push_chat("jarvis", (f"«{a}»\n\n" if a else "") + f"**{b}**", _O160S)


def _si_vigila160(vez):
    """Escribe en el chat lo traducido cuando hay una pausa y apaga a los 15 minutos sin que nadie hable."""
    while si160["on"] and si160["vez"] == vez:
        time.sleep(0.25)
        if (si160["in"] or si160["out"]) and (time.time() - si160["t"] > 1.8 or len(si160["out"]) > 400):
            _si_muestra160()
        if time.time() - J.ip87["last"] > J.IP87_IDLE:
            J.notify(J.ip87_stop("Apagué el intérprete: 15 minutos sin hablar."), _O160S)


def _si_cae160(cod, vez, why):
    if not si160["on"] or si160["vez"] != vez:
        return

    def otra():
        kind = envivo._classify_close(None, why)
        with _si_lock160:
            if not si160["on"] or si160["vez"] != vez:
                return
            si160["caidas"] += 1
            if kind not in ("quota", "key", "model") and si160["caidas"] <= 6:      # la sesión dura unos minutos: se abre otra
                try:
                    si160["sess"][cod] = _si_sesion160(cod, vez)
                    return
                except Exception as e:                      # noqa: BLE001
                    why2 = str(e)
            else:
                why2 = str(why)
            si160["sin"] = time.time() + 900
        si160_cierra()
        J.log_terminal(f"Se cortó la traducción simultánea ({why2[:100]}).", _O160S)
        J.notify("Se cortó la traducción simultánea. Sigo con el intérprete de siempre: habla y espera a que termine.", _O160S)
    threading.Thread(target=otra, daemon=True).start()


__all__ = ["si160", "si160_setup", "si160_puede", "si160_abre", "si160_cierra", "si160_feed", "COD160"]
