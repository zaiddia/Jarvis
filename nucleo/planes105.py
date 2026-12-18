"""12.105: cine y planes en la ciudad, de una foto a la lista del mercado, y fuentes a la vista (lógica pura en planes.py).

Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import threading

import adjuntos
import humano
import investigar
import notas
import planes as PL
import vidadiaria as vd
from nucleo import J

pl105 = {"last": None, "lock": threading.Lock()}


def _pl105_run(fn, label):
    if getattr(J._tl, "capture", None) is not None:
        fn()
    else:
        J.start_job(label, fn, "planes")


# ============================================================================ CINE Y PLANES
def _pl105_get(url, timeout=15):
    return J._get_public(url, timeout=timeout)[:1500000]


def pl105_cine_page(city):
    """La cartelera de la ciudad, directo de la fuente. → (texto, [(sala, url)], url) o ("", [], "")."""
    url = ""
    try:
        url = PL.cine_city_url(PL.cine_city_links(_pl105_get(PL.CINE_HOME)), city)
    except Exception as e:                              # noqa: BLE001
        J.log_terminal(f"Cartelera: no abrió la página general ({str(e)[:80]})", "AVISO")
        url = PL.CINE_KNOWN.get(PL.norm(PL.short_city(city)), "")
    for u in ([url] if url else []) + [PL.CINE_HOME]:
        try:
            raw = _pl105_get(u)
        except Exception as e:                          # noqa: BLE001
            J.log_terminal(f"Cartelera: {u} no abrió ({str(e)[:80]})", "AVISO")
            continue
        txt = PL.html_text(raw)
        if len(txt) > 200:
            return txt, (PL.sala_links(raw, city) if u == url else []), u
    return "", [], ""


def pl105_search(kind, city, start, end):
    """→ (planes validados, salas con horarios). Solo con lo que dicen las páginas (no inventa)."""
    blocks, salas = [], []
    if kind == "cine":
        txt, salas, url = J.pl105_cine_page(city)
        if txt:
            blocks.append(f"PÁGINA DE CARTELERA ({url}):\n{txt}")
    results, seen = [], set()
    for q in PL.queries(kind, city, start, end, datetime.date.today()):
        try:
            for r in J._web_results(q) or []:
                if r.get("url") not in seen:
                    seen.add(r.get("url"))
                    results.append(r)
        except Exception as e:                          # noqa: BLE001
            J.log_terminal(f"Planes: la búsqueda falló ({str(e)[:80]})", "AVISO")
    if results:
        blocks.append("RESULTADOS DEL BUSCADOR:\n" + humano.facts_text(results, n=12))
    if kind == "planes":                                # los resúmenes casi nunca traen fecha y lugar: se leen las páginas
        for r in results[:3]:
            try:
                page = investigar.page_text(_pl105_get(r["url"], 10), 5000)
            except Exception:                           # noqa: BLE001
                continue
            if page:
                blocks.append(f"PÁGINA {r.get('fuente') or r['url']}:\n{page}")
    if not blocks:
        return [], salas
    raw = J.ai_chat([{"role": "user", "content": PL.extract_prompt(kind, city, start, end, "\n\n".join(blocks))}],
                    json_mode=True, max_tokens=2500)
    return PL.parse_items(J._extract_json(raw), start, end, kind), salas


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
            items, salas = J.pl105_search(kind, city, start, end)
        except Exception as e:                          # noqa: BLE001
            J.reply(f"No pude buscar: {str(e)[:120]}.", "PLANES")
            return
        with pl105["lock"]:
            pl105["last"] = {"kind": kind, "city": city, "when": when, "items": items, "salas": salas,
                             "t": datetime.datetime.now().isoformat(timespec="minutes")}
        if items:
            msg = PL.say_items(items, kind, city, when) + " Le abrí la página con los detalles" + (
                f" y los horarios de las {len(salas)} salas." if salas else "." if kind == "cine" else " y un botón para agendar.")
        elif salas:
            msg = f"No pude leer los títulos de la cartelera, pero le abrí las {len(salas)} salas de {city} con sus horarios."
        else:
            msg = PL.say_items(items, kind, city, when)
        J.reply(msg, "PLANES")
        if items or salas:
            J.open_window("/planes", "Cine y planes")
    _pl105_run(work, "Buscando planes")
    return True


@J.app.route("/planes")
def pl105_page():
    from flask import abort, render_template
    from flask import request as rq
    if rq.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)
    last = pl105["last"] or {"kind": "planes", "city": "", "when": "", "items": [], "t": ""}
    return render_template("planes105.html", look=J.settings.get("look", "clasico"), data=last)


@J.app.route("/planes/abrir", methods=["POST"])
def pl105_open():
    """Abre en el navegador los horarios de una sala (solo páginas de la cartelera)."""
    from flask import abort, jsonify
    from flask import request as rq
    if rq.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)
    url = str((rq.get_json(silent=True) or {}).get("url") or "")
    if url not in [u for _n, u in (pl105["last"] or {}).get("salas", [])]:
        return jsonify({"ok": False})
    J.webbrowser.open(url)
    return jsonify({"ok": True})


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
    _pl105_run(work, "Leyendo la foto")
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


__all__ = ["pl105", "pl105_search", "planes105_voice", "pl105_page", "pl105_add", "pl105_open", "pl105_cine_page", "pl105_photo_voice", "src105_reset",
           "src105_add", "src105_line", "planes105_hooks"]
