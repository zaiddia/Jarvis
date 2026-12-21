"""12.117: lo nuevo de los asistentes de 2026, a la manera de Jarvis.

1. Tarjetas visuales en las respuestas (como ChatGPT): clima, dólar, partidos de fútbol y rutas (tarjetas.py).
2. «… y me avisas» / «en segundo plano»: Jarvis lo hace aparte y usted le puede seguir pidiendo cosas; al terminar se
   lo dice, deja un aviso en la campana y el orbe destella.
5. Actuar sobre lo que está en pantalla, siempre con la orden completa: «agenda la fecha que está en mi pantalla»,
   «guarda en notas lo que tengo en pantalla». Mira la pantalla solo cuando usted se lo pide (y nunca ventanas privadas).
6. La casa con frases naturales (Home Assistant): «hace mucho calor», «voy a dormir», «está muy oscuro», «ya llegué».
"""
import concurrent.futures
import datetime
import json
import os
import re
import threading
import time

import casa
import divisas
import infodia
import notas
import planes as PL
import tarjetas as T
import visual
from nucleo import J

__all__ = ["wx117", "tj117_weather_block", "tj117_money_block", "tj117_sports_voice", "tj117_route_voice", "bg117_voice",
           "bg117_split", "sc117_voice", "ha117_voice", "asis117_voice"]

wx117 = {"d": None, "name": "", "day": 0, "t": 0.0}        # el último clima consultado (para su tarjeta)
_tj = {"hist": None, "hist_t": 0.0, "events": None, "events_t": 0.0, "lock": threading.Lock()}


def _block(card):
    v = visual.validate(card) if card else None
    return T.block(v) if v else ""


# ============================================================================ 1. TARJETAS
def tj117_weather_block(day=0):
    """La tarjeta del clima recién consultado ("" si no hay datos frescos)."""
    if not wx117["d"] or time.time() - wx117["t"] > 120 or wx117["day"] != day:
        return ""
    try:
        return _block(T.weather_card(wx117["d"], wx117["name"], infodia.WMO, day))
    except Exception as e:                                                      # noqa: BLE001 (sin tarjeta, igual responde)
        J.log_terminal(f"Tarjeta del clima: {e}", "AVISO")
        return ""


def tj117_money_block():
    """La tarjeta del dólar: TRM de hoy, frente a ayer, la tendencia de los últimos días y el euro."""
    try:
        trm, fx, _c = J.fx_rates()
        if not trm:
            return ""
        if time.time() - _tj["hist_t"] > 1800:
            try:
                _tj["hist"] = T.parse_trm_hist(json.loads(J._get_text(T.TRM_HIST_URL, timeout=6)))
            except Exception:                                                   # noqa: BLE001
                _tj["hist"] = None
            _tj["hist_t"] = time.time()
        return _block(T.money_card(trm[0], _tj["hist"], divisas.cop_per("EUR", trm[0], fx)))
    except Exception as e:                                                      # noqa: BLE001
        J.log_terminal(f"Tarjeta del dólar: {e}", "AVISO")
        return ""


def _sports_events():
    """Los partidos de esta semana y la próxima en las ligas que sigue Jarvis (en caché 3 minutos)."""
    with _tj["lock"]:
        if _tj["events"] is not None and time.time() - _tj["events_t"] < 180:
            return _tj["events"]

    def one(liga):
        try:
            return T.parse_events(json.loads(J._get_text(T.scoreboard_url(liga), timeout=6)))
        except Exception:                                                       # noqa: BLE001
            return []
    out = []
    with concurrent.futures.ThreadPoolExecutor(6) as ex:
        for evs in ex.map(one, T.LIGAS):
            out.extend(evs)
    with _tj["lock"]:
        _tj.update(events=out, events_t=time.time())
    return out


