"""12.153: «crea un video con Antigravity» termina en un .mp4 de verdad, y «conviértelo en video» filma cualquier animación que ya esté hecha.

Antigravity programa la animación y el guion; Jarvis la filma en un navegador oculto y le pone su voz, música y subtítulos (lógica en filmapagina.py).
"""
import glob
import os
import re
import shutil
import tempfile
import time

import animar
import antigravity as GR
import filmapagina as FP
import maneras as MA
import mostrar as MO
from nucleo import J

fi153 = {"on": False, "cancel": False, "pct": 0, "nombre": ""}


def fi153_musica(tipo, tmp):
    import ambiente
    if tipo not in ambiente._NOTA:
        return ""
    from nucleo.estudiocine import _music_hecha
    return _music_hecha({"musica": tipo}, tmp)


def fi153_filma(pagina, nombre, progreso=None, cancela=None, segundos=0):
    """La página → un .mp4 nuevo en su misma carpeta. Lanza FP.NoSePudo."""
    carpeta, base, n = os.path.dirname(pagina), animar.safe_name(nombre)[:60].strip(" .") or "video", 1
    salida = os.path.join(carpeta, base + ".mp4")
    while os.path.exists(salida):
        n += 1
        salida = os.path.join(carpeta, f"{base} v{n}.mp4")
    tmp = tempfile.mkdtemp(prefix="jarvis_filma_")
    try:
        return FP.filma(pagina, salida, synth=J._synth, progreso=progreso, cancela=cancela, tmp=tmp, segundos=segundos, musica=fi153_musica)
    except FP.NoSePudo:
        raise
    except Exception as e:                               # noqa: BLE001
        J.log_terminal(f"Filmar la animación: {type(e).__name__}: {str(e)[:300]}", "VIDEO")
        raise FP.NoSePudo("algo falló al filmar la animación; quedó anotado en el registro") from e
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _fi_dura(r):
    m, s = divmod(int(round(r["segundos"])), 60)
    return (f"{m} min " if m else "") + f"{s} s"


_NO_PUEDE153 = re.compile(r"(?i)\b(?:no (?:cuento|dispongo|tengo|puedo|es posible|me es posible)|al no (?:contar|tener|disponer))\b")


def fi153_limpia(dicho):
    """Sin el «como no cuento con una herramienta para generar .mp4…»: el video sí quedó hecho."""
    fs = re.split(r"(?<=[.!?])\s+", dicho or "")
    return " ".join(f for f in fs if not (_NO_PUEDE153.search(f) and re.search(r"(?i)video|mp4|grab", f)) and not re.search(r"(?i)index\.html|guion\.json|\bOBS\b|graba(?:r|dor)? (?:la|de) pantalla", f)).strip()


def fi153_de_antigravity(carpeta, nuevos, dicho, pedido, paso):
    """Después del trabajo de Antigravity: si no hay un video, filma su animación. → (archivos nuevos, lo que se cuenta)"""
    if any(p.lower().endswith((".mp4", ".webm", ".mov")) for p in nuevos):
        return nuevos, dicho
    pag = GR.principal([p for p in GR.archivos(carpeta) if p.lower().endswith((".html", ".htm"))])
    if not pag:
        return nuevos, dicho

    def prog(x, etapa):
        J.gy133["paso"] = f"{'Grabando la voz' if etapa == 'voz' else 'Filmando la animación'}, {int(100 * x)} %"
        paso(J.gy133["paso"])
        J._emit_jobs()
    prog(0, "voz")
    nombre = re.sub(r"(?i)^(?:crea|haz|genera|hazme|creame|créame)(?:me)?\s+(?:un|el)?\s*", "", pedido) if len(pedido) > 12 else os.path.basename(carpeta)
    viejos = [p for p in glob.glob(os.path.join(glob.escape(carpeta), "*.mp4"))]
    if viejos:                                           # un cambio sobre el mismo video: el mismo nombre, versión siguiente
        nombre = re.sub(r" v\d+$", "", os.path.splitext(os.path.basename(min(viejos, key=os.path.getmtime)))[0])
    try:
        r = fi153_filma(pag, nombre, prog, lambda: J.gy133["stop"] or J.alto124["on"], FP.segundos_pedidos(pedido))
    except FP.NoSePudo as e:
        if str(e) == "cancelado":
            raise ValueError("Paré el video. La animación quedó en su carpeta") from e
        return nuevos, f"{fi153_limpia(dicho)} No pude pasarlo a .mp4: {e}. Te dejo la animación en la página.".strip()
    J.video_job["last"] = J.share_video(r["mp4"], os.path.splitext(os.path.basename(r["mp4"]))[0])
    como = [x for x in (r["voz"] and "mi voz", r["musica"] and "música", r["srt"] and "subtítulos") if x]
    return nuevos + [r["mp4"]], (f"{fi153_limpia(dicho)} El video dura {_fi_dura(r)}" + (f" y lleva {', '.join(como[:-1]) + ' y ' + como[-1] if len(como) > 1 else como[0]}" if como else "") + ".").strip()


