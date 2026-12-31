"""12.160: «explícame las fracciones en la pizarra»: Jarvis dibuja paso a paso mientras habla, se le puede interrumpir con una pregunta y sigue sobre el
mismo dibujo. Antes de mostrarla revisa las cuentas y que el dibujo coincida con lo que dice. La lógica está en tablerotutor.py.
La idea del protocolo es de «whiteboard-ai-tutor» (MIT); no se copió código. Los nombres globales se usan como J.<nombre>."""
import threading
import time

import pizarra as PZ
import tablerotutor as TT
from nucleo import J
from nucleo import pizarron as PZN

_O160 = "PIZARRA"
SIGUE160 = 300                      # segundos en que todavía se puede preguntar sobre el dibujo
tu160 = {"on": False, "pausa": False, "vez": 0, "tema": "", "nivel": "", "pasos": [], "i": 0, "hay": [], "fin": 0.0, "lento": 1.0, "busy": False, "di": ""}
_tu_lock160 = threading.RLock()


def _tu_emite160(**kw):
    J.socketio.emit("tutor160", {"on": tu160["on"], "pausa": tu160["pausa"], "di": tu160["di"], "i": tu160["i"], "n": len(tu160["pasos"]), "tema": tu160["tema"], "busy": tu160["busy"], **kw})


def _tu_json160(txt, tope):
    return J._extract_json(J.ai_chat([{"role": "user", "content": txt}], json_mode=True, max_tokens=tope))


def tu160_prepara(tema, nivel):
    """→ pasos listos para dibujar: escritos por la IA, revisados y acomodados."""
    pasos = TT.lee(_tu_json160(TT.prompt(tema, nivel), 4000))
    if len(pasos) < 2 or not any(p["dibuja"] for p in pasos):
        raise ValueError("la IA no me dio una explicación que pueda dibujar; prueba con otras palabras")
    fa = TT.fallas(pasos)
    try:
        pasos, n = TT.cambia(pasos, _tu_json160(TT.prompt_revisa(tema, pasos, fa), 3000))
        if n:
            J.log_terminal(f"Corregí {n} paso{'s' if n != 1 else ''} de la explicación antes de mostrarla.", _O160)
    except Exception as e:                                  # noqa: BLE001
        J.log_terminal(f"No pude hacer la segunda revisión de la explicación ({str(e)[:90]}).", _O160)
    return TT.acomoda(_tu_quita160(pasos))


def _tu_quita160(pasos):
    """Lo que siga mal después de revisar no se dibuja: es mejor que falte a que engañe."""
    for f in TT.fallas(pasos):
        i = int(f.split(":")[0].split()[1]) - 1
        ops = pasos[i]["dibuja"]
        pasos[i] = {**pasos[i], "dibuja": [o for o in ops if not TT.fallas([{"di": pasos[i]["di"], "dibuja": [o, *[x for x in ops if x["op"] == "texto" and x is not o and o["op"] in ("barra", "pastel")]]}])]}
        J.log_terminal(f"No dibujé una parte que no pude comprobar ({f}).", _O160)
    return pasos


def _tu_sirve160(vez):
    return tu160["on"] and tu160["vez"] == vez and not J.alto124["on"]


def _tu_espera160(vez, seg=0.0):
    """Duerme sin dejar de atender la pausa y la parada. → ¿sigue?"""
    fin = time.time() + seg
    while _tu_sirve160(vez) and (time.time() < fin or tu160["pausa"]):
        time.sleep(0.03)
    return _tu_sirve160(vez)


def _tu_dibuja160(o, vez):
    """Una figura, trazo por trazo, como a mano."""
    b = PZN.board
    for t in map(TT.normal, TT.trazos(o)):
        if not _tu_espera160(vez):
            return
        sid = f"tu{vez}-{b.get('seq', 0) + 1}"
        if t.get("t"):
            if PZ.add_text(b, sid, t["p"][0], t["t"], t["s"], t["c"]):
                PZN._emit_board()
            _tu_espera160(vez, min(1.6, 0.12 + 0.045 * len(t["t"])) * tu160["lento"])
            continue
        p = TT_largo160(t["p"])
        for k in range(0, len(p), 8):
            if not _tu_espera160(vez):
                return
            st = PZ.add_points(b, sid, p[k:k + 8], t["c"], t["w"])
            if st:
                J.socketio.emit("board_pts", {"id": sid, "p": p[k:k + 8], "c": st["c"], "w": st["w"], "n": st["n"], "ver": b["ver"], "from": "tutor"})
            time.sleep(0.022 * tu160["lento"])
    with _tu_lock160:
        tu160["hay"].append(o)