def tj117_sports_voice(text, t):
    """«¿Cómo quedó el América?», «¿cuándo juega Millonarios?», «resultado del partido de Colombia»."""
    team = T.sport_query(t)
    if not team:
        return False
    if J.is_offline():
        J.reply("Sin internet no puedo ver los partidos.", "FUTBOL")
        return True
    e = T.find_match(_sports_events(), team)
    if not e:
        J.reply(f"No encontré partidos de {team.title()} esta semana ni la próxima en las ligas que sigo.", "FUTBOL")
        return True
    J.reply(T.match_spoken(e) + _block(T.match_card(e)), "FUTBOL")
    return True


def tj117_route_voice(text, t):
    """«¿Cómo llego a Buga?», «¿a cuánto queda Popayán?», «ruta al aeropuerto»."""
    dest_n = T.route_query(t)
    if not dest_n or len(dest_n.split()) > 8:
        return False
    dest = _raw_dest(text, dest_n)
    origin = str(J.settings.get("weather_city", "")).strip()
    km = mins = None
    straight = False
    if origin and not J.is_offline():
        try:
            g_o, g_d = J._geo(origin), J._geo(dest)
            same = g_d and T.norm(g_d["name"]) in T.norm(dest) or (g_d and T.norm(dest) in T.norm(g_d["name"]))
            if g_o and g_d and same:
                a, b = (g_o["lat"], g_o["lon"]), (g_d["lat"], g_d["lon"])
                if T.haversine_km(a, b) > 8:                                    # otra ciudad: distancia y tiempo
                    try:
                        km, mins = T.parse_osrm(json.loads(J._get_text(T.osrm_url(a, b), timeout=6))) or (None, None)
                    except Exception:                                           # noqa: BLE001
                        km, mins = None, None
                    if km is None:
                        km, straight = round(T.haversine_km(a, b)), True
        except Exception as e:                                                  # noqa: BLE001
            J.log_terminal(f"Ruta: {e}", "AVISO")
    card = T.route_card(dest, origin if km is not None else "", km, mins, straight)
    if km is not None and mins is not None:
        msg = f"De {origin} a {dest} hay unos {km:g} kilómetros: más o menos {T.duration_text(mins)} en carro."
    elif km is not None:
        msg = f"{dest} queda a unos {km:g} kilómetros en línea recta de {origin}."
    else:
        msg = f"Le dejo la ruta a {dest} en el panel: tóquela y se abre en el mapa, desde donde esté."
    J.reply(msg + " " + ("Le dejo la ruta en el panel." if km is not None else "") + _block(card), "RUTA")
    return True


def _raw_dest(text, dest_n):
    """El destino como lo dijo (con tildes y mayúsculas), si se puede; si no, el normalizado con mayúscula inicial."""
    words = dest_n.split()
    raw = re.sub(r"[¿?¡!.]+", " ", str(text or ""))
    toks = raw.split()
    for i in range(len(toks)):
        cand = toks[i:i + len(words)]
        if len(cand) == len(words) and T.norm(" ".join(cand)) == dest_n:
            out = " ".join(cand)
            return out[0].upper() + out[1:]
    return dest_n.title()


# ============================================================================ 2. «… Y ME AVISAS»
_BG_END = re.compile(r"[\s,;.]+(?:y\s+)?(?:me\s+avisas|av[ií]same|me\s+avisa|av[ií]seme|me\s+cuentas|me\s+dices)"
                     r"(?:\s+cuando\s+(?:est[eé]s?|termines|tengas|acabes|lo\s+tengas)(?:\s+listo)?)?\W*$"
                     r"|[\s,;.]+(?:en\s+segundo\s+plano|mientras\s+tanto(?:\s+sigo)?)\W*$", re.I)
_BG_START = re.compile(r"^\W*(?:jarvis\W+)?(?:en\s+segundo\s+plano|mientras\s+tanto)\W+", re.I)


