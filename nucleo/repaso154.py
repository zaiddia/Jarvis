"""12.154: Jarvis se repasa solo cada noche y aprende las frases que tú le enseñas.

De madrugada (o al abrir, si el equipo estaba apagado) prueba la IA, tus claves, la voz, el micrófono, las cuentas y las órdenes que más usas;
arregla lo que puede y te cuenta por la mañana solo si algo quedó mal. «Cuando te diga "me voy", apaga la música y bloquea el equipo» manda sobre
cualquier otra regla. La lógica está en repaso.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import glob
import os
import tempfile
import threading
import time
from collections import Counter

import aprendizaje
import datos
import repaso as RP
import skills
from nucleo import J

rp154 = {"on": False, "previa": None, "uso": threading.local(), "inicio": time.time(), "ens": None, "vistas": None}
_rp_lock154 = threading.Lock()


def _rp_ruta154(n):
    return os.path.join(J.CONFIG_DIR, n)


def _rp_lee154(n, vacio):
    try:
        d = datos.read_json(_rp_ruta154(n))
    except Exception:                                   # noqa: BLE001  (no existe o quedó dañado)
        d = None
    return d if isinstance(d, type(vacio)) else vacio


# ============================================================================ LO QUE LE ENSEÑAS
def en154():
    if rp154["ens"] is None:
        rp154["ens"] = _rp_lee154("ordenes_ensenadas.json", {})
    return rp154["ens"]


def en154_pon(frase, orden):
    with _rp_lock154:
        d = en154()
        d[RP.norm(frase)] = {"frase": frase, "orden": orden, "f": datetime.date.today().isoformat(), "n": int((d.get(RP.norm(frase)) or {}).get("n", 0))}
        for k in sorted(d, key=lambda k: (d[k]["n"], d[k]["f"]))[:max(0, len(d) - RP.MAX)]:
            d.pop(k)
        datos.write_json(_rp_ruta154("ordenes_ensenadas.json"), d)
    J.r55_memo_drop(RP.norm(frase))                     # lo que había entendido antes para esa frase ya no vale


def en154_quita(frase):
    with _rp_lock154:
        x = en154().pop(RP.norm(frase), None)
        if x:
            datos.write_json(_rp_ruta154("ordenes_ensenadas.json"), en154())
    return x


def _en_corre154(orden):
    """Hace cada paso por el camino de siempre (con sus permisos). → los que no reconoció"""
    mal = []
    for p in RP.pasos(orden):
        if J.alto124["on"]:
            break
        antes = getattr(rp154["uso"], "on", False)
        rp154["uso"].on = True                          # una orden enseñada no llama a otra: no hay vueltas
        try:
            hecho = J.nl_run(p) or J.nl_understand(p, J.normalize(p))
        finally:
            rp154["uso"].on = antes
        if not hecho:
            mal.append(p)
    return mal


def _en_ajeno154():
    """Un enlace, otra IA o la conversación en vivo no me enseñan órdenes."""
    return getattr(J._tl, "via", None) in ("enlace", "mcp")


def en154_directa(text, t):
    """Lo primero al recibir una frase: ¿me la enseñaste? ¿me estás corrigiendo o enseñando? → True si quedó atendida."""
    if getattr(rp154["uso"], "on", False) or getattr(J._tl, "nl_pass", False) or J.dictation_on.is_set():
        return False
    x = en154().get(RP.norm(text)) or en154().get(t)
    if x and not J._st.get("session") and not J._st.get("convo"):
        J.log_terminal(f"«{text.strip()}» me la enseñaste: «{x['orden']}».", "APRENDE")
        mal = _en_corre154(x["orden"])
        x["n"] += 1
        if mal:
            J.reply(f"Me enseñaste que «{x['frase']}» es «{x['orden']}», pero no supe hacer «{mal[0]}». Enséñamelo con otras palabras.", "APRENDE")
        return True
    c = RP.corrige(text)
    if c and not _en_ajeno154():
        p = rp154["previa"]
        if p and time.time() - p[1] < 180:
            en154_pon(p[0], c)
            J.log_terminal(f"Corrección: «{p[0]}» → «{c}».", "APRENDE")
            mal = _en_corre154(c)
            J.reply((f"Tampoco supe hacer «{mal[0]}»; dímelo con otras palabras." if mal else f"Aprendido: la próxima vez que digas «{p[0]}» hago eso."), "APRENDE")
            if mal:
                en154_quita(p[0])
        elif (mal := _en_corre154(c)):
            J.reply(f"No supe hacer «{mal[0]}». Dímelo con otras palabras.", "APRENDE")
        return True
    if not getattr(J._tl, "via", None) and len(t.split()) <= 16 and not RP.ensena(text) and not RP.pide(text, t):
        rp154["previa"] = (text.strip(), time.time())
    return False


def en154_ensena(frase, orden):
    """→ lo que se contesta"""
    en154_pon(frase, orden)
    ps = RP.pasos(orden)
    return f"Aprendido. Cuando digas «{frase}» haré " + (f"«{ps[0]}»." if len(ps) == 1 else f"{len(ps)} cosas: " + ", ".join(f"«{p}»" for p in ps) + ".")


# ============================================================================ EL REPASO
def _re_claves154(add):
    actual = J.settings.get("ai_provider", "")
    for pid in sorted(J.c73_keys() - {actual})[:6]:
        nom = J.PROVIDERS[pid].get("short", pid)
        try:
            r = J.ai_test({"ai_provider": pid})
            bien, msg = bool(r.get("test_ok")), str(r.get("test_msg") or "")
        except Exception as e:                          # noqa: BLE001
            bien, msg = False, str(getattr(e, "why", e))
        add("Claves guardadas", "ok" if bien else "aviso", f"{nom}: funciona." if bien else f"{nom} no responde: {msg[:120]}", "ajustes:claves")


def _re_voz154(add):
    base = os.path.join(tempfile.gettempdir(), f"jarvis_repaso_{os.getpid()}")
    try:
        p = J._synth("Prueba de voz.", base)
        ok = bool(p) and os.path.getsize(p) > 800
    except Exception:                                   # noqa: BLE001
        p, ok = None, False
    add("Voz", "ok" if ok else "fallo", "Pude generar mi voz." if ok else "No pude generar mi voz: ni la de internet ni la del equipo respondieron", "ajustes:voz")
    for f in glob.glob(base + "*"):
        try:
            os.remove(f)
        except OSError:
            pass


def re154_ordenes(ahora=None):
    """Las órdenes que más usas, ¿todavía se reconocen? (sin hacerlas). → (probadas, [las que ya no])"""
    corte = (ahora or time.time()) - 21 * 86400
    c = Counter((a.get("text", ""), str(a.get("key", "")).split(":")[0]) for a in aprendizaje.data["acciones"] if a.get("ts", 0) >= corte)
    n, mal = 0, []
    for (txt, clave), _k in c.most_common(25):
        if not txt or clave not in skills.REGISTRY:
            continue
        n += 1
        d = skills.parse(txt)
        if not d and RP.norm(txt) not in J._r55_memo() and RP.norm(txt) not in en154():
            mal.append(txt)
    return n, mal


def _re_arregla154(items):
    """Arreglos seguros y que se pueden deshacer. Cada uno deja en su fila lo que hizo."""
    def fila(grupo, estado, texto, arreglado):
        items.append({"grupo": grupo, "estado": estado, "texto": texto, "arreglo": "", "arreglado": arreglado})
    if J.settings["mic_enabled"] and J.state.get("mic") == "error":
        J.mic_restart.set()
        time.sleep(0 if J.CONFIG_DIR.startswith(tempfile.gettempdir()) else 6)
        ok = J.state.get("mic") == "on"
        if ok:
            for x in items:
                if x["estado"] == "fallo" and "micrófono" in x["texto"].lower():
                    x.update(estado="ok", texto="El micrófono está escuchando.")
        fila("Micrófono y escucha", "ok" if ok else "aviso", "Volví a abrir el micrófono" + ("." if ok else ", pero sigue fallando."), "reabrí el micrófono" if ok else "")
    if J.settings.get("ai_provider") == "ollama" and J.IS_WIN and J.ollama is not None and not J._ollama_ping(J.settings["ollama_host"].rstrip("/")):
        ok = J.ollama_ensure()
        fila("Inteligencia artificial", "ok" if ok else "fallo", "Ollama estaba cerrado" + (" y lo encendí." if ok else " y no pude encenderlo."), "encendí Ollama" if ok else "")
    try:
        import respaldo
        L = respaldo.listing(J.backup_folder())
        vieja = not L or (datetime.datetime.now() - datetime.datetime.fromisoformat(str(L[0]["date"])[:19])).days >= 7
    except Exception:                                   # noqa: BLE001
        vieja = False
    if vieja:
        try:
            J.make_backup("auto")
            fila("Copias de seguridad", "ok", "Hacía más de una semana sin copia y la hice.", "hice una copia de seguridad")
        except Exception as e:                          # noqa: BLE001
            fila("Copias de seguridad", "fallo", f"No pude hacer la copia de seguridad: {str(e)[:100]}", "")
    n = 0
    for f in glob.glob(os.path.join(tempfile.gettempdir(), "jarvis_*")):      # solo lo mío, de hace más de dos días
        try:
            if os.path.isfile(f) and time.time() - os.path.getmtime(f) > 2 * 86400:
                n += os.path.getsize(f)
                os.remove(f)
        except OSError:
            pass
    if n > 50e6:
        fila("Equipo", "ok", f"Borré {n / 1e6:.0f} MB de archivos temporales míos.", f"liberé {n / 1e6:.0f} MB")


def re154_pendientes():
    d = J.c71_data()
    return RP.pendientes(d["fallos"], J.fallos_all()[-300:], set(en154()) | set(J._r55_memo()), set(_re_vistas154()))


def _re_vistas154():
    if rp154["vistas"] is None:
        rp154["vistas"] = _rp_lee154("repaso_descartadas.json", [])
    return rp154["vistas"]


def re154_corre():
    """El repaso completo. Tarda uno o dos minutos y no hace ninguna orden. → el informe, que queda guardado."""
    if rp154["on"]:
        return None
    rp154["on"] = True
    try:
        items = [dict(x) for x in J.system_check() if x["estado"] != "info"]

        def add(grupo, estado, texto, arreglo=""):
            items.append({"grupo": grupo, "estado": estado, "texto": texto, "arreglo": "" if estado == "ok" else arreglo})
        if not J.is_offline():
            _re_claves154(add)
        _re_voz154(add)
        n, mal = re154_ordenes()
        if n:
            add("Tus órdenes", "ok" if not mal else "aviso", f"Las {n} órdenes que más usas se reconocen." if not mal else
                "Ya no reconozco " + ", ".join(f"«{x}»" for x in mal[:4]))
        _re_arregla154(items)
        rep = {"f": datetime.datetime.now().isoformat(timespec="minutes"), "items": items, "frases": len(re154_pendientes()), "version": J.VERSION}
        datos.write_json(_rp_ruta154("repaso.json"), rep)
        return rep
    finally:
        rp154["on"] = False


def re154_ultimo():
    return _rp_lee154("repaso.json", {})


def re154_tick(ahora=None):
    ahora = ahora or datetime.datetime.now()
    if not J.settings.get("daily_check", True) or not RP.toca(ahora, str(re154_ultimo().get("f", ""))[:10], J.r55_idle(), time.time() - rp154["inicio"]):
        return None
    rep = re154_corre()
    if rep:
        J.log_terminal("Repaso del día: " + RP.cuenta(rep), "REPASO")
        if any(x["estado"] == "fallo" or x.get("arreglado") for x in rep["items"]):
            J.notice_add("Repaso del día: " + RP.cuenta(rep), "aviso", "REPASO")
    return rep


# ============================================================================ VOZ Y PÁGINA
def repaso154_voice(text, t):
    if _en_ajeno154():
        return False
    e = RP.ensena(text)
    if e:
        J.reply(en154_ensena(*e) if e[0] else e[1], "APRENDE")
        return True
    p = RP.pide(text, t)
    if not p:
        return False
    if p[0] == "olvida":
        x = en154_quita(p[1])
        J.reply(f"Olvidado: «{x['frase']}» ya no hace «{x['orden']}»." if x else f"No me habías enseñado «{p[1]}».", "APRENDE")
    elif p[0] == "lista":
        L = sorted(en154().values(), key=lambda x: -x["n"])
        J.reply(("Me has enseñado " + "; ".join(f"«{x['frase']}» → «{x['orden']}»" for x in L[:8]) + (f" y {len(L) - 8} más" if len(L) > 8 else "") + ".") if L else
                "Todavía nada. Di, por ejemplo: «cuando te diga “me voy”, apaga la música y bloquea el equipo».", "APRENDE")
    elif p[0] == "no_entendi":
        L = re154_pendientes()
        J.open_window("/repaso", "Repaso")
        J.reply((f"No te entendí {len(L)} {'frase' if len(L) == 1 else 'frases'}, por ejemplo «{L[0]['frase']}». Te abrí el repaso para que me digas qué {'era' if len(L) == 1 else 'era cada una'}.") if L else
                "No tengo frases pendientes. Te abrí el repaso por si quieres enseñarme algo.", "APRENDE")
    elif p[0] == "anoche":
        r = re154_ultimo()
        J.reply(RP.cuenta(r) if r else "Todavía no he hecho mi primer repaso. Di «haz tu repaso» y lo hago ahora.", "REPASO")
    elif rp154["on"]:
        J.reply("Ya estoy en eso.", "REPASO")
    else:
        J.reply("Me reviso: la IA, tus claves, la voz, las cuentas y las órdenes que más usas. Tarda uno o dos minutos.", "REPASO")

        def work():
            r = re154_corre()
            if r:
                J.notify(RP.cuenta(r), "REPASO")
        J.start_job("Repaso de Jarvis", work, "repaso")
    return True


@J.app.route("/repaso")
def repaso154_page():
    from flask import abort, render_template, request
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)
    return render_template("repaso154.html", version=J.VERSION)


def _re_estado154():
    return {"rep": re154_ultimo(), "on": rp154["on"], "pendientes": re154_pendientes(),
            "ens": [dict(v, k=k) for k, v in sorted(en154().items(), key=lambda kv: -kv[1]["n"])], "diario": bool(J.settings.get("daily_check", True))}


@J.socketio.on("repaso154")
def handle_repaso154(data=None):
    d, msg = data or {}, ""
    if J.lk_locked():
        return {"ok": False, "msg": "Jarvis está bloqueado: escribe tu PIN."}
    a, frase, orden = str(d.get("accion") or ""), str(d.get("frase") or "").strip(), str(d.get("orden") or "").strip()
    if a == "ensenar":
        r = RP.ensena(f"cuando te diga «{frase}», {orden}") if frase and orden else None
        msg = (en154_ensena(frase, orden) if r[0] else r[1]) if r else "Escribe la frase y qué quieres que haga."
    elif a == "olvidar":
        msg = "Olvidado." if en154_quita(frase) else "Esa ya no estaba."
    elif a == "descartar" and frase:
        v = _re_vistas154()
        v[:] = (v + [RP.norm(frase)])[-400:]
        datos.write_json(_rp_ruta154("repaso_descartadas.json"), v)
    elif a == "adivina" and frase:                       # qué cree la IA que querías; no hace nada
        try:
            r = J._nl_ask(frase)
            return {"ok": True, "orden": r.get("orden") or (r.get("opciones") or [""])[0], "msg": ""}
        except Exception as e:                          # noqa: BLE001
            return {"ok": False, "orden": "", "msg": f"La IA no respondió: {getattr(e, 'why', e)}"}
    elif a == "revisar":
        if not rp154["on"]:
            threading.Thread(target=lambda: (re154_corre(), J.socketio.emit("repaso154_listo", {})), daemon=True, name="repaso").start()
        return {"ok": True, "msg": "Revisando…", "estado": dict(_re_estado154(), on=True)}
    elif a == "diario":
        J.apply_settings({"daily_check": bool(d.get("on"))})
    return {"ok": True, "msg": msg, "estado": _re_estado154()}


def _rp_worker154():
    time.sleep(120)
    while True:
        try:
            re154_tick()
        except Exception as e:                          # noqa: BLE001
            J.note_error("REPASO", e)
        time.sleep(300)


def repaso154_start():
    threading.Thread(target=_rp_worker154, daemon=True, name="repaso-diario").start()


__all__ = ["rp154", "en154", "en154_pon", "en154_quita", "en154_directa", "en154_ensena", "re154_ordenes", "re154_pendientes", "re154_corre", "re154_ultimo", "re154_tick",
           "repaso154_voice", "repaso154_page", "handle_repaso154", "repaso154_start"]
