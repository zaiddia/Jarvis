"""12.76: confianza. El escudo contra instrucciones escondidas, el registro de lo que se manda a internet y las fuentes
a la vista.

  · Escudo: lo que Jarvis lee de afuera (páginas, correos, archivos subidos, conectores) se revisa. Si trae órdenes
    escondidas para la IA, te avisa, no las sigue, y las acciones que salen del equipo te las pregunta antes.
  · «¿Qué envié a internet hoy?» · «abre el registro de envíos»: a qué servicio, cuándo, cuánto texto y si se quitaron
    nombres de estudiantes. Nunca el contenido.
  · Cuando responde con lo que buscó en internet, el HUD muestra de qué páginas lo sacó.
La lógica pura está en escudo.py y envios.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import json
import os
import re
import threading
import time

import envios as EV
import escudo as ES
from nucleo import J

esc76 = {"warned": {}}
env76 = {"today": [], "day": "", "lock": threading.Lock()}


# ============================================================================ EL ESCUDO
_ESC_WEAK = {"habla de las instrucciones internas", "trae marcas de instrucciones de IA", "intenta cambiar quién es el asistente"}


def esc_scan(text, source="un texto de afuera", strong=False):
    """Revisa un texto de afuera. Marca este hilo («vio contenido de afuera») y, si trae órdenes escondidas, avisa.
    strong=True (páginas web): solo lo claramente malicioso (un artículo sobre IA habla de «system prompt» sin mala fe)."""
    J._tl.esc_seen = True
    found = ES.detect(text)
    if strong:
        found = [f for f in found if f[0] not in _ESC_WEAK]
    if not found:
        return []
    J._tl.esc_risk = source
    k = f"{source}|{found[0][0]}"
    now = time.time()
    if now - esc76["warned"].get(k, 0) > 600:
        esc76["warned"][k] = now
        J.log_terminal(f"Escudo: {source} — {found[0][0]}: «{found[0][1]}»", "ESCUDO")
        J.notify(ES.warn_text(source, found), "ESCUDO")
    return found


def esc_page(raw, url=""):
    """Una página de internet: el texto visible y el escondido (letra blanca, tamaño 0…). Devuelve la página igual."""
    raw = raw if isinstance(raw, str) else str(raw or "")
    host = EV.host_of(url) or "de internet"
    visible = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>|<[^>]+>", " ", raw[:1500000])
    found = J.esc_scan(visible, f"la página {host}", strong=True)
    if not found:
        hidden = ES.hidden_text(raw)
        if hidden:
            J.esc_scan(hidden[0], f"la página {host} (en texto escondido)", strong=True)
    return raw


def esc_reset():
    J._tl.esc_seen = False
    J._tl.esc_risk = ""


def esc_messages(messages):
    """Si en esta orden se leyó algo de afuera, la IA recibe la regla del escudo."""
    if not getattr(J._tl, "esc_seen", False) or not messages:
        return messages
    out = [dict(m) for m in messages]
    if out[0].get("role") == "system" and isinstance(out[0].get("content"), str):
        if ES.RULE not in out[0]["content"]:
            out[0]["content"] += ES.RULE
    else:
        out.insert(0, {"role": "system", "content": ES.RULE.strip()})
    return out


def esc_gate(name, args, confirmed=False):
    """True si la acción se detuvo para pedirte aprobación (la orden pudo venir de un texto con instrucciones escondidas)."""
    risk = getattr(J._tl, "esc_risk", "")
    if confirmed or not risk or name not in ES.GATED:
        return False
    J.pending.update(skill=name, args=args, expires=time.time() + 40)
    J.reply(f"Antes de hacerlo te pregunto: en esta orden leí {risk}, que traía instrucciones escondidas para la IA. "
            f"¿De verdad quieres que haga «{name.replace('_', ' ')}» {json.dumps(args or {}, ensure_ascii=False)[:120]}? "
            "Di «confirmar» o «cancelar».", "ESCUDO")
    return True


# ============================================================================ LO QUE SE MANDA A INTERNET
def _env_dir():
    return os.path.join(J.CONFIG_DIR, "envios")


def env_note(method, url, payload=None):
    """Anota un envío a un servicio de internet (solo los datos del envío, nunca el contenido)."""
    host = EV.host_of(url)
    if not host or EV.is_local(host):
        return
    try:
        body = json.dumps(payload, ensure_ascii=False) if payload is not None else ""
    except (TypeError, ValueError):
        body = ""
    img = bool(re.search(r'"(?:inline_data|image_url|b64_json|images?)"|data:image/', body[:200000]))
    chars = len(re.sub(r'"[A-Za-z0-9+/=]{2000,}"', '""', body))     # sin contar las imágenes en base64
    now = datetime.datetime.now()
    rec = {"t": now.isoformat(timespec="seconds"), "servicio": EV.service_of(host), "host": host, "metodo": method,
           "para": EV.purpose_of(url), "chars": chars, "imagen": img, "nombres": bool(getattr(J._tl, "c73_names", False))}
    with env76["lock"]:
        day = now.date().isoformat()
        if env76["day"] != day:
            env76.update(day=day, today=[])
            J.env_cleanup()                            # se guardan los últimos 3 meses
        env76["today"].append(rec)
        del env76["today"][:-3000]
        try:
            os.makedirs(_env_dir(), exist_ok=True)
            with open(os.path.join(_env_dir(), f"{now:%Y-%m}.jsonl"), "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        except OSError:
            pass


def env_records(days=7):
    """Los envíos de los últimos días (del archivo del mes y del anterior)."""
    since = (datetime.date.today() - datetime.timedelta(days=days - 1)).isoformat()
    out = []
    today = datetime.date.today()
    first = today.replace(day=1)
    for d in (first - datetime.timedelta(days=1), today):
        p = os.path.join(_env_dir(), f"{d:%Y-%m}.jsonl")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                for ln in f:
                    try:
                        r = json.loads(ln)
                    except ValueError:
                        continue
                    if str(r.get("t", "")) >= since:
                        out.append(r)
    return out


def env_cleanup(keep_months=3):
    try:
        files = sorted(f for f in os.listdir(_env_dir()) if f.endswith(".jsonl"))
    except OSError:
        return
    for f in files[:-keep_months]:
        try:
            os.remove(os.path.join(_env_dir(), f))
        except OSError:
            pass


@J.app.route("/envios")
def env_page():
    from flask import abort, render_template, request
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)
    rs = list(reversed(env_records(7)))
    by = {}
    for r in rs:
        by.setdefault(r["servicio"], [0, 0])
        by[r["servicio"]][0] += 1
        by[r["servicio"]][1] += int(r.get("chars") or 0)
    return render_template("envios76.html", rows=rs[:800], total=len(rs), by=sorted(by.items(), key=lambda kv: -kv[1][0]),
                           hoy=EV.summary(rs))


_ENV_ASK = re.compile(r"\bque (?:(?:he|has) )?(?:envie|enviaste|enviado|mande|mandaste|mandado|subi|subiste|subido|compartiste|compartido)"
                      r"(?: tu| yo)? a internet\b|\bque (?:datos|informacion) (?:salieron|salio|mandaste|enviaste) (?:a internet|de mi (?:pc|equipo|computador))\b")
_ENV_OPEN = re.compile(r"\b(?:abre|muestrame|ensename)\s+(?:el\s+)?(?:registro|historial|panel)\s+de\s+(?:envios|lo que (?:envias|mandas|enviaste|mandaste))\b")


def seguro76_voice(text, t):
    if _ENV_OPEN.search(t):
        J.open_window("/envios", "Lo que Jarvis envió a internet")
        J.reply("Te abro el registro de envíos: a qué servicio, cuándo y cuánto texto. Nunca guardo el contenido.", "CONFIANZA")
        return True
    if _ENV_ASK.search(t):
        with env76["lock"]:
            today = list(env76["today"]) if env76["day"] == datetime.date.today().isoformat() else []
        J.reply(EV.summary(today or env_records(1)), "CONFIANZA")
        return True
    return False


# ============================================================================ FUENTES A LA VISTA
def show_sources(fuentes):
    if not fuentes:
        return
    body = "\n".join(f"• {s['titulo'][:60]} — {s['fuente']}" for s in fuentes[:4])
    J.card("fuentes", "De dónde lo saqué", body, icon="🔗", secs=30)


__all__ = ["esc76", "env76", "esc_gate", "esc_messages", "esc_reset", "esc_scan", "env_cleanup", "env_note", "env_page",
           "env_records", "esc_page", "seguro76_voice", "show_sources", "_ENV_ASK", "_ENV_OPEN"]
