"""12.129: «nuevo hábito: caminar 30 minutos de lunes a viernes», «ya caminé», «¿cómo van mis hábitos?».

A las 7 de la noche te recuerda una sola vez lo que falte, si tienes hábitos. La lógica está en habitos.py. Los nombres globales de
Jarvis se usan como J.<nombre>.
"""
import datetime
import os
import threading
import time

import datos
import habitos as HB
from nucleo import J

hb129 = {"d": None, "path": None}
MAX_HB129 = 12


def hb129_items():
    if hb129["d"] is None:
        hb129["path"] = os.path.join(J.CONFIG_DIR, "habitos.json")
        try:
            d = datos.read_json(hb129["path"])
        except Exception:                               # noqa: BLE001
            d = None
        hb129["d"] = d if isinstance(d, dict) and isinstance(d.get("items"), list) else {"items": [], "aviso": ""}
    return hb129["d"]["items"]


def _hb_save129():
    datos.write_json(hb129["path"], hb129["d"])


def habitos129_voice(text, t):
    o = HB.orden(text, t)
    if not o or getattr(J._tl, "via", None) in ("enlace", "mcp"):
        return False
    its, hoy = hb129_items(), datetime.date.today()
    if o[0] == "nuevo":
        if len(its) >= MAX_HB129:
            J.reply(f"Ya tienes {MAX_HB129} hábitos. Quita uno antes de agregar otro.", "HÁBITOS")
        elif any(HB.norm(h["nombre"]) == HB.norm(o[1]["nombre"]) for h in its):
            J.reply("Ese hábito ya lo tienes.", "HÁBITOS")
        else:
            its.append({**o[1], "desde": hoy.isoformat(), "hechos": []})
            _hb_save129()
            h = its[-1]
            cu = f"{h['veces']} {'vez' if h['veces'] == 1 else 'veces'} por semana" if h["veces"] else "todos los días" if len(h["dias"]) == 7 else "los " + ", ".join(HB.DIAS[i].replace("miercoles", "miércoles").replace("sabado", "sábado") for i in h["dias"])
            J.reply(f"Anotado: {h['nombre']}, {cu}. Cuando lo hagas, dímelo: «ya {h['nombre'].split()[0].lower()}» o «marca {h['nombre'].lower()}».", "HÁBITOS")
        return True
    if o[0] == "ver":
        J.reply(("\n".join(HB.linea(h, hoy) + "." for h in its)) if its else "No tienes hábitos. Di, por ejemplo, «nuevo hábito: caminar 30 minutos de lunes a viernes».", "HÁBITOS")
        return True
    if not its:
        return False
    h = HB.cual(its, o[1])
    if h is None:
        if o[0] in ("hecho", "ya"):
            return False                                # «ya terminé el informe» no es un hábito
        J.reply("No encuentro ese hábito. Los tuyos son: " + ", ".join(x["nombre"] for x in its) + ".", "HÁBITOS")
        return True
    if o[0] == "quita":
        its.remove(h)
        _hb_save129()
        J.reply(f"Quité «{h['nombre']}» de tus hábitos.", "HÁBITOS")
        return True
    if hoy.isoformat() in h["hechos"]:
        J.reply(f"Ya lo tenía marcado hoy. {HB.linea(h, hoy)}.", "HÁBITOS")
        return True
    h["hechos"] = sorted(set(h["hechos"] + [hoy.isoformat()]))[-500:]
    _hb_save129()
    J.reply(f"Marcado. {HB.linea(h, hoy)}.", "HÁBITOS")
    return True


def habitos129_tick(now=None):
    now = now or datetime.datetime.now()
    its = hb129_items()
    if now.hour != 19 or hb129["d"].get("aviso") == now.date().isoformat():
        return
    falta = [h for h in its if not h["veces"] and HB.pendiente(h, now.date())]
    hb129["d"]["aviso"] = now.date().isoformat()
    if its:
        _hb_save129()
    if falta:
        J.notify("De tus hábitos falta hoy: " + ", ".join(h["nombre"].lower() for h in falta[:4]) + ".", "HÁBITOS")


def _hb_worker129():
    while True:
        time.sleep(300)
        try:
            habitos129_tick()
        except Exception as e:                          # noqa: BLE001
            J.note_error("HÁBITOS", e)


def habitos129_start():
    threading.Thread(target=_hb_worker129, daemon=True, name="habitos").start()


__all__ = ["hb129", "hb129_items", "habitos129_voice", "habitos129_tick", "habitos129_start"]
