"""12.156: entrar al pódcast: el estudiante lo pausa en el celular, escribe una pregunta y Laura y Mateo le responden con su voz.

Las preguntas se guardan sin nombre, para que sepas qué no quedó claro: «¿qué preguntaron en el pódcast?». «Cierra las preguntas del
pódcast» las apaga. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import os
import re
import secrets
import threading
import time
import unicodedata

import aula
import confianza
import guiaviva
from nucleo import J

pc156 = {"cola": threading.BoundedSemaphore(2), "ip": {}, "lock": threading.Lock()}
MAX_GUARDA156 = 200


def _n156(t):
    t = "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", t)).strip()


def _carpeta156():
    d = os.path.join(J.CONFIG_DIR, "podcast_respuestas")
    os.makedirs(d, exist_ok=True)
    return d


def pc156_prompt(p, pregunta, parte):
    """parte: por dónde iba (0 a 1)."""
    ls = p["guion"]["lineas"]
    i = int(max(0.0, min(1.0, parte)) * max(0, len(ls) - 1))
    g = aula.grade_of(p["curso"]) if p.get("curso") else None
    cerca = "\n".join(f"{x['quien']}: {x['texto']}" for x in ls[max(0, i - 6):i + 3])
    todo = "\n".join(f"{x['quien']}: {x['texto']}" for x in ls)[:6000]
    return (f"Laura y Mateo presentan un pódcast de repaso sobre «{p['tema']}» para estudiantes de {f'grado {g}' if g else 'colegio'} en Colombia. Un estudiante lo pausó y les pregunta algo. "
            f"Este es el guion:\n{todo}\n\nIba por aquí:\n{cerca}\n\nLa pregunta del estudiante:\n" + confianza.wrap(pregunta[:400], "PREGUNTA") + confianza.RULE +
            "\nRespondan los dos, conversando, en 2 a 4 líneas cortas y fáciles de oír, sin símbolos raros. Si es sobre un ejercicio, den una pista y el paso siguiente, no solo el resultado. "
            "Si no tiene que ver con el tema o no es apropiada para el colegio, díganlo con amabilidad y vuelvan al tema. Si cuenta que está en peligro o muy mal, "
            'díganle que hable ya con un adulto de confianza o con su profe. No pidan datos personales. Responde SOLO JSON: {"lineas": [{"quien": "Laura"|"Mateo", "texto": str}], "del_tema": true|false}')


def pc156_limpia(d):
    out = []
    for x in (d.get("lineas") or [])[:5] if isinstance(d, dict) else []:
        t = re.sub(r"[*_#`]", "", str((x or {}).get("texto") or "")).strip()[:420] if isinstance(x, dict) else ""
        if t:
            out.append({"quien": "Mateo" if str(x.get("quien", "")).lower().startswith("m") else "Laura", "texto": t})
    if not out:
        raise ValueError("no hubo respuesta")
    return out


def _permite156(ip):
    """Seis preguntas cada diez minutos por celular."""
    now = time.time()
    with pc156["lock"]:
        v = [t for t in pc156["ip"].get(ip, []) if now - t < 600]
        if len(v) >= 6:
            pc156["ip"][ip] = v
            return False
        pc156["ip"][ip] = v + [now]
        if len(pc156["ip"]) > 500:
            pc156["ip"] = {k: x for k, x in pc156["ip"].items() if x and now - x[-1] < 600}
    return True


@J.mobile_app.route("/a/<code>/pregunta", methods=["POST"])
def podcast156_pregunta(code):
    from flask import abort, request
    p = guiaviva.data["podcasts"].get(str(code))
    if not p:
        abort(404)
    if not J.settings.get("podcast_ask", True):
        return {"ok": False, "msg": "Tu profe cerró las preguntas por ahora."}
    d = request.get_json(silent=True) or {}
    q = re.sub(r"\s+", " ", str(d.get("texto") or "")).strip()[:300]
    if len(q) < 4:
        return {"ok": False, "msg": "Escribe tu pregunta un poco más larga."}
    if not _permite156(request.remote_addr or ""):
        return {"ok": False, "msg": "Ya hiciste varias preguntas seguidas. Sigue escuchando y vuelve a preguntar en unos minutos."}
    try:
        parte = float(d.get("parte") or 0)
    except (TypeError, ValueError):
        parte = 0.0
    L = p.setdefault("preguntas", [])
    ya = next((x for x in L if _n156(x["q"]) == _n156(q) and x.get("r")), None)
    if ya:                                              # la misma pregunta de otro compañero: la misma respuesta, al instante
        ya["n"] = ya.get("n", 1) + 1
        guiaviva.save()
        return {"ok": True, "lineas": ya["r"], "mp3": f"/a/{code}/r/{ya['id']}.mp3" if ya.get("mp3") else ""}
    x = {"id": secrets.token_hex(6), "q": q, "t": time.strftime("%Y-%m-%d %H:%M"), "n": 1}
    L.append(x)
    del L[:-MAX_GUARDA156]
    guiaviva.save()
    if not pc156["cola"].acquire(timeout=25):
        return {"ok": False, "msg": "Hay muchas preguntas a la vez. Anoté la tuya para tu profe; inténtalo de nuevo en un momento."}
    try:
        r = J._extract_json(J.practice_chat([{"role": "user", "content": pc156_prompt(p, q, parte)}], json_mode=True, max_tokens=700))
        x["r"] = pc156_limpia(r)
        x["tema"] = r.get("del_tema") is not False
        try:
            x["mp3"] = bool(J.synth_podcast({"lineas": x["r"]}, os.path.join(_carpeta156(), x["id"] + ".mp3")))
        except Exception as e:                          # noqa: BLE001  (sin voz: se lee)
            J.log_terminal(f"Pódcast: la respuesta va sin voz ({str(e)[:80]}).", "AVISO")
            x["mp3"] = False
    except Exception as e:                              # noqa: BLE001
        J.log_terminal(f"Pregunta del pódcast sin responder: {str(getattr(e, 'why', e))[:120]}", "AVISO")
        return {"ok": False, "msg": "Laura y Mateo no pudieron responder ahora. Tu pregunta quedó anotada para tu profe."}
    finally:
        pc156["cola"].release()
        guiaviva.save()
    return {"ok": True, "lineas": x["r"], "mp3": f"/a/{code}/r/{x['id']}.mp3" if x["mp3"] else ""}


@J.mobile_app.route("/a/<code>/r/<rid>.mp3", methods=["GET"])
def podcast156_mp3(code, rid):
    from flask import abort, send_file
    p = guiaviva.data["podcasts"].get(str(code)) or {}
    if not re.fullmatch(r"[0-9a-f]{12}", rid) or all(x["id"] != rid for x in p.get("preguntas") or []):
        abort(404)
    f = os.path.join(_carpeta156(), rid + ".mp3")
    if not os.path.exists(f):
        abort(404)
    return send_file(f, mimetype="audio/mpeg")


# ============================================================================ VOZ
_PC_ASK156 = re.compile(r"^(?:jarvis )?(?:que|cuales) (?:preguntas (?:hicieron|hay|dejaron)|preguntaron|han preguntado)(?: los estudiantes| mis estudiantes)? (?:en|sobre|del) (?:el |los )?podcasts?$|"
                        r"^(?:jarvis )?(?:muestrame |dime )?las preguntas del podcast$")
_PC_SET156 = re.compile(r"^(?:jarvis )?(abre|activa|permite|cierra|apaga|desactiva|quita) las preguntas (?:del|en el|de los) podcasts?$")


def podcast156_voice(text, t):
    n = _n156(text)
    m = _PC_SET156.match(n)
    if m:
        on = m.group(1) in ("abre", "activa", "permite")
        J.apply_settings({"podcast_ask": on})
        J.reply("Listo, los estudiantes pueden preguntarles a Laura y Mateo." if on else "Listo, cerré las preguntas del pódcast. Lo pueden seguir oyendo.", "PODCAST")
        return True
    if not _PC_ASK156.match(n):
        return False
    ps = [p for p in sorted(guiaviva.data["podcasts"].values(), key=lambda p: p["creado"]) if p.get("preguntas")]
    if not ps:
        J.reply("Todavía nadie ha preguntado en un pódcast. En la página del celular pueden pausarlo y escribir su duda.", "PODCAST")
        return True
    p = ps[-1]
    L = sorted(p["preguntas"], key=lambda x: (x.get("tema") is False, -x.get("n", 1)))
    tot = sum(x.get("n", 1) for x in L)
    J.reply(f"En «{p['titulo']}» hicieron {tot} pregunta{'s' if tot != 1 else ''}. " + " ".join(f"«{x['q']}»" + (f", {x['n']} veces" if x.get("n", 1) > 1 else "") + "." for x in L[:5]) +
            (f" Hay {len(L) - 5} más." if len(L) > 5 else ""), "PODCAST")
    return True


__all__ = ["pc156", "pc156_prompt", "pc156_limpia", "podcast156_pregunta", "podcast156_mp3", "podcast156_voice"]
