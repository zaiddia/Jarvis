"""12.161: personalidades completas: «quiero hablar con Atenea» cambia el carácter, la voz, el color y el nombre al que responde.

La lógica está en caracteres.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import json

import caracteres as K
from nucleo import J

_O161ca = "PERSONALIDAD"


def cr161_quien():
    k = J.settings["persona_who"]
    return k if k in K.QUIEN else "jarvis"


def cr161_nombre():
    return K.QUIEN[cr161_quien()]["nombre"]


def cr161_ctx():
    """Lo que se suma a las instrucciones de la IA (también en la voz en vivo)."""
    clase = False
    try:
        clase = bool(J.tutor["on"] or J.horario.now_class(None))
    except Exception:                                        # noqa: BLE001  (sin horario: no hay clase)
        pass
    return K.regla(cr161_quien(), clase, bool(J.tutor["on"]))


def cr161_pon(k):
    """Pone la personalidad k. → mensaje."""
    if k not in K.QUIEN:
        return "Esa personalidad no la tengo."
    if k == cr161_quien():
        return f"Ya estás hablando con {K.QUIEN[k]['nombre']}."
    try:
        antes = json.loads(J.settings["persona_before"] or "{}")
    except ValueError:
        antes = {}
    cambios, antes = K.cambios(k, antes, J.settings)
    err = J.apply_settings(dict(cambios, persona_who=k, persona_before=json.dumps(antes, ensure_ascii=False) if antes else ""))
    J.socketio.emit("settings_updated", J.public_settings())
    if err:
        J.log_terminal("Personalidad: " + " ".join(err), "AVISO")
    return K.QUIEN[k]["saluda"]


def caracter161_voice(text, t):
    o = K.orden(text)
    if not o:
        return False
    if o[0] == "pon":
        antes, msg = cr161_quien(), cr161_pon(o[1])
        if antes != o[1] and o[1] != "jarvis":
            msg += f" Llámame {K.QUIEN[o[1]]['nombre']} o Jarvis, como quieras. Para volver, di «vuelve a ser Jarvis»."
        J.reply(msg, _O161ca)
    elif o[0] == "cuales":
        J.reply("Puedes hablar con: " + " ".join(f"**{q['nombre']}**: {q['como']}" for k, q in K.QUIEN.items()) + " Di, por ejemplo, «quiero hablar con Atenea».", _O161ca)
    else:
        q = K.QUIEN[cr161_quien()]
        J.reply("Soy Jarvis, tu asistente." if cr161_quien() == "jarvis" else f"Soy {q['nombre']}, otra forma de ser de Jarvis. {q['como']}", _O161ca)
    return True


@J.socketio.on("caracter161")
def handle_caracter161(data=None):
    k = str((data or {}).get("k") or "") if isinstance(data, dict) else ""
    msg = cr161_pon(k) if k else ""
    if k and k in K.QUIEN:
        J.reply(msg, _O161ca)
    return {"ahora": cr161_quien(), "msg": msg, "todas": [{"k": x, "nombre": q["nombre"], "como": q["como"], "tema": q.get("tema", "cyan")} for x, q in K.QUIEN.items()]}


__all__ = ["caracter161_voice", "cr161_ctx", "cr161_nombre", "cr161_pon", "cr161_quien", "handle_caracter161"]
