"""12.123: Jarvis se corrige solo: «¿qué has fallado?», «corrígete», «deshaz la mejora 2».

Una vez al día mira los errores que se repiten (mejora.py), propone un arreglo reversible y, con tu «sí», lo aplica y lo
vigila unos días. No cambia su propio código: para lo que no sabe arreglar deja un informe sin claves.
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import os
import re
import threading
import time

import errores
import mejora as MJ
from nucleo import J

_mj_state123 = {"dia": "", "n": 0}


def mj123_apply(g, d):
    antes = {k: J.settings.get(k) for k in d["cambios"]}
    J.apply_settings(dict(d["cambios"]))
    m = MJ.nueva(g, d, antes)
    J.notify(f"Listo, mejora {m['n']}: {d['dice']}. La vigilo {MJ.DIAS_PRUEBA} días; si no sirve, te propongo deshacerla.", "MEJORA")
    return m


def mj123_undo(m):
    J.apply_settings(dict(m["antes"]))
    m["estado"] = "deshecha"
    MJ.save()
    J.notify(f"Deshice la mejora {m['n']}: quedó como estaba antes.", "MEJORA")


def mj123_report(g):
    """El error repetido, con su traza y sin claves, en un archivo. → ruta."""
    out = os.path.join(J.settings["output_dir"], "Informes de Jarvis")
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, f"Error repetido {datetime.date.today():%Y-%m-%d} {MJ.data and abs(hash(g['firma'])) % 1000:03d}.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(errores.scrub(f"JARVIS {J.VERSION}\nParte: {g['origen']}\nVeces esta semana: {g['veces']} en {g['dias']} día(s)\nÚltima: {g['ultimo']}\n"
                              f"Orden: {g.get('orden', '')}\n\nError:\n{g.get('error', '')}\n\nTraza:\n{g.get('traza', '')}\n"))
    return path


def mj123_check(todas=False):
    """→ lista de propuestas [{"g", "d"}] (y cierra las que estaban a prueba)."""
    errs = errores.recent(MJ_MAX123)
    for m, res in MJ.revisar(errs):
        if res == "sirvió":
            J.notice_add(f"La mejora {m['n']} sirvió: el error no volvió ({m['dice']}).", "aviso", "MEJORA")
        elif m["cambios"]:
            J.request_approval("mejora", f"Deshacer la mejora {m['n']}", f"El error volvió después de «{m['dice']}».", on_ok=lambda x=m: mj123_undo(x),
                               on_no=lambda: J.reply("Vale, la dejo.", "MEJORA"), ttl=24 * 3600, quiet=True)
    out = []
    probando = {m["firma"] for m in MJ.data["mejoras"] if m["estado"] == "a prueba"}
    for g in MJ.grupos(errs):
        if g["firma"] in probando or (not todas and MJ.ya_visto(g["firma"])):
            continue
        d = MJ.diagnostico(g, J.settings)
        if "ai_backup_provider" in d["cambios"] and len(J.c73_keys()) < 2:
            d = dict(d, tipo="consejo", cambios={}, dice="tu IA se queda sin cuota y no hay otra con clave: guarda una segunda (Gemini es gratis)")
        out.append({"g": g, "d": d})
    return out[:3]


MJ_MAX123 = 400


def mj123_propose(pr):
    """Lo dice o lo pide, según el tipo. → frase."""
    g, d = pr["g"], pr["d"]
    MJ.marcar(g["firma"])
    base = f"{d['titulo']} ({g['veces']} veces esta semana, en {str(g['origen']).lower()})"
    if d["tipo"] == "ajuste":
        J.request_approval("mejora", f"Corregirme: {d['dice']}", f"{base}. Último error: {errores.scrub(g['error'])[:300]}\nCambio reversible: " +
                           ", ".join(f"{k} = {v}" for k, v in d["cambios"].items()), on_ok=lambda: mj123_apply(g, d),
                           on_no=lambda: J.reply("Vale, lo dejo así.", "MEJORA"), ttl=24 * 3600, quiet=True)
        return f"{base}. Puedo {d['dice']}: te lo dejé para aprobar"
    if d["tipo"] == "consejo":
        return f"{base}. {d['dice'][:1].upper() + d['dice'][1:]}".rstrip(".")
    try:
        name = os.path.basename(mj123_report(g))
    except OSError:
        name = ""
    return f"{base}. No sé arreglarlo solo" + (f"; dejé el informe «{name}» en Informes de Jarvis" if name else "")


def mejora123_tick(now=None):
    now = now or datetime.datetime.now()
    if not J.settings.get("self_repair", True) or now.hour < 9 or _mj_state123["dia"] == now.date().isoformat():
        return []
    _mj_state123["dia"] = now.date().isoformat()
    prs = mj123_check()
    if prs:
        J.notice_add("Me revisé: " + ". ".join(mj123_propose(p) for p in prs) + ".", "aviso", "MEJORA")
    return prs


_MJ_ASK123 = re.compile(r"^(?:jarvis\s+)?(?:que (?:has fallado|te ha fallado|errores (?:has tenido|se repiten))|en que has fallado|corrigete|revisate(?: solo)?|"
                     r"corrige tus errores|arreglate)(?: (?:hoy|esta semana))?$")
_MJ_LIST123 = re.compile(r"^(?:jarvis\s+)?que (?:mejoras (?:te hiciste|has hecho|tienes)|te has corregido)$")
_MJ_UNDO123 = re.compile(r"^(?:jarvis\s+)?deshaz la mejora(?: (\d{1,3}))?$")


def mejora123_voice(text, t):
    if _MJ_ASK123.match(t):
        prs = mj123_check(todas=True)
        J.reply(("Esto se repite: " + ". ".join(mj123_propose(p) for p in prs) + ".") if prs else
                "No tengo errores que se repitan esta semana.", "MEJORA")
        return True
    if _MJ_LIST123.match(t):
        ms = MJ.data["mejoras"][-5:]
        J.reply("; ".join(f"mejora {m['n']}, {m['dice']} ({m['estado']})" for m in ms).capitalize() + "." if ms else "Todavía no me he corregido nada.", "MEJORA")
        return True
    m = _MJ_UNDO123.match(t)
    if m:
        x = MJ.buscar(int(m.group(1))) if m.group(1) else next((y for y in reversed(MJ.data["mejoras"]) if y["estado"] in ("a prueba", "sirvió", "no sirvió")), None)
        if not x or x["estado"] == "deshecha" or not x["cambios"]:
            J.reply("No encuentro una mejora que se pueda deshacer.", "MEJORA")
        else:
            mj123_undo(x)
        return True
    return False


def _mj123_worker():
    time.sleep(420)
    while True:
        try:
            mejora123_tick()
        except Exception as e:                          # noqa: BLE001
            J.note_error("MEJORA", e)
        time.sleep(1800)


def mejora123_start():
    MJ.configure(os.path.join(J.CONFIG_DIR, "mejoras.json"))
    threading.Thread(target=_mj123_worker, daemon=True, name="mejora-sola").start()


__all__ = ["MJ_MAX123", "mj123_apply", "mj123_undo", "mj123_report", "mj123_check", "mj123_propose", "mejora123_tick", "mejora123_voice", "mejora123_start"]
