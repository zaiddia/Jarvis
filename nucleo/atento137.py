"""12.137: un toque de atención si te distraes en un bloque de concentración, «posponlo 10 minutos», «avísame cuando haya novedades sobre…»
y «busca vuelos a Cartagena el 15 de enero».

La lógica está en foco.py y temas.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import threading
import time

import foco as FO
import temas as TM
from nucleo import J

fo137 = {"v": None, "ult": None}           # ult: el último aviso que sonó, para «posponlo»
_tm_lock137 = threading.Lock()


# ============================================================================ CONCENTRACIÓN
def fo137_empieza(palabras):
    """La llama el modo concentración al empezar. → lo que se agrega a su frase."""
    if not J.IS_WIN or not J.settings.get("focus_nudge", True):
        fo137["v"] = None
        return ""
    v = fo137["v"] = FO.Vigia(palabras, J.pc_state["focus_until"])

    def work():
        while fo137["v"] is v and J.pc_state["focus_until"] and time.time() < v.hasta:
            time.sleep(FO.CADA)
            fo137_mira(v)
    threading.Thread(target=work, daemon=True, name="concentracion").start()
    return " Si te quedas en algo de tu lista de distracciones, te doy un toque."


def fo137_mira(v, ahora=None):
    ahora = ahora or time.time()
    if fo137["v"] is not v or not J.pc_state["focus_until"] or J.priv["on"]:
        return ""
    q = v.mira(J._foreground_title(), ahora)
    if not q:
        return ""
    msg = v.toque(q, ahora)
    J.notify(msg + f" Si lo necesitas, di «permite {q} por ahora».", "CONCENTRACIÓN")
    return msg


def fo137_resumen():
    v, fo137["v"] = fo137["v"], None
    return v.resumen() if v else ""


# ============================================================================ POSPONER
def po137_sono(texto, origen):
    """Lo llama windows_toast con cada aviso que suena."""
    if origen in ("ALARMA", "NOTAS", "CALENDARIO", "TIMER", "MEDICAMENTOS", "CITAS"):
        fo137["ult"] = {"texto": FO.limpio(texto), "t": time.time()}


def _pospone137(t):
    u = fo137["ult"]
    p = FO.pospone(t, datetime.datetime.fromtimestamp(u["t"]) if u else None)
    if not p:
        return False
    if not u or time.time() - u["t"] > FO.VENTANA or not u["texto"]:
        J.reply("No ha sonado ningún aviso en la última media hora. Dime qué te recuerdo: «recuérdame en 10 minutos llamar a…».", "ALARMA")
        return True
    fo137["ult"] = None
    if "seg" in p:
        J.trigger_alarm(p["seg"], u["texto"])
        J.reply(f"Listo, te lo vuelvo a recordar en {J._spoken_duration(p['seg'])}: {u['texto']}.", "ALARMA")
    else:
        J.process_command(f"recuérdame {p['cuando']} {u['texto']}")
    return True


# ============================================================================ TEMAS
def tm137_revisa(todos=False, ahora=None):
    """Mira los temas que toquen. → frases con lo nuevo."""
    ahora, out = ahora or datetime.datetime.now(), []
    if J.is_offline() or not _tm_lock137.acquire(blocking=False):
        return out
    try:
        for x in list(TM.data["temas"]):
            if not (todos or TM.toca(x, ahora)):
                continue
            items = J._news_items(x["q"])
            if not items:                                  # el servicio no respondió: se intenta luego, sin darlo por visto
                continue
            nv = TM.nuevas(x, items, ahora)
            if nv:
                out.append(TM.frase(x, nv))
        TM.save()
    finally:
        _tm_lock137.release()
    return out


def _tm_vigila137():
    time.sleep(90)
    while True:
        try:
            if not J.alto124["on"]:
                for f in tm137_revisa():
                    J.notify(f, "NOTICIAS")
        except Exception as e:                             # noqa: BLE001
            J.log_terminal(f"Temas: {e}", "AVISO")
        time.sleep(1800)


def _temas137(t):
    o = TM.orden(t)
    if not o:
        return False
    k, q = o
    if k == "sigue":
        x, r = TM.agrega(q)
        if r == "lleno":
            J.reply(f"Ya sigo {TM.MAX_TEMAS} temas. Quita uno con «deja de seguir…» y agrego este.", "NOTICIAS")
        elif r == "ya":
            J.reply(f"Ese tema ya lo sigo: {x['q']}.", "NOTICIAS")
        else:
            J.reply(f"Listo, sigo las noticias sobre {q}. Miro una vez al día, con el computador encendido, y solo te aviso si sale algo nuevo.", "NOTICIAS")
            threading.Thread(target=tm137_revisa, daemon=True, name="temas").start()      # aprende lo que ya está publicado
    elif k == "lista":
        J.reply("Sigo estos temas: " + ", ".join(x["q"] for x in TM.data["temas"]) + "." if TM.data["temas"] else
                "No sigo ningún tema. Di, por ejemplo, «avísame cuando haya novedades sobre el concurso docente».", "NOTICIAS")
    elif k == "mira":
        if not TM.data["temas"]:
            J.reply("No sigo ningún tema todavía.", "NOTICIAS")
            return True
        fs = tm137_revisa(True)
        J.reply(" ".join(fs) if fs else "Nada nuevo en los temas que sigo.", "NOTICIAS")
    else:
        x = TM.quita(q)
        if not x:
            if not t.lower().lstrip("¡ ").startswith(("deja de seguir", "ya no sigas", "jarvis, deja de seguir")):
                return False                                # «deja de avisarme…» puede ser de otra cosa
            J.reply(f"No sigo ningún tema que se llame «{q}».", "NOTICIAS")
            return True
        J.reply(f"Listo, dejo de seguir {x['q']}.", "NOTICIAS")
    return True


# ============================================================================ LO QUE SE DICE
def atento137_voice(text, t):
    if _pospone137(text):
        return True
    q = FO.permite(text)
    if q and fo137["v"] and J.pc_state["focus_until"]:
        fo137["v"].permitidas.add(q)
        J.reply(f"Vale, {q} no cuenta como distracción en este bloque.", "CONCENTRACIÓN")
        return True
    if _temas137(text):
        return True
    v = TM.vuelo(text)
    if v and not (getattr(J._tl, "remote", False) or getattr(J._tl, "via", None) or getattr(J._tl, "in_job", False)):
        J.webbrowser.open(v["url"])
        f = lambda d: f"{d.day}/{d.month}/{d.year}"         # noqa: E731
        J.reply(f"Abrí Google Vuelos: {'de ' + v['de'] + ' ' if v['de'] else ''}a {v['a']}" + (f", ida el {f(v['ida'])}" if v["ida"] else "") + (f" y regreso el {f(v['vuelta'])}" if v["vuelta"] else "") +
                ". Confirma ahí las fechas; yo no compro tiquetes.", "VIAJES")
        return True
    return False


def atento137_start():
    TM.configure(J.CONFIG_DIR)
    threading.Thread(target=_tm_vigila137, daemon=True, name="temas").start()


__all__ = ["fo137", "fo137_empieza", "fo137_mira", "fo137_resumen", "po137_sono", "tm137_revisa", "atento137_voice", "atento137_start"]
