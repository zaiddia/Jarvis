"""12.105: cine y planes en la ciudad, de una foto a la lista del mercado, y fuentes a la vista (lógica pura en planes.py).

Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import threading

import adjuntos
import humano
import notas
import planes as PL
import vidadiaria as vd
from nucleo import J

pl105 = {"last": None, "lock": threading.Lock()}


# ============================================================================ CINE Y PLANES
def pl105_search(kind, city, start, end):
    """→ lista de planes validados (de lo que dicen los resultados de internet)."""
    results, seen = [], set()
    for q in PL.queries(kind, city, start, end, datetime.date.today()):
        try:
            for r in J._web_results(q) or []:
                if r.get("url") not in seen:
                    seen.add(r.get("url"))
                    results.append(r)
        except Exception as e:                          # noqa: BLE001
            J.log_terminal(f"Planes: la búsqueda falló ({str(e)[:80]})", "AVISO")
    if not results:
        return []
    raw = J.ai_chat([{"role": "user", "content": PL.extract_prompt(kind, city, start, end, humano.facts_text(results, n=12))}],
                    json_mode=True, max_tokens=2500)
    return PL.parse_items(J._extract_json(raw), start, end, kind)


def planes105_voice(text, t):
    kind = PL.plans_request(t)
    if not kind:
        return False
    if J.is_offline():
        J.reply("Sin internet no puedo ver la cartelera ni los planes.", "PLANES")
        return True
    city = PL.city_in(t, (J.settings.get("weather_city") or "Cali").split(",")[0].strip())
    start, end, when = PL.date_range(t, datetime.date.today())
    J.reply("Miro la cartelera…" if kind == "cine" else f"Busco planes en {city} para {when}…", "PLANES")

    def work():
        try:
            items = J.pl105_search(kind, city, start, end)
        except Exception as e:                          # noqa: BLE001
            J.reply(f"No pude buscar: {str(e)[:120]}.", "PLANES")
            return
        with pl105["lock"]:
            pl105["last"] = {"kind": kind, "city": city, "when": when, "items": items, "t": datetime.datetime.now().isoformat(timespec="minutes")}
        J.reply(PL.say_items(items, kind, city, when) + (" Le abrí la página con los detalles" + ("" if kind == "cine" else
                " y un botón para agendar") + "." if items else ""), "PLANES")
        if items:
            J.open_window("/planes", "Cine y planes")
    if getattr(J._tl, "capture", None) is not None:
        work()
    else:
        threading.Thread(target=work, daemon=True).start()
    return True


@J.app.route("/planes")
def pl105_page():
    from flask import abort, render_template
    from flask import request as rq
    if rq.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)
    last = pl105["last"] or {"kind": "planes", "city": "", "when": "", "items": [], "t": ""}
    return render_template("planes105.html", look=J.settings.get("look", "clasico"), data=last)


@J.app.route("/planes/agendar", methods=["POST"])
def pl105_add():
    from flask import abort, jsonify
    from flask import request as rq
    if rq.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)
    try:
        i = int((rq.get_json(silent=True) or {}).get("i", -1))
        it = (pl105["last"] or {}).get("items", [])[i]
    except (TypeError, ValueError, IndexError):
        return jsonify({"ok": False, "msg": "Ese plan ya no está en la lista."})
    if not it.get("fecha"):
        return jsonify({"ok": False, "msg": "Ese plan no tiene fecha: no lo puedo agendar."})
    n = notas.add(PL.agenda_text(it))
    J._notes_changed()
    when = notas.when_spoken(n)
    return jsonify({"ok": True, "msg": f"Agendado{': ' + when if when else ''}. Le aviso antes."})


# ============================================================================ DE UNA FOTO A LA LISTA DEL MERCADO
def pl105_photo_voice(text, t):
    if not PL.PHOTO_LIST_RX.search(t):
        return False
    its = [x for x in adjuntos.recent(1800) if x["tipo"] == "imagen"]
    if not its:
        J.reply("Súbame primero la foto (con el clip, arrastrándola o desde el celular) y después dígame «agrega lo que falta a "
                "la lista del mercado».", "LISTAS")
        return True
    J.reply("Miro la foto…", "LISTAS")

    def work():
        try:
            tipo, que, items = PL.parse_photo(J._vision_json(PL.photo_prompt(), its[-1]["ruta"]))
        except Exception as e:                          # noqa: BLE001
            J.reply(f"No pude ver la foto: {str(e)[:120]}.", "LISTAS")
            return
        if not items:
            J.reply("En la foto no vi nada claro para la lista del mercado.", "LISTAS")
            return
        lst = vd.list_name("mercado") or "mercado"
        added = vd.add_items(lst, items)
        n = len(vd.pending_items(lst))
        de = {"despensa": "Por lo que vi, falta", "receta": f"Para {que or 'la receta'} se necesita", "lista": "En la lista escrita dice"}.get(tipo, "Vi")
        if added:
            J.reply(f"{de}: {', '.join(items)}. Agregué {len(added)} a la lista del mercado (ya tiene {n}). Si sobra algo, dígame "
                    "«quita … de la lista del mercado».", "LISTAS")
        else:
            J.reply(f"{de}: {', '.join(items)}. Todo eso ya estaba en la lista del mercado.", "LISTAS")
    if getattr(J._tl, "capture", None) is not None:
        work()
    else:
        threading.Thread(target=work, daemon=True).start()
    return True


# ============================================================================ FUENTES A LA VISTA
def src105_reset():
    J._tl.src105 = []


def src105_add(*names):
    if not hasattr(J._tl, "src105"):
        J._tl.src105 = []
    J._tl.src105.extend(n for n in names if n)


def src105_line():
    if not J.settings.get("show_sources", True):
        return ""
    line = PL.sources_line(getattr(J._tl, "src105", []))
    return ("\n\n" + line) if line else ""


def planes105_hooks(text, t):
    return J.pl105_photo_voice(text, t) or J.planes105_voice(text, t)


__all__ = ["pl105", "pl105_search", "planes105_voice", "pl105_page", "pl105_add", "pl105_photo_voice", "src105_reset",
           "src105_add", "src105_line", "planes105_hooks"]