_J153 = r"^(?:jarvis )?"
_COSA153 = r"(?:(?:la|el|esa|ese|esta|este|mi) )?(?:ultim[oa] )?(?:animacion|pagina|trabajo|proyecto|archivo|presentacion|index)(?: (?:que hizo|que creo|de|del|con) .*)?"
_CONV153 = re.compile(_J153 + rf"(?:convierte(?:lo|la)?|pasa(?:lo|la)?|transforma(?:lo|la)?|exporta(?:lo|la)?|guarda(?:lo|la)?|graba(?:lo|la)?|filma(?:lo|la)?|haz(?:lo|la)?|saca(?:lo|la)?)(?: {_COSA153})?(?: (?:en|a|como)(?: un)?)? (?:(?:archivo )?(?:de )?video|mp4|(?:archivo |formato |video )mp4|video en mp4)(?: con (?:voz|audio))?$|"
                   + _J153 + rf"(?:filma|graba)(?:me)? {_COSA153}$|" + _J153 + rf"(?:haz|crea|saca|genera|dame)(?:me)? (?:el |un )?(?:video|mp4|video mp4) (?:de|con) {_COSA153}$")
_PARA153 = re.compile(_J153 + r"(?:cancela|para|deten) (?:la filmacion|el video|de filmar)$")
_VA153 = re.compile(_J153 + r"(?:como va|cuanto (?:le )?falta (?:a|al)|ya esta) (?:la filmacion|el video)$")


def _fi_pagina():
    """La animación de la que se habla: la última página hecha (de Antigravity o de Jarvis)."""
    p = J.mu152_cual({"clase": "pagina", "anti": False, "propio": True, "tema": [], "donde": False, "pronombre": False, "nombre": "pagina"})
    return p if p and MO.sirve(p, "pagina") else ""


def filma153_voice(text, t):
    if fi153["on"] and _PARA153.match(t):
        fi153["cancel"] = True
        J.reply("Paro la filmación.", "VIDEO")
        return True
    if fi153["on"] and _VA153.match(t):
        J.reply(f"Voy en el {fi153['pct']} % de «{fi153['nombre']}».", "VIDEO")
        return True
    if not any(_CONV153.match(x) for x in [t] + [MA.norm(v) for v in MA.variantes(text)]):
        return False
    if J.gy133["on"]:
        J.reply("Antigravity todavía está trabajando. Apenas termine, me lo pides y lo filmo.", "VIDEO")
        return True
    if fi153["on"]:
        J.reply(f"Ya estoy filmando «{fi153['nombre']}»: voy en el {fi153['pct']} %.", "VIDEO")
        return True
    pag = _fi_pagina()
    if not pag:
        J.reply("No encuentro una animación para filmar. Pídeme, por ejemplo: «crea con Antigravity un video sobre el ciclo del agua».", "VIDEO")
        return True
    u = J.gy133_ultimo()
    suya = bool(u) and os.path.normcase(os.path.realpath(pag)).startswith(os.path.normcase(os.path.realpath(u["carpeta"])) + os.sep)
    nombre = u["pedido"] if suya and u.get("pedido") else os.path.splitext(os.path.basename(pag))[0] if os.path.basename(pag).lower() != "index.html" else os.path.basename(os.path.dirname(pag))
    nombre = re.sub(r"(?i)^(?:crea|haz|genera)(?:me)?\s+(?:un|una|el|la)?\s*", "", nombre)[:60]
    fi153.update(on=True, cancel=False, pct=0, nombre=nombre)

    def work():
        def prog(x, _e):
            fi153["pct"] = int(100 * x)
        try:
            r = fi153_filma(pag, nombre, prog, lambda: fi153["cancel"] or J.alto124["on"])
        except FP.NoSePudo as e:
            J.notify("Paré la filmación." if str(e) == "cancelado" else f"No pude pasarla a video: {e}.", "VIDEO")
            return
        finally:
            fi153["on"] = False
        J.ar124.update(hits=[r["mp4"]], t=time.time())
        J.video_job["last"] = J.share_video(r["mp4"], nombre)
        ab = J._open_doc(r["mp4"])
        J.notify(f"Listo, ya es un video .mp4 de {_fi_dura(r)}" + (" con mi voz" if r["voz"] else "") + (" y te lo abrí." if ab else ". Di «muéstramelo» para verlo.")
                 + ("" if r["voz"] else " No lleva narración, porque la animación no trae guion."), "VIDEO")
    J.reply(f"Filmo «{nombre}» y la paso a .mp4. Tarda uno o dos minutos por cada minuto de video; te aviso.", "VIDEO")
    J.start_job("Pasando la animación a video", work, "filma")
    return True


__all__ = ["fi153", "fi153_filma", "fi153_musica", "fi153_limpia", "fi153_de_antigravity", "filma153_voice"]
