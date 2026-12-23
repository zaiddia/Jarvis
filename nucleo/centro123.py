"""12.123: el centro del superasistente: una página para ver y controlar fichas, misiones, trámites, navegador y mejoras.

«Abre el centro». También es la puerta de voz de las cinco habilidades. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import re

import agenteweb as AW
import mejora as MJ
import misiones as MI
import personas as PE
from nucleo import J

_CE_OPEN123 = re.compile(r"^(?:jarvis\s+)?(?:abre|muestra|muestrame|ver)\s+(?:el|tu)\s+centro(?: de (?:control|jarvis|misiones))?$")


def centro123_voice(text, t):
    if _CE_OPEN123.match(t):
        J.open_window("/centro", "Centro")
        J.reply("Te abro el centro: fichas, misiones, trámites y mejoras.", "CENTRO")
        return True
    if getattr(J._tl, "via", None) in ("enlace", "mcp") and re.search(r"\b(?:sabes de|sabes sobre|preparame para|ficha|mision|tramite)\b", t):
        J.reply("Eso solo lo hago si me lo pides tú, no desde un enlace ni otra IA.", "CENTRO")
        return True
    return bool(J.web123_voice(text, t) or J.misiones123_voice(text, t) or J.memoria123_voice(text, t) or J.mejora123_voice(text, t))


@J.app.route("/centro")
def centro123_page():
    from flask import abort, render_template, request
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)
    return render_template("centro123.html", version=J.VERSION)


def centro123_state():
    w = J.web123
    return {
        "personas": [{"id": p["id"], "nombre": PE.label(p), "curso": p.get("curso", ""), "tipo": p.get("tipo", ""),
                      "hechos": [dict(h, fecha=PE.fecha(h["fecha"])) for h in reversed(p["hechos"])]} for p in PE.data["personas"]],
        "ultima": {"titulo": J.mem123["titulo"], "items": [dict(x, fecha=PE.fecha(x.get("fecha"))) for x in J.mem123["items"]]},
        "misiones": [{"n": m["n"], "objetivo": m["objetivo"], "estado": m["estado"], "limite": m["limite"], "avance": MI.avance_txt(m),
                      "pasos": [{k: p[k] for k in ("titulo", "tipo", "fecha", "estado", "resultado")} for p in m["pasos"]],
                      "bitacora": m["bitacora"][-6:][::-1]} for m in reversed(MI.data["misiones"]) if m["estado"] != "propuesta"],
        "tramites": [{"nombre": x["nombre"], "sitio": AW.dominio(x["url"]), "pasos": len(x["pasos"]), "usado": x.get("usado", ""), "campos": AW.campos(x)}
                     for x in J.tr123["lista"]],
        "web": {"on": w["on"], "pedido": w["pedido"], "espera": w["espera"], "hist": w["hist"][-8:], "grabando": J.rec123["on"]},
        "mejoras": [{k: m[k] for k in ("n", "titulo", "dice", "estado", "fecha")} for m in reversed(MJ.data["mejoras"])]}


@J.socketio.on("centro123")
def handle_centro123(data=None):
    d = data or {}
    if J.lk_locked():
        return {"ok": False, "msg": "Jarvis está bloqueado: escribe tu PIN.", "estado": None}
    act, msg = str(d.get("accion") or ""), ""
    if act == "dato_borrar":
        msg = "Borrado." if PE.edit(str(d.get("pid")), str(d.get("hid"))) else "Ese dato ya no está."
    elif act == "dato_corregir" and str(d.get("texto") or "").strip():
        msg = "Corregido." if PE.edit(str(d.get("pid")), str(d.get("hid")), str(d["texto"])) else "Ese dato ya no está."
    elif act in ("pausa", "reanuda", "cancela"):
        m = MI.buscar(d.get("n") or 0)
        if m and m["estado"] in ("activa", "pausada"):
            m["estado"] = {"pausa": "pausada", "reanuda": "activa", "cancela": "cancelada"}[act]
            MI.nota(m, f"La dejaste {m['estado']}.")
            MI.save()
            msg = f"Misión {m['n']} {m['estado']}."
    elif act == "paso_hecho":
        m = MI.buscar(d.get("n") or 0)
        i = int(d.get("i") if d.get("i") is not None else -1)
        if m and 0 <= i < len(m["pasos"]):
            m["pasos"][i].update(estado="hecho", resultado=m["pasos"][i]["resultado"] or "Lo hiciste tú.")
            MI.nota(m, f"Hecho: {m['pasos'][i]['titulo']}.")
            MI.save()
            msg = "Marcado."
    elif act == "tramite":
        x = J.tr123_find(str(d.get("nombre") or ""))
        if not x:
            msg = "Ese trámite ya no está."
        elif J.web123["on"] or J.rec123["on"] or J.agent["busy"]:
            msg = "Mi navegador está ocupado."
        else:
            J.tr123_run(x, {str(k): str(v)[:500] for k, v in dict(d.get("valores") or {}).items()})
            msg = "Lo hago en mi navegador. Antes de enviar o guardar te pregunto."
    elif act == "web_parar":
        J.web123_stop()
        J.rec123.update(on=False, pasos=[])
        msg = "Me detuve."
    elif act == "mejora_deshacer":
        m = MJ.buscar(int(d.get("n") or 0))
        if m and m["cambios"] and m["estado"] != "deshecha":
            J.mj123_undo(m)
            msg = "Deshecha."
    return {"ok": True, "msg": msg, "estado": centro123_state()}


def centro123_start():
    J.memoria123_start()
    J.misiones123_start()
    J.web123_boot()
    J.mejora123_start()


__all__ = ["centro123_voice", "centro123_page", "centro123_state", "handle_centro123", "centro123_start"]
