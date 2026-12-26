"""12.129: los trámites de Windows que salieron bien se guardan solos: «repite el trámite de las notas», «mis trámites de Windows».

La repetición sigue los mismos pasos sin preguntarle a la IA. Pasan por las mismas reglas y permisos de siempre; si una ventana cambió y
un paso ya no cuadra, la IA continúa desde ahí. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import os
import re
import threading
import time

import datos
import tramites as TR
from nucleo import J

ap129 = {"d": None, "path": None}
_AP_LISTA = re.compile(r"^(?:jarvis )?(?:mis|que|cuales) tramites (?:de|en|sabes(?: hacer)? en) (?:windows|mi pc|el pc)(?: (?:tengo|hay|sabes))?$")
_AP_REPITE = re.compile(r"^(?:jarvis )?(?:repite|vuelve a hacer|haz otra vez|haz de nuevo) (?:el |ese )?(?:(ultimo) )?tramite(?: (?:de|en) windows)?(?: numero)?(?: (?:de |del )?(.{1,80}))?$")
_AP_OLVIDA = re.compile(r"^(?:jarvis )?(?:olvida|borra|elimina) (?:el )?tramite (?:de windows )?(?:numero )?(\d{1,2})$")


def ap129_items():
    if ap129["d"] is None:
        ap129["path"] = os.path.join(J.CONFIG_DIR, "tramites_windows.json")
        try:
            d = datos.read_json(ap129["path"])
        except Exception:                               # noqa: BLE001
            d = None
        ap129["d"] = d if isinstance(d, list) else []
    return ap129["d"]


def ap129_save(pedido, plan, pasos):
    """Lo llama el trámite al terminar bien. pasos: las acciones que funcionaron, con el nombre del botón en vez de su número."""
    utiles = [p for p in pasos if p["accion"] != "excel_ver"]
    if not utiles or len(utiles) > 20:
        return
    its = ap129_items()
    its[:] = [x for x in its if TR.norm(x["pedido"]) != TR.norm(pedido)]
    its.append({"pedido": pedido[:300], "plan": plan, "pasos": utiles, "fecha": time.strftime("%Y-%m-%d")})
    del its[:-20]
    datos.write_json(ap129["path"], its)


def ap129_find(ultimo, dicho):
    its = ap129_items()
    if ultimo or not dicho:
        return its[-1] if its else None
    if dicho.isdigit():
        return its[int(dicho) - 1] if 0 < int(dicho) <= len(its) else None
    q = {w[:6] for w in TR.norm(dicho).split() if len(w) > 2 and w not in ("las", "los", "del", "que")}
    c = sorted(((len(q & {w[:6] for w in TR.norm(x["pedido"]).split()}), i) for i, x in enumerate(its)), reverse=True)
    return its[c[0][1]] if c and q and c[0][0] >= max(1, len(q) / 2) else None


def ap129_run(x):
    """Repite los pasos guardados; lo que no cuadre lo termina la IA."""
    J.tw128_run(x["pedido"], x["plan"], [dict(p) for p in x["pasos"]])


def aprendidos129_voice(text, t):
    lista, rep, olv = _AP_LISTA.match(t), _AP_REPITE.match(t), _AP_OLVIDA.match(t)
    if not (lista or rep or olv):
        return False
    if getattr(J._tl, "remote", False) or getattr(J._tl, "via", None) or getattr(J._tl, "encargo", None) is not None:
        J.reply("Los trámites en Windows solo los hago si estás frente al computador.", "TRÁMITE")
        return True
    its = ap129_items()
    if lista:
        J.reply("; ".join(f"{i + 1}, {x['pedido'][:90]}" for i, x in enumerate(its)) + ". Di «repite el trámite 1»." if its else
                "Todavía no he aprendido trámites de Windows. Cuando uno salga bien, lo guardo solo.", "TRÁMITE")
        return True
    if olv:
        n = int(olv.group(1))
        if 0 < n <= len(its):
            x = its.pop(n - 1)
            datos.write_json(ap129["path"], its)
            J.reply(f"Olvidé el trámite «{x['pedido'][:90]}».", "TRÁMITE")
        else:
            J.reply("No tengo ese trámite. Di «mis trámites de Windows» para verlos.", "TRÁMITE")
        return True
    x = ap129_find(rep.group(1), (rep.group(2) or "").strip())
    if not x:
        if not its:
            return False                                # puede ser un trámite web
        J.reply("No encuentro ese trámite. Di «mis trámites de Windows» para verlos.", "TRÁMITE")
        return True
    if J.tw128["on"]:
        J.reply("Ya estoy haciendo un trámite. Espera a que termine.", "TRÁMITE")
        return True
    if J.mn124["backend"] is None and not J.IS_WIN:
        J.reply("Manejar otros programas solo funciona en Windows.", "TRÁMITE")
        return True

    def ok():
        J.reply("Voy. Para detenerme di «para el trámite».", "TRÁMITE")
        threading.Thread(target=ap129_run, args=(x,), daemon=True, name="tramite").start()
    J.request_approval("tramite", f"Repetir el trámite: {x['pedido'][:120]}", f"Pasos: {'; '.join(x['plan']['pasos'])}. Programas: {', '.join(x['plan']['programas'])}.", on_ok=ok,
                       on_no=lambda: J.reply("Vale, no lo hago.", "TRÁMITE"), ttl=600, say=f"Repito el trámite «{x['pedido'][:120]}», igual que la última vez. ¿Lo hago? Di «sí» o «no».")
    return True


__all__ = ["ap129", "ap129_items", "ap129_save", "ap129_find", "ap129_run", "aprendidos129_voice"]
