"""12.101: ajedrez por voz con Jarvis (motor y frases en ajedrez.py).

«Juguemos ajedrez» (o «nueva partida de ajedrez nivel difícil con negras») abre el tablero. Usted juega diciendo
«caballo a f3», «e4», «peón come en d5», «enroque corto», o tocando las piezas en la ventana; Jarvis contesta su
jugada en voz alta. «¿Cómo voy?», «¿qué jugaste?», «retrocede la jugada», «me rindo» y, al final, «¿dónde me
equivoqué?» (le dice sus errores más grandes y qué era mejor).
"""
import random
import re
import threading

import ajedrez as AJ
from nucleo import J

_CH_O = "AJEDREZ"
ch101 = {"pos": None, "user": "w", "level": "intermedio", "on": False, "last": "", "thinking": False, "result": "", "review": "",
         "msg": "", "said": []}
_ch101_lock = threading.Lock()
_CH_LOOKS = re.compile(r"\b(?:enroque|enroco|peon|caballo|alfil|torre|dama|reina|rey|corona\w*)\b")
_LEVEL_TXT = {"principiante": "principiante", "intermedio": "intermedio", "dificil": "difícil"}


def _ch101_end_text(pos):
    r = pos.result()
    if not r:
        return ""
    if r == "mate":
        loser = pos.turn
        return ("¡Jaque mate! Ganó usted. Muy bien jugado." if loser != ch101["user"] else
                "Jaque mate: gané yo. Si quiere, pregúnteme «¿dónde me equivoqué?».")
    return AJ.RESULT_TXT[r]


def _ch101_finish(text):
    ch101.update(on=False, result=text, msg=text)


def ch101_new(level="intermedio", color="w"):
    with _ch101_lock:
        ch101.update(pos=AJ.Position(), user=color, level=level, on=True, last="", thinking=False, result="", review="",
                     msg="Su turno." if color == "w" else "Pienso mi primera jugada…", said=[])
    if color == "b":
        J.ch101_engine_turn()
    return (f"Empezamos, nivel {_LEVEL_TXT[level]}. Usted juega con {'blancas: empiece cuando quiera' if color == 'w' else 'negras: yo empiezo'}. "
            "Dígame la jugada, por ejemplo «e4» o «caballo a f3», o toque las piezas en el tablero.")


def ch101_engine_turn():
    """Jarvis piensa y juega (en segundo plano)."""
    def go():
        pos = ch101["pos"]
        try:
            m = AJ.best_move(pos, ch101["level"], random.Random())
            with _ch101_lock:
                if ch101["pos"] is not pos or not ch101["on"]:
                    return
                txt = AJ.say_move(pos, m)
                pos.push(m)
                ch101.update(last=txt, thinking=False)
                ch101["said"].append(("jarvis", txt))
                end = _ch101_end_text(pos)
                if end:
                    _ch101_finish(end)
                else:
                    ch101["msg"] = f"Jugué {txt}. Su turno."
            J.reply(f"Juego {txt}." + (f" {end}" if end else ""), _CH_O)
        except Exception as e:                                   # noqa: BLE001
            ch101["thinking"] = False
            J.log_terminal(f"Ajedrez: {e}", "ERROR")
    ch101["thinking"] = True
    threading.Thread(target=go, daemon=True, name="ajedrez").start()


def ch101_play(m):
    """La jugada del usuario (ya validada). → mensaje si se acabó la partida, o ''."""
    with _ch101_lock:
        pos = ch101["pos"]
        txt = AJ.say_move(pos, m)
        pos.push(m)
        ch101["said"].append(("usted", txt))
        end = _ch101_end_text(pos)
        if end:
            _ch101_finish(end)
            return end
        ch101["msg"] = f"Usted jugó {txt}. Pienso…"
    J.ch101_engine_turn()
    return ""


def ch101_back():
    """Retrocede la última jugada del usuario (y la respuesta de Jarvis, si ya la hizo)."""
    with _ch101_lock:
        pos = ch101["pos"]
        if not pos or ch101["thinking"]:
            return "Espere a que termine de pensar."
        user_moves = sum(1 for i in range(len(pos.moves)) if (i % 2 == 0) == (ch101["user"] == "w"))
        if not user_moves:
            return "Todavía no hay jugadas suyas para retroceder."
        n = 2 if pos.turn == ch101["user"] else 1             # si la partida acabó con su jugada, solo esa
        for _ in range(n):
            pos.pop()
        ch101.update(on=True, result="", msg="Retrocedí. Su turno.", last="")
        del ch101["said"][-n:]
    return "Listo, retrocedí su última jugada. Su turno."


def ch101_how():
    pos = ch101["pos"]
    bal = AJ.material_balance(pos, ch101["user"]) / 100
    if abs(bal) < 1:
        return "Vamos parejos en material."
    pts = round(abs(bal))
    return (f"Usted va ganando por unos {pts} punto{'s' if pts != 1 else ''} de material (un peón vale uno)." if bal > 0 else
            f"Voy ganando yo por unos {pts} punto{'s' if pts != 1 else ''} de material (un peón vale uno).")


