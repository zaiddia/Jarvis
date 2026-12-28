"""12.79: modo salón y comodidades de los mejores asistentes.

  · Candado con PIN: «bloquea Jarvis» (o solo, al abrir el proyector si lo activas). Lo privado (notas, observador,
    asistencia, datos de estudiantes, correo, mensajes, dinero, salud, diario, Ajustes) pide el PIN, que se escribe en
    una ventana (nunca en voz alta). «Desbloquea Jarvis» · «ponle un PIN a Jarvis».
  · Paneles fijos: «hazme un panel con mi horario de hoy, el clima y los pendientes» → una ventanita en el escritorio
    que se actualiza sola. «Abre mi panel» · «¿qué paneles tengo?» · «borra el panel …».
  · Fotos de referencia: «guarda esta foto como el logo del colegio» y luego «haz un afiche del día del idioma con el
    logo del colegio». Para objetos, mascotas, logos y lugares (no fotos de estudiantes). Solo en tu PC.
  · Listas de música descritas: «ponme música para que los niños trabajen concentrados» → una lista en YouTube.
    «Guarda esta lista como concentración» · «pon la lista concentración» · «¿qué listas de música tengo?».
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import json
import os
import re
import shutil
import threading
import time
import urllib.parse
import uuid

import adjuntos
import candado as LK
import festivos
import horario
import mezclas as MX
import paneles as PN
import tareas
from nucleo import J

lk79 = {"tries": 0, "wait_until": 0.0}
pn79 = {"cache": {}}
mx79 = {"last": None}


# ============================================================================ 1. EL CANDADO
def lk_locked():
    return bool(J.settings.get("lock_active")) and bool(J.settings.get("lock_pin_hash"))


def lk_set(on, why=""):
    if on and why != "no te veo":
        J.vs139["mio"] = False                         # 12.139: lo cerraste tú (o el proyector): tu cara no lo abre sola
    J.settings["lock_active"] = bool(on)
    try:
        J.save_settings_file()
    except OSError:
        pass
    try:
        J.socketio.emit("candado", {"on": bool(on)})
    except Exception:
        pass
    if on and why:
        J.log_terminal(f"Jarvis quedó bloqueado ({why}).", "CANDADO")


def lk_try(pin):
    """→ (ok, mensaje). Cinco intentos fallidos: espera 5 minutos."""
    now = time.time()
    if now < lk79["wait_until"]:
        return False, f"Demasiados intentos. Espera {int((lk79['wait_until'] - now) / 60) + 1} minutos."
    if LK.check(pin, J.settings.get("lock_pin_hash", "")):
        lk79["tries"] = 0
        lk_set(False)
        J.vs139_pin()                                  # 12.139: ¿era para aprender tu cara?
        return True, "Jarvis desbloqueado."
    lk79["tries"] += 1
    if lk79["tries"] >= LK.MAX_TRIES:
        lk79.update(tries=0, wait_until=now + LK.WAIT_SECS)
        J.log_terminal("Candado: 5 intentos fallidos de PIN.", "CANDADO")
        return False, "PIN incorrecto 5 veces: espera 5 minutos."
    return False, f"PIN incorrecto ({LK.MAX_TRIES - lk79['tries']} intentos más)."


def lk_gate(text, t):
    """True si la orden se detuvo porque Jarvis está bloqueado y toca algo privado."""
    if not lk_locked():
        return False
    try:
        names = bool(J.privacy_names_in(text))
    except Exception:
        names = False
    if not LK.is_protected(t, names):
        return False
    J.reply("Jarvis está bloqueado y eso es privado. Escribe tu PIN en la ventana que abrí (no lo digas en voz alta).", "CANDADO")
    J.open_window("/candado", "Desbloquear Jarvis")
    return True


def lk_auto(why="proyector"):
    J.vs139["mio"] = False                             # 12.139: con el proyector abierto, solo el PIN
    if J.settings.get("lock_on_projector", True) and J.settings.get("lock_pin_hash") and not J.settings.get("lock_active"):
        lk_set(True, why)
        J.notify("Abrí el proyector: bloqueé lo privado (notas, observador, correo…). Para verlo, «desbloquea Jarvis».", "CANDADO")


@J.app.before_request
def lk_before():
    from flask import render_template_string, request
    if lk_locked() and LK.path_protected(request.path):
        return render_template_string(_LK_PAGE, modo="abrir", msg="Jarvis está bloqueado: escribe tu PIN para ver esto.",
                                      siguiente=request.path), 423
    return None


_LK_PAGE = """<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Candado de Jarvis</title>
<style>body{margin:0;background:radial-gradient(50vw 50vh at 0 0,#8b6cff66,transparent 72%),radial-gradient(50vw 60vh at 100% 100%,#22e1ff4d,transparent 72%),#080c1f;color:#eef3ff;font:16px "Segoe UI Variable Text","Segoe UI",system-ui;display:flex;align-items:center;justify-content:center;min-height:100vh}
.c{background:linear-gradient(165deg,#ffffff24,#ffffff0b 45%,#ffffff12);border:1px solid #ffffff2b;box-shadow:0 30px 80px #02031699,inset 0 1px 0 #ffffff40;border-radius:26px;padding:28px;width:330px;text-align:center}
input{width:100%;box-sizing:border-box;font-size:26px;letter-spacing:8px;text-align:center;padding:11px;margin:8px 0;border-radius:14px;border:1px solid #ffffff2b;background:#05081c80;color:#fff}
input:focus{outline:0;border-color:#22e1ff;box-shadow:0 0 0 3px #22e1ff38}
button{width:100%;padding:12px;margin-top:6px;border:1px solid #ffffff66;border-radius:14px;background:linear-gradient(180deg,#ffffff57,#fff0 56%),linear-gradient(120deg,#22e1ff,#6fa4ff);color:#07102a;font:inherit;font-weight:650;cursor:pointer;box-shadow:0 8px 26px #22e1ff52}button:hover{filter:brightness(1.1)}button:active{transform:scale(.97)}
p{color:#a3b1d2;font-size:14px}#m{min-height:1.4em;color:#ffc24b}input::placeholder{font-size:15px;letter-spacing:normal}</style></head><body><div class="c">
<h2>🔒 Candado de Jarvis</h2><p>{{ msg }}</p>
<form id="f">{% if modo == "nuevo" and tiene %}<input id="old" type="password" inputmode="numeric" placeholder="PIN actual" autocomplete="off">{% endif %}
<input id="pin" type="password" inputmode="numeric" placeholder="{{ 'PIN nuevo (4 a 8 números)' if modo == 'nuevo' else 'PIN' }}" autocomplete="off" autofocus>
{% if modo == "nuevo" %}<input id="pin2" type="password" inputmode="numeric" placeholder="Repite el PIN nuevo" autocomplete="off">{% endif %}
<button>{{ 'Guardar el PIN' if modo == 'nuevo' else 'Desbloquear' }}</button></form><div id="m"></div>
<script>document.getElementById("f").onsubmit=async(e)=>{e.preventDefault();const g=(i)=>{const x=document.getElementById(i);return x?x.value:""};
const r=await(await fetch("/candado/{{ 'pin' if modo == 'nuevo' else 'abrir' }}",{method:"POST",headers:{"Content-Type":"application/json"},
body:JSON.stringify({pin:g("pin"),pin2:g("pin2"),old:g("old")})})).json();document.getElementById("m").textContent=r.msg;
if(r.ok){setTimeout(()=>{ {% if siguiente %}location.href={{ siguiente|tojson }}{% else %}window.close(){% endif %} },700)}};</script>
</div></body></html>"""


@J.app.route("/candado")
def lk_page():
    from flask import abort, render_template_string, request
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)
    if request.args.get("nuevo") or not J.settings.get("lock_pin_hash"):
        return render_template_string(_LK_PAGE, modo="nuevo", siguiente="", tiene=bool(J.settings.get("lock_pin_hash")),
                                      msg=("Escribe tu PIN actual y el nuevo." if J.settings.get("lock_pin_hash") else
                                           "Crea el PIN de Jarvis: lo pido para lo privado cuando Jarvis está bloqueado."))
    return render_template_string(_LK_PAGE, modo="abrir", siguiente="", msg="Escribe tu PIN para desbloquear Jarvis.")


@J.app.route("/candado/<accion>", methods=["POST"])
def lk_api(accion):
    from flask import abort, jsonify, request
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)
    d = request.get_json(silent=True) or {}
    if accion == "abrir":
        ok, msg = lk_try(str(d.get("pin") or ""))
        return jsonify({"ok": ok, "msg": msg})
    if accion == "pin":
        if J.settings.get("lock_pin_hash"):
            ok, msg = lk_try(str(d.get("old") or ""))
            if not ok:
                return jsonify({"ok": False, "msg": "El PIN actual no coincide. " + msg})
        pin, pin2 = str(d.get("pin") or ""), str(d.get("pin2") or "")
        if not LK.valid_pin(pin):
            return jsonify({"ok": False, "msg": "El PIN debe tener de 4 a 8 números."})
        if pin != pin2:
            return jsonify({"ok": False, "msg": "Los dos PIN no coinciden."})
        J.settings["lock_pin_hash"] = LK.make_hash(pin)
        try:
            J.save_settings_file()
        except OSError:
            pass
        return jsonify({"ok": True, "msg": "PIN guardado. Di «bloquea Jarvis» para usarlo."})
    abort(404)


# ============================================================================ 2. PANELES FIJOS
def pn_list():
    v = J.settings.get("panels")
    return [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []


def pn_save(panels):
    J.settings["panels"] = panels[-PN.MAX_PANELS:]
    try:
        J.save_settings_file()
    except OSError:
        pass


def pn_open(p):
    url = J.URL + f"/panel/{p['id']}"
    if J.webview is not None and J.hud.get("window") is not None:
        try:
            J.webview.create_window(f"Jarvis · {p['nombre']}", url, width=340, height=120 + 92 * len(p["bloques"]),
                                    min_size=(260, 160), on_top=True, background_color="#0e1116")
            return
        except Exception as e:
            J.note_error("PANEL", e)
    import webbrowser
    webbrowser.open(url)


def _pn_cached(key, secs, fn):
    hit = pn79["cache"].get(key)
    if hit and time.time() - hit[0] < secs:
        return hit[1]
    try:
        val = fn()
    except Exception as e:
        val = f"(no disponible: {str(e)[:60]})"
    pn79["cache"][key] = (time.time(), val)
    return val


def pn_block(kind, p, now=None):
    """(título, líneas) de un bloque."""
    now = now or datetime.datetime.now()
    icon, title, _ = PN.BLOCKS[kind]
    lines = []
    if kind == "reloj":
        lines = [now.strftime("%H:%M"), J.fecha_hablada(now.date())]
    elif kind in ("clase", "horario"):
        if horario._off(now.date()):
            lines = ["Sin clases (vacaciones o festivo)."]
        else:
            cur = horario.now_class(now)
            todays = sorted((c for c in horario.items if c.get("dia") == now.weekday()), key=lambda c: c.get("inicio", ""))
            nxt = next((c for c in todays if c.get("inicio", "") > now.strftime("%H:%M")), None)
            if kind == "horario":
                lines = [("▶ " if cur is c else "") + f"{c.get('inicio')}–{c.get('fin')} {c.get('curso', '')} {c.get('materia', '')}".strip()
                         for c in todays] or ["Hoy no tienes clases en el horario."]
            else:
                lines = ([f"Ahora: {cur.get('curso', '')} {cur.get('materia', '')} (hasta {cur.get('fin')})"] if cur else ["Ahora: libre"]) + \
                        ([f"Sigue: {nxt.get('inicio')} {nxt.get('curso', '')} {nxt.get('materia', '')}"] if nxt else [])
    elif kind == "agenda":
        evs = []
        for e in (getattr(J.calendario, "cache", {}) or {}).get("events") or []:
            d = str(e.get("inicio", ""))[:10]
            if d in (now.date().isoformat(), (now.date() + datetime.timedelta(days=1)).isoformat()):
                when = "Hoy" if d == now.date().isoformat() else "Mañana"
                evs.append(f"{when} {'' if e.get('todo_el_dia') else str(e.get('inicio', ''))[11:16]} {e.get('titulo', '')}".replace("  ", " "))
        lines = evs[:6] or ["Nada en el calendario para hoy y mañana."]
    elif kind == "pendientes":
        items = [x for x in tareas.tasks if x.get("activa", True)][:6]
        lines = [f"{tareas.when_text(x.get('cuando', ''))}: {x.get('orden', '')[:50]}" for x in items] or ["No hay tareas programadas."]
    elif kind == "clima":
        lines = [_pn_cached("clima", 1800, lambda: J.weather_text())[:160]]
    elif kind == "festivo":
        nxt = festivos.next_holidays(now.date(), 1)
        lines = [f"{n}: {festivos.spoken(d, now.date())}" for d, n in nxt] or ["—"]
    elif kind == "cuenta":
        target = p.get("cuenta") or "las vacaciones"
        d = festivos.parse_date(target, now.date())
        if not d and re.search(r"vacacion|receso", PN.norm(target)):
            cands = []
            for e in festivos.data.get("eventos", []):          # tu calendario escolar
                if re.search(r"vacacion|receso", PN.norm(e.get("titulo", ""))):
                    try:
                        cands.append(datetime.date.fromisoformat(e["desde"]))
                    except (KeyError, ValueError):
                        pass
            try:
                import calendario_cali
                cands += [a for title, a, _b in calendario_cali.events(now.year) + calendario_cali.events(now.year + 1)
                          if re.search(r"vacacion|receso", PN.norm(title))]
            except Exception:
                pass
            cands = sorted(x for x in cands if x >= now.date())
            d = cands[0] if cands else None
        lines = [f"Faltan {(d - now.date()).days} días para {target}." if d else f"No sé la fecha de {target}: di «cuenta regresiva para el 15 de diciembre»."]
    return f"{icon} {title}", lines


@J.app.route("/panel/<pid>")
def pn_page(pid):
    from flask import abort, render_template_string, request
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)
    p = next((x for x in pn_list() if x["id"] == pid), None)
    if not p:
        abort(404)
    return render_template_string(_PN_PAGE, p=p)


@J.app.route("/panel/<pid>/datos")
def pn_data(pid):
    from flask import abort, jsonify, request
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)
    p = next((x for x in pn_list() if x["id"] == pid), None)
    if not p:
        abort(404)
    return jsonify({"bloques": [dict(zip(("titulo", "lineas"), pn_block(k, p))) for k in p["bloques"]]})


_PN_PAGE = """<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>{{ p.nombre }}</title>
<style>body{margin:0;background:#0e1116;color:#e6ebf2;font:14px/1.4 system-ui;padding:10px}h1{font-size:15px;margin:0 0 8px}
.b{background:#161b23;border:1px solid #263040;border-radius:12px;padding:8px 10px;margin-bottom:8px}.b b{display:block;font-size:13px;color:#4fc3f7;margin-bottom:3px}
.l{white-space:pre-wrap}</style></head><body><h1>{{ p.nombre }}</h1><div id="x">Cargando…</div>
<script>const esc=(s)=>String(s).replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));
async function go(){try{const d=await(await fetch("/panel/{{ p.id }}/datos")).json();
document.getElementById("x").innerHTML=d.bloques.map(b=>`<div class="b"><b>${esc(b.titulo)}</b>${b.lineas.map(l=>`<div class="l">${esc(l)}</div>`).join("")}</div>`).join("")}catch(e){}}
go();setInterval(go,30000);</script></body></html>"""


_PN_MAKE = re.compile(r"^(?:jarvis\s+)?(?:hazme|haz|crea|creame|arma|armame|pon|ponme|quiero)\s+(?:un|una)\s+(?:panel|ventanita|widget|recuadro)\s+"
                      r"(?:fijo\s+)?(?:con|que (?:muestre|tenga|diga))\s+(.{3,240})$")
_PN_OPEN = re.compile(r"^(?:jarvis\s+)?(?:abre|abreme|muestra|muestrame|pon)\s+(?:mi|el|los|mis)\s+(?:panel|paneles)(?:\s+(.{2,40}))?$")
_PN_LIST = re.compile(r"\bque paneles tengo\b|\bmis paneles\b")
_PN_DEL = re.compile(r"^(?:jarvis\s+)?(?:borra|quita|elimina)\s+(?:el|mi)\s+panel(?:\s+(.{2,40}))?$")


def salon79_panels(text, t):
    m = _PN_MAKE.match(t)
    if m:
        blocks = PN.parse_blocks(m.group(1))
        if not blocks:
            J.reply("¿Qué quieres ver en el panel? Puedo poner: " + ", ".join(v[1].lower() for v in PN.BLOCKS.values()) + ".", "PANEL")
            return True
        p = {"id": uuid.uuid4().hex[:8], "nombre": PN.name_from(m.group(1), blocks), "bloques": blocks}
        if "cuenta" in blocks:
            p["cuenta"] = PN.countdown_target(m.group(1))
        pn_save(pn_list() + [p])
        J.pn_open(p)
        J.reply(f"Listo tu panel «{p['nombre']}» con: " + ", ".join(PN.BLOCKS[b][1].lower() for b in blocks) +
                ". Se actualiza solo; muévelo a donde quieras. «Abre mi panel» lo vuelve a abrir.", "PANEL")
        return True
    if _PN_LIST.search(t):
        ps = pn_list()
        J.reply(("Tienes " + ", ".join(f"«{p['nombre']}»" for p in ps) + ".") if ps else
                "No tienes paneles. Di, por ejemplo, «hazme un panel con mi horario de hoy y el clima».", "PANEL")
        return True
    m = _PN_OPEN.match(t)
    if m:
        ps = pn_list()
        want = PN.norm(m.group(1) or "")
        p = next((x for x in ps if want and (want in PN.norm(x["nombre"]) or PN.norm(x["nombre"]) in want)), None)
        if want and not p:
            return False                               # «abre el panel de salud / en el navegador» es otra cosa
        if not want and not re.match(r"^(?:jarvis\s+)?\S+\s+mis?\s", t):
            return False                               # 12.82: «muestra el panel» es el panel de Jarvis, no uno fijo
        if not ps:
            J.reply("Todavía no tienes paneles. Di «hazme un panel con mi horario de hoy, el clima y los pendientes».", "PANEL")
            return True
        p = p or ps[-1]
        J.pn_open(p)
        J.reply(f"Te abro «{p['nombre']}».", "PANEL")
        return True
    m = _PN_DEL.match(t)
    if m:
        ps = pn_list()
        want = PN.norm(m.group(1) or "")
        p = next((x for x in ps if want and want in PN.norm(x["nombre"])), ps[-1] if ps and not want else None)
        if not p:
            J.reply("No encontré ese panel.", "PANEL")
            return True
        pn_save([x for x in ps if x["id"] != p["id"]])
        J.reply(f"Borré el panel «{p['nombre']}». Si está abierto, ciérralo con la X.", "PANEL")
        return True
    return False


# ============================================================================ 3. FOTOS DE REFERENCIA
def _rf_dir():
    return os.path.join(J.CONFIG_DIR, "referencias")


def rf_list():
    v = J.settings.get("image_refs")
    return [x for x in v if isinstance(x, dict) and x.get("ruta") and x.get("nombre")] if isinstance(v, list) else []


def _mx_lists():
    v = J.settings.get("music_lists")
    return {k: x for k, x in v.items() if isinstance(x, dict)} if isinstance(v, dict) else {}


def rf_add(it, name):
    name = re.sub(r"\s+", " ", str(name or "")).strip(" .,«»\"'")[:50]
    if len(name) < 2:
        return False, "¿Cómo la llamo? Por ejemplo: «guarda esta foto como el logo del colegio»."
    if it.get("tipo") != "imagen":
        return False, "Eso no es una foto. Sube una imagen (PNG o JPG)."
    os.makedirs(_rf_dir(), exist_ok=True)
    ext = os.path.splitext(it["ruta"])[1].lower() or ".png"
    dst = os.path.join(_rf_dir(), uuid.uuid4().hex[:10] + ext)
    shutil.copyfile(it["ruta"], dst)
    refs = [r for r in rf_list() if PN.norm(r["nombre"]) != PN.norm(name)]
    refs.append({"nombre": name, "ruta": dst, "fecha": datetime.date.today().isoformat()})
    J.settings["image_refs"] = refs[-30:]
    try:
        J.save_settings_file()
    except OSError:
        pass
    return True, (f"Guardé la foto como «{name}». Úsala en las imágenes: por ejemplo, «haz un afiche con {name}». "
                  "Es para objetos, mascotas, logos o lugares: no guardes fotos de estudiantes.")


def rf_find(text):
    """La foto de referencia que menciona el pedido («con el logo del colegio», «@logo»), o None."""
    t = PN.norm(text)
    best = None
    for r in rf_list():
        n = PN.norm(r["nombre"])
        core = re.sub(r"^(?:el|la|los|las|mi|mis|nuestro|nuestra)\s+", "", n)
        if (n and n in t) or (core and re.search(r"(?:^|\s)@?" + re.escape(core) + r"(?:\s|$)", t)):
            if os.path.exists(r["ruta"]) and (not best or len(n) > len(PN.norm(best["nombre"]))):
                best = r
    return best


_RF_SAVE = re.compile(r"^(?:jarvis\s+)?(?:guarda|guardame|recuerda|memoriza)\s+(?:esta|esa|la)\s+(?:foto|imagen)\s+(?:como|con el nombre(?: de)?)\s+(.{2,60})$")
_RF_LIST = re.compile(r"\bque fotos de referencia tengo\b|\bmis fotos de referencia\b")
_RF_DEL = re.compile(r"^(?:jarvis\s+)?(?:borra|quita|olvida|elimina)\s+la\s+foto\s+de(?:\s+referencia)?\s+(?:de\s+)?(.{2,60})$")


def salon79_refs(text, t):
    m = _RF_SAVE.match(t)
    if m:
        its = [x for x in adjuntos.recent(3600) if x["tipo"] == "imagen"]
        if not its:
            J.reply("Primero sube la foto (con el clip o arrastrándola) y luego dime «guarda esta foto como …».", "IMAGEN")
            return True
        orig = re.search(r"(?:como|nombre(?: de)?)\s+(.+)$", text.strip(), re.I)
        ok, msg = J.rf_add(its[-1], (orig.group(1) if orig else m.group(1)).strip(" .!?¿¡"))
        J.reply(msg, "IMAGEN")
        return True
    if _RF_LIST.search(t):
        rs = rf_list()
        J.reply(("Tus fotos de referencia: " + ", ".join(f"«{r['nombre']}»" for r in rs) + ".") if rs else
                "No tienes fotos de referencia. Sube una y di «guarda esta foto como el logo del colegio».", "IMAGEN")
        return True
    m = _RF_DEL.match(t)
    if m:
        want = PN.norm(m.group(1))
        r = next((x for x in rf_list() if want in PN.norm(x["nombre"]) or PN.norm(x["nombre"]) in want), None)
        if not r:
            J.reply("No tengo una foto de referencia con ese nombre.", "IMAGEN")
            return True
        J.settings["image_refs"] = [x for x in rf_list() if x is not r and x["ruta"] != r["ruta"]]
        try:
            os.remove(r["ruta"])
        except OSError:
            pass
        try:
            J.save_settings_file()
        except OSError:
            pass
        J.reply(f"Borré la foto de referencia «{r['nombre']}».", "IMAGEN")
        return True
    return False


# ============================================================================ 4. LISTAS DE MÚSICA
def mx_build(desc):
    """Pide las canciones a la IA y busca cada una en YouTube. → dict con nombre, canciones, ids, url."""
    school = J.current_mode() != "general"
    d = MX.validate(J._extract_json(J.ai_chat([{"role": "user", "content": MX.prompt(desc, school)}], json_mode=True, max_tokens=1500)))
    ids, songs = [], []
    lock = threading.Lock()

    def find(s):
        try:
            vid, _title = J.video_find(MX.query(s))
        except Exception:
            vid = ""
        if vid:
            with lock:
                ids.append((d["canciones"].index(s), vid))
                songs.append(s)
    th = [threading.Thread(target=find, args=(s,), daemon=True) for s in d["canciones"]]
    for x in th:
        x.start()
    for x in th:
        x.join(15)
    ids = [v for _, v in sorted(ids)]
    if not ids:
        raise ValueError("no encontré esas canciones en YouTube")
    return {"nombre": d["nombre"], "canciones": d["canciones"], "ids": ids, "url": MX.watch_url(ids), "pedido": desc}


def mx_play(m):
    import webbrowser
    webbrowser.open(m["url"])
    mx79["last"] = m


_MX_MAKE = re.compile(r"^(?:jarvis\s+)?(?:ponme|pon|ponnos|arma(?:me)?|hazme|crea(?:me)?|quiero)\s+(?:una\s+)?"
                      r"(?:lista de\s+(?:musica|canciones)\s+(?:para|de|que|como|tipo|estilo|con)|(?:musica|canciones)\s+para)\s+(.{4,200})$")
# («pon música de Shakira» sigue siendo poner a Shakira; esto es para «música PARA …» o «una lista de música …»)
_MX_SAVE = re.compile(r"^(?:jarvis\s+)?guarda\s+(?:esta|esa|la)\s+lista(?:\s+de musica)?\s+como\s+(.{2,40})$")
_MX_PLAY = re.compile(r"^(?:jarvis\s+)?(?:pon|ponme|reproduce)\s+(?:la|mi)\s+lista\s+(?:de musica\s+)?(.{2,40})$")
_MX_LIST = re.compile(r"\bque listas de (?:musica|canciones) tengo\b|\bmis listas de musica\b")


def salon79_music(text, t):
    m = _MX_MAKE.match(t)
    if m and not re.search(r"\b(?:en spotify|en youtube)\b", t):
        desc = re.sub(r"^.*?\b(?:musica|música|canciones)\s+(?:para|de|que|como|tipo|estilo|con)\s+", "", text.strip(), count=1, flags=re.I)
        desc = desc if desc != text.strip() else m.group(1)
        J.reply("Armo la lista y la pongo en YouTube…", "MÚSICA")

        def work():
            try:
                mx = J.mx_build(desc)
                J.mx_play(mx)
                msg = (f"Sonando «{mx['nombre']}»: {len(mx['ids'])} canciones, empezando por {mx['canciones'][0]['titulo']}. "
                       "Para guardarla di «guarda esta lista como …».")
            except J.AIError as e:
                msg = J.ai_error_reply(e)
            except Exception as e:
                msg = f"No pude armar la lista: {str(e)[:120]}"
            J.notify(msg, "MÚSICA")
        J.start_job("Armando la lista de música", work, "musica")
        return True
    m = _MX_SAVE.match(t)
    if m:
        if not mx79["last"]:
            J.reply("Primero pídeme una lista, por ejemplo «ponme música para concentrarse».", "MÚSICA")
            return True
        lists = {k: v for k, v in _mx_lists().items()}
        orig = re.search(r"\bcomo\s+(.+)$", text.strip(), re.I)
        name = (orig.group(1) if orig else m.group(1)).strip(" .!?¿¡«»\"'")[:40]
        lists[name] = {k: mx79["last"][k] for k in ("nombre", "ids", "url", "pedido")}
        J.settings["music_lists"] = dict(list(lists.items())[-20:])
        try:
            J.save_settings_file()
        except OSError:
            pass
        J.reply(f"Guardé la lista como «{name}». Para ponerla otro día: «pon la lista {name}».", "MÚSICA")
        return True
    m = _MX_PLAY.match(t)
    if m:
        lists = _mx_lists()
        want = m.group(1).strip()
        k = next((k for k in lists if PN.norm(k) == PN.norm(want)), None) or next((k for k in lists if PN.norm(want) in PN.norm(k)), None)
        if not k:
            return False
        J.mx_play(lists[k])
        J.reply(f"Pongo tu lista «{k}».", "MÚSICA")
        return True
    if _MX_LIST.search(t):
        lists = _mx_lists()
        J.reply(("Tus listas: " + ", ".join(f"«{k}»" for k in lists) + ".") if lists else
                "No tienes listas guardadas. Pide una («ponme música para trabajar concentrados») y di «guarda esta lista como …».", "MÚSICA")
        return True
    return False


# ============================================================================ POR VOZ
_LK_ON = re.compile(r"^(?:jarvis\s+)?(?:bloquea(?:te)?|ponle (?:el )?candado(?: a)?|activa el candado(?: de)?|cierra con (?:pin|candado))(?:\s+(?:a\s+)?jarvis)?$|^(?:jarvis\s+)?modo salon$")
_LK_OFF = re.compile(r"^(?:jarvis\s+)?(?:desbloquea(?:te)?|quita(?:le)? el candado(?: a)?|abre el candado(?: de)?)(?:\s+(?:a\s+)?jarvis)?$")
_LK_PIN = re.compile(r"\b(?:ponle|pon|crea|cambia|configura|cambiale)\s+(?:un|el|mi)?\s*(?:pin|clave del candado)(?:\s+(?:a|de)\s+jarvis)?\b")


def salon79_voice(text, t):
    if _LK_PIN.search(t):
        J.open_window("/candado?nuevo=1", "PIN de Jarvis")
        J.reply("Te abrí la ventana para el PIN: escríbelo ahí, no lo digas en voz alta.", "CANDADO")
        return True
    if _LK_ON.match(t):
        if not J.settings.get("lock_pin_hash"):
            J.open_window("/candado?nuevo=1", "PIN de Jarvis")
            J.reply("Primero crea tu PIN en la ventana que abrí (4 a 8 números). Luego di «bloquea Jarvis».", "CANDADO")
            return True
        lk_set(True, "por voz")
        J.reply("Jarvis bloqueado: lo privado (notas, observador, correo, mensajes, Ajustes…) pide tu PIN. Lo de la clase sigue igual.", "CANDADO")
        return True
    if _LK_OFF.match(t):
        if not lk_locked():
            J.reply("Jarvis no está bloqueado.", "CANDADO")
            return True
        J.open_window("/candado", "Desbloquear Jarvis")
        J.reply("Escribe tu PIN en la ventana que abrí.", "CANDADO")
        return True
    if lk_gate(text, t):
        return True
    return salon79_panels(text, t) or salon79_refs(text, t) or salon79_music(text, t)


__all__ = ["lk79", "mx79", "pn79", "lk_api", "lk_auto", "lk_before", "lk_gate", "lk_locked", "lk_page", "lk_set", "lk_try",
           "mx_build", "mx_play", "pn_block", "pn_data", "pn_list", "pn_open", "pn_page", "pn_save", "rf_add", "rf_find", "rf_list",
           "salon79_voice", "_LK_OFF", "_LK_ON", "_LK_PIN", "_MX_MAKE", "_PN_MAKE", "_RF_SAVE"]