def bg117_split(text):
    """«investiga X y me avisas» → «investiga X»; "" si la frase no pide hacerlo aparte."""
    s = str(text or "").strip()
    task = ""
    if _BG_END.search(s):
        task = _BG_END.sub("", s).strip(" ,.;")
    elif _BG_START.match(s):
        task = _BG_START.sub("", s).strip(" ,.;")
    return task if len(task.split()) >= 3 else ""


def bg117_voice(text, t):
    if getattr(J._tl, "in_job", False) or getattr(J._tl, "capture", None) is not None:
        return False
    task = bg117_split(text)
    if not task:
        return False
    tn = J.normalize(task)
    if J._RESEARCH_RE.search(tn):                       # 12.118: «investiga…» ya trabaja aparte y avisa con su informe
        return J.research_voice(task, tn)
    short = task if len(task) <= 60 else task[:57].rsplit(" ", 1)[0] + "…"
    J.reply("Listo, lo hago aparte y le aviso cuando esté. Mientras tanto puede pedirme otra cosa.", "SEGUNDO PLANO")

    def work():
        J._tl.capture, J._tl.remote = [], True                                 # como desde el celular: nada peligroso se cuela
        try:
            J.process_command(task)
            said = "\n".join(x for x in J._tl.capture if str(x).strip())
        finally:
            J._tl.capture, J._tl.remote = None, False
        J.notice_add(f"Listo: {short}", "trabajo", "segundo plano")
        J.orb_feed.update(alert_seq=J.orb_feed["alert_seq"] + 1, alert=f"Terminé: {short}")   # el orbe destella
        J.reply(f"Ya está lo que me pidió ({short}). " + (said or "Quedó hecho."), "SEGUNDO PLANO")
    J.start_job(f"Aparte: {short}", work, "segundo-plano")
    return True


# ============================================================================ 5. ACTUAR SOBRE LA PANTALLA
_SC_AGENDA = re.compile(r"^(?:agenda(?:me)?|anota(?:me)? en (?:la |mi )?agenda|pon(?:me)? en (?:la |mi )?agenda|programa(?:me)?|"
                        r"recuerdame|crea(?:me)? un (?:evento|recordatorio) (?:con|de))\b.*\ben (?:la |mi |esta )?pantalla$")
_SC_NOTE = re.compile(r"^(?:guarda(?:me)?|anota(?:me)?|apunta(?:me)?|pon(?:me)?)\b.*\b(?:pantalla\b.*\b(?:notas|pendientes)|"
                      r"(?:notas|pendientes)\b.*\bpantalla)$"
                      r"|^(?:guarda(?:me)?|anota(?:me)?|apunta(?:me)?) (?:lo que (?:hay|tengo|esta|sale|aparece|veo) en (?:la |mi )?pantalla)$")


def sc117_kind(t):
    if _SC_AGENDA.match(t):
        return "agenda"
    if _SC_NOTE.match(t):
        return "nota"
    return None


def sc117_prompt(kind, today=None):
    today = today or datetime.date.today()
    if kind == "agenda":
        return ("Mira esta captura de pantalla de un computador y busca UN evento, cita, reunión, clase, entrega o fecha límite. "
                f"Hoy es {today.isoformat()}. Responde SOLO con JSON, sin nada más: "
                '{"titulo": "qué es, corto", "fecha": "AAAA-MM-DD o vacío", "hora": "HH:MM en 24 horas o vacío", '
                '"lugar": "dónde, o vacío"}. Si ves varias fechas, la más próxima desde hoy.')
    return ("Mira esta captura de pantalla de un computador. Escribe en español, en una o dos frases (máximo 220 caracteres), "
            "lo importante que hay ahí para guardarlo como nota. Solo el texto de la nota, sin comillas ni introducción.")