def TT_largo160(p):
    """Más puntos en las rectas largas, para que se vean avanzar."""
    out = [p[0]]
    for a, b in zip(p, p[1:]):
        n = max(1, min(14, int((abs(b[0] - a[0]) + abs(b[1] - a[1])) / 0.02)))
        out += [[round(a[0] + (b[0] - a[0]) * i / n, 4), round(a[1] + (b[1] - a[1]) * i / n, 4)] for i in range(1, n + 1)]
    return out


def _tu_habla160():
    return J.tts_playing.is_set() or not J.tts_queue.empty()


def _tu_paso160(p, vez):
    """Dice y dibuja un paso. → ¿sigue?"""
    tu160["di"] = p["di"]
    _tu_emite160()
    t0, gen, voz = time.time(), J.tts_gen["n"], bool(J.audio_ready and J.settings["tts_enabled"])
    if p["di"]:
        J.speak(p["di"])
    for o in p["dibuja"]:
        _tu_dibuja160(o, vez)
        if not _tu_espera160(vez, 0.15 * tu160["lento"]):
            return False
    largo = len(p["di"]) / (13 if voz else 16) * tu160["lento"]
    while _tu_sirve160(vez) and time.time() - t0 < largo * 3 + 12:
        if J.tts_gen["n"] != gen and _tu_sirve160(vez):                           # lo callaste: queda en pausa donde iba
            tu160["pausa"] = True
            _tu_emite160()
            break
        if not (_tu_habla160() if voz else time.time() - t0 < largo) and time.time() - t0 > min(1.5, largo):
            break
        time.sleep(0.05)
    return _tu_espera160(vez, 0.35 * tu160["lento"])


def _tu_corre160(vez):
    try:
        while _tu_sirve160(vez) and tu160["i"] < len(tu160["pasos"]):
            p = tu160["pasos"][tu160["i"]]
            tu160["i"] += 1
            if not _tu_paso160(p, vez):
                return
        if _tu_sirve160(vez):
            tu160.update(on=False, fin=time.time(), di="Listo. Si algo no quedó claro, pregúntame sobre el dibujo.")
            J.speak("Listo. Si algo no quedó claro, pregúntame sobre el dibujo.")
            _tu_emite160()
    except Exception as e:                                  # noqa: BLE001
        J.note_error(_O160, e)
        tu160.update(on=False, fin=time.time())
        _tu_emite160()


def _tu_arranca160():
    with _tu_lock160:
        tu160["vez"] += 1
        tu160.update(on=True, pausa=False)
        threading.Thread(target=_tu_corre160, args=(tu160["vez"],), daemon=True, name="tutor").start()


def tu160_empieza(tema, nivel=""):
    def work():
        try:
            pasos = tu160_prepara(tema, nivel)
        except J.AIError as e:
            J.notify(J.ai_error_reply(e), _O160)
            return
        except Exception as e:                              # noqa: BLE001
            J.notify(f"No pude preparar la explicación: {str(e)[:160]}.", _O160)
            return
        finally:
            tu160["busy"] = False
            _tu_emite160()
        pg = PZN.board["pages"][PZN.board["page"]]
        if pg["strokes"] or pg["items"]:
            PZ.go_page(PZN.board, "nueva")                  # lo que tenías escrito no se toca
        PZN.board_meta["title"] = "Pizarra · " + tema[:50]
        PZN._emit_board()
        tu160.update(tema=tema, nivel=nivel, pasos=pasos, i=0, hay=[], lento=1.0, di="")
        J.push_chat("jarvis", "\n\n".join(p["di"] for p in pasos if p["di"]), _O160)
        _tu_arranca160()
    tu160_para()
    tu160.update(busy=True, tema=tema)
    J.open_window("/pizarra", "Pizarra")
    J.reply("Preparo la explicación y reviso las cuentas. Empiezo en unos segundos en la pizarra.", _O160)
    J.start_job(f"Preparando la explicación: {tema[:40]}", work, "tutor-pizarra")


def tu160_para():
    if not tu160["on"]:
        return False
    tu160.update(on=False, pausa=False, vez=tu160["vez"] + 1, fin=time.time())
    J.stop_speech(log=False)
    _tu_emite160()
    return True


def _tu_pausa160(si):
    if si and tu160["on"]:
        tu160["pausa"] = True
        J.stop_speech(log=False)
    elif not si:
        if tu160["on"]:
            tu160["pausa"] = False
        elif tu160["i"] < len(tu160["pasos"]):
            _tu_arranca160()
    _tu_emite160()