def ch101_review_job():
    pos = ch101["pos"]
    try:
        mistakes = AJ.analyze(list(pos.moves), ch101["user"])
        txt = AJ.review_text(mistakes)
        ch101["review"] = txt
        J.reply(txt, _CH_O)
    except Exception as e:                                       # noqa: BLE001
        J.reply(f"No pude revisar la partida: {e}.", _CH_O)


def ajedrez101_voice(text, t):
    if AJ.CH_START.search(t) and ("ajedrez" in t or ch101["pos"] is not None):
        msg = J.ch101_new(AJ.ch_level(t), AJ.ch_color(t))
        J.open_window("/ajedrez", "Ajedrez con Jarvis")
        J.reply(msg, _CH_O)
        return True
    if ch101["pos"] is None:
        return False
    if AJ.CH_REVIEW.search(t):
        J.reply("Reviso sus jugadas; me toma unos segundos.", _CH_O)
        J.start_job("Revisando la partida", J.ch101_review_job, name="ajedrez")
        return True
    if not ch101["on"]:
        return False
    if AJ.CH_END.search(t):
        _ch101_finish("Usted se rindió.")
        J.reply("Listo, terminamos. Si quiere, pregúnteme «¿dónde me equivoqué?».", _CH_O)
        return True
    if AJ.CH_BACK.search(t):
        J.reply(J.ch101_back(), _CH_O)
        return True
    if AJ.CH_HOW.search(t):
        J.reply(J.ch101_how(), _CH_O)
        return True
    if AJ.CH_LAST.search(t):
        J.reply(f"Jugué {ch101['last']}." if ch101["last"] else "Todavía no he jugado.", _CH_O)
        return True
    if not (_CH_LOOKS.search(t) or AJ.squares_in(t)[1]):
        return False
    if ch101["thinking"]:
        J.reply("Espere, estoy pensando mi jugada.", _CH_O)
        return True
    if ch101["pos"].turn != ch101["user"]:
        return False
    m, err = AJ.parse_move(t, ch101["pos"])
    if not m:
        J.reply(err, _CH_O)
        return True
    end = J.ch101_play(m)
    if end:
        J.reply(end, _CH_O)
    return True


# ──────────────────────────────────────────────── ventana del tablero
def _ch101_local():
    from flask import abort, request
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)


@J.app.route("/ajedrez")
def ch101_page():
    from flask import render_template
    _ch101_local()
    return render_template("ajedrez101.html")


@J.app.route("/ajedrez/estado")
def ch101_state():
    _ch101_local()
    pos = ch101["pos"]
    if pos is None:
        return {"activa": False, "tablero": None}
    with _ch101_lock:
        legal = [AJ.uci(m) for m in pos.legal()] if ch101["on"] and pos.turn == ch101["user"] and not ch101["thinking"] else []
        last = AJ.uci(pos.moves[-1]) if pos.moves else ""
        check = pos.in_check()
        return {"activa": ch101["on"], "tablero": "".join(pos.b), "usuario": ch101["user"], "turno": pos.turn, "nivel": ch101["level"],
                "ultima": last, "jaque": check, "rey": AJ.sq_name(pos.king(pos.turn)) if check else "", "legales": legal,
                "pensando": ch101["thinking"], "mensaje": ch101["msg"], "resultado": ch101["result"], "revision": ch101["review"],
                "jugadas": [f"{w}: {x}" for w, x in ch101["said"][-14:]]}


@J.app.route("/ajedrez/jugar", methods=["POST"])
def ch101_move_route():
    from flask import request
    _ch101_local()
    pos = ch101["pos"]
    if pos is None or not ch101["on"] or ch101["thinking"] or pos.turn != ch101["user"]:
        return {"ok": False, "msg": "Ahora no es su turno."}
    m = AJ.parse_uci((request.get_json(silent=True) or {}).get("uci", ""), pos)
    if not m:
        return {"ok": False, "msg": "Esa jugada no se puede."}
    end = J.ch101_play(m)
    if end:
        J.reply(end, _CH_O)
    return {"ok": True}


@J.app.route("/ajedrez/nueva", methods=["POST"])
def ch101_new_route():
    from flask import request
    _ch101_local()
    d = request.get_json(silent=True) or {}
    level = d.get("nivel") if d.get("nivel") in AJ.LEVELS else "intermedio"
    return {"ok": True, "msg": J.ch101_new(level, "b" if d.get("color") == "b" else "w")}


@J.app.route("/ajedrez/accion", methods=["POST"])
def ch101_action_route():
    from flask import request
    _ch101_local()
    op = (request.get_json(silent=True) or {}).get("op")
    if ch101["pos"] is None:
        return {"ok": False, "msg": "No hay partida."}
    if op == "retroceder":
        return {"ok": True, "msg": J.ch101_back()}
    if op == "rendirse" and ch101["on"]:
        _ch101_finish("Usted se rindió.")
        return {"ok": True, "msg": "Terminamos."}
    if op == "analizar":
        J.start_job("Revisando la partida", J.ch101_review_job, name="ajedrez")
        return {"ok": True, "msg": "Reviso sus jugadas…"}
    return {"ok": False, "msg": "Acción no válida."}


__all__ = ["ch101", "ch101_new", "ch101_engine_turn", "ch101_play", "ch101_back", "ch101_how", "ch101_review_job", "ajedrez101_voice",
           "ch101_page", "ch101_state", "ch101_move_route", "ch101_new_route", "ch101_action_route"]