def sc117_event(raw):
    """El JSON de la visión → {"titulo","fecha","hora","lugar"} con la fecha y la hora válidas, o None."""
    try:
        d = J._extract_json(raw) if not isinstance(raw, dict) else raw
    except Exception:                                                           # noqa: BLE001
        return None
    if not isinstance(d, dict):
        return None
    it = {"titulo": re.sub(r"\s+", " ", str(d.get("titulo") or "")).strip()[:80], "lugar": str(d.get("lugar") or "").strip()[:60],
          "fecha": "", "hora": ""}
    try:
        it["fecha"] = datetime.date.fromisoformat(str(d.get("fecha") or "")[:10]).isoformat()
    except ValueError:
        pass
    m = re.match(r"^(\d{1,2}):(\d{2})", str(d.get("hora") or ""))
    if m and int(m.group(1)) < 24 and int(m.group(2)) < 60:
        it["hora"] = f"{int(m.group(1)):02d}:{m.group(2)}"
    return it if it["titulo"] else None


def sc117_voice(text, t):
    kind = sc117_kind(t)
    if not kind:
        return False
    cfg, err = J._vision_cfg()
    if not cfg:
        J.reply(err, "VISION")
        return True
    title = J._foreground_title()
    if title and J.SENSITIVE_TITLES.search(title):
        J.reply("Esa ventana parece privada (contraseñas, banco o pagos), así que no la voy a capturar.", "VISION")
        return True
    J.reply("Miro la pantalla…", "VISION")

    def work():
        path, _ = J._capture_screen(hide_hud=True)
        try:
            raw = "".join(J._vision_chunks(cfg, sc117_prompt(kind), path)).strip()
        except Exception as e:                                                  # noqa: BLE001
            J.reply(J.ai_error_reply(e) if isinstance(e, J.AIError) else "No pude mirar la pantalla ahora.", "VISION")
            return
        finally:
            try:
                os.remove(path)
            except OSError:
                pass
        if kind == "agenda":
            it = sc117_event(raw)
            if not it or not it["fecha"]:
                J.reply("No vi una fecha clara en la pantalla. Dígamela y la anoto, por ejemplo «agenda la reunión el viernes a las 3».",
                        "AGENDA")
                return
            n = notas.add(PL.agenda_text(it))
            J._notes_changed()
            when = notas.when_spoken(n)
            J.reply(f"Agendado: {it['titulo']}" + (f", {when}" if when else "") + ". Le aviso antes.", "AGENDA")
            return
        txt = re.sub(r"\s+", " ", raw).strip(" \"'«»")[:240]
        if not txt:
            J.reply("No distinguí nada claro para anotar.", "NOTAS")
            return
        notas.add(txt)
        J._notes_changed()
        J.reply(f"Anotado en sus pendientes: {txt}", "NOTAS")
    J.start_job("Mirando la pantalla", work, "pantalla")
    return True


# ============================================================================ 6. LA CASA CON FRASES NATURALES
def ha117_voice(text, t):
    if not J._ha_ready():
        return False
    name = casa.intent(t)
    if not name:
        return False
    try:
        steps = casa.plan(name, J.ha_entities())
    except Exception:                                                           # noqa: BLE001  (Home Assistant no responde)
        return False
    if not steps:
        return False                                                            # nada que mover: que siga (p. ej. al clima)
    done = []
    for e, accion, brillo in steps:
        try:
            dom, svc, body = casa.service(e, accion, brillo)
            J._ha_call("POST", f"/api/services/{dom}/{svc}", body)
            done.append((e, accion, brillo))
        except Exception as ex:                                                 # noqa: BLE001
            J.log_terminal(f"Casa: {e['nombre']}: {ex}", "AVISO")
    J._ha_cache["t"] = 0.0
    J.reply(casa.plan_spoken(name, done) or "Home Assistant no respondió.", "CASA")
    return True


def asis117_voice(text, t):
    """Lo que va después de las órdenes de la casa: frases naturales, fútbol y rutas."""
    return ha117_voice(text, t) or tj117_sports_voice(text, t) or tj117_route_voice(text, t)