def tu160_pregunta(q):
    """Para, contesta dibujando sobre lo que hay y sigue donde iba."""
    if tu160["busy"]:
        return
    seguia = tu160["on"] or tu160["i"] < len(tu160["pasos"])
    if tu160["on"]:
        tu160.update(on=False, vez=tu160["vez"] + 1)
        J.stop_speech(log=False)
    tu160.update(busy=True, di="Buena pregunta…")
    _tu_emite160()

    def work():
        try:
            hay = [{k: v for k, v in o.items() if k != "p"} for o in tu160["hay"][-60:]]
            libre = TT.espacio(tu160["hay"])
            pasos = TT.lee(_tu_json160(TT.prompt_pregunta(tu160["tema"], q, hay, libre or "ninguno: usa solo flechas y óvalos"), 2000), 3)
            if not pasos:
                raise ValueError("no me llegó una respuesta que pueda dibujar")
            ac = TT.acomoda(_tu_quita160(pasos), tu160["hay"])
            if not libre and any(o["op"] == "texto" for p in ac for o in p["dibuja"]):       # no cabe: hoja nueva
                PZ.go_page(PZN.board, "nueva")
                PZN._emit_board()
                tu160["hay"] = []
                ac = TT.acomoda(pasos)
        except J.AIError as e:
            ac = []
            J.notify(J.ai_error_reply(e), _O160)
        except Exception as e:                              # noqa: BLE001
            ac = []
            J.notify(f"No pude contestar en la pizarra: {str(e)[:140]}.", _O160)
        finally:
            tu160["busy"] = False
        if ac:
            J.push_chat("jarvis", "\n\n".join(p["di"] for p in ac if p["di"]), _O160)
            quedan = tu160["pasos"][tu160["i"]:] if seguia else []
            if quedan:
                quedan = TT.acomoda([{**quedan[0], "di": "Sigo con la explicación. " + quedan[0]["di"]}, *quedan[1:]], tu160["hay"] + [o for p in ac for o in p["dibuja"]])
            tu160.update(pasos=ac + quedan, i=0)
            _tu_arranca160()
        else:
            tu160["di"] = ""
            _tu_emite160()
    J.start_job("Contestando en la pizarra", work, "tutor-pregunta")


def tu160_orden(k, x=""):
    if k == "para":
        tu160_para()
    elif k == "pausa":
        _tu_pausa160(True)
    elif k == "sigue":
        _tu_pausa160(False)
    elif k == "lento":
        tu160["lento"] = min(2.2, tu160["lento"] * 1.4)
        _tu_pausa160(False)
    elif k == "repite" and tu160["pasos"]:
        i = max(0, tu160["i"] - 1)
        tu160.update(on=False, vez=tu160["vez"] + 1)
        J.stop_speech(log=False)
        p = tu160["pasos"][i]
        tu160["pasos"] = [*tu160["pasos"][:i], {"di": p["di"], "dibuja": []}, *tu160["pasos"][i + 1:]]      # lo dice otra vez; el dibujo ya está
        tu160["i"] = i
        _tu_arranca160()
    elif k == "pregunta" and x:
        tu160_pregunta(x)


@J.socketio.on("tutor160")
def handle_tutor160(data=None):
    d = data or {}
    if d.get("a") in ("para", "pausa", "sigue", "repite", "lento", "pregunta"):
        tu160_orden(d["a"], str(d.get("texto") or "").strip()[:300])
    _tu_emite160()
    return {"ok": True}


def tutor160_voice(text, t):
    lejos = getattr(J._tl, "remote", False)
    if tu160["on"] or tu160["busy"] or tu160["pasos"] and time.time() - tu160["fin"] < SIGUE160:
        o = None if lejos else TT.en_leccion(text, tu160["on"] or tu160["i"] < len(tu160["pasos"]))
        if o:
            tu160_orden(*o)
            return True
    p = TT.pide(text)
    if not p:
        return False
    if lejos:
        J.reply("La explicación en la pizarra sale en el computador: pídemela cuando estés frente a él.", _O160)
        return True
    if J.state.get("ai") != "ok" or J.is_offline():
        J.reply("Para explicar en la pizarra necesito la IA conectada a internet.", _O160)
        return True
    tu160_empieza(*p)
    return True


__all__ = ["tu160", "tu160_prepara", "tu160_empieza", "tu160_para", "tu160_pregunta", "tu160_orden", "handle_tutor160", "tutor160_voice"]
