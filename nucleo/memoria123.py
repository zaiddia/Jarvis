"""12.123: la memoria conectada: «¿qué sabes de la mamá de Juan de 7A?», «prepárame para hablar con…», «anota sobre…».

Junta la ficha de la persona (personas.py) con lo que ya saben otros módulos, sin copiarlo: notas, fallas, observador,
alertas, compromisos, pendientes, calendario y correos. Todo con su fuente y su fecha, y se corrige por voz.
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import os
import re

import aula
import calendario
import compromisos
import confianza
import informes
import notas
import personas as PE
import seguimiento
from nucleo import J

mem123 = {"items": [], "titulo": "", "pid": ""}


def mem123_student(spoken, article=False):
    """«juan perez de 7a» → (curso, nombre, []) · ("", "", [varios]) si hay que preguntar · ("", "", [])."""
    s = PE.norm(spoken)
    m = re.match(r"^(.+?) (?:de|del|en) (.+)$", s)
    cursos = list(dict.fromkeys(list(aula.data.get("cursos", {})) + list(seguimiento.data)))
    hint = ""
    if m:
        hint = aula.find_course(m.group(2)) or next((c for c in cursos if aula.course_key(c) == aula.course_key(m.group(2))), "")
        if hint:
            s = m.group(1)
            cursos = [c for c in cursos if c == hint or c.split(" · ")[0] == hint]
    ws = set(s.split())
    if not ws or (article and len(ws) == 1 and not hint):
        return "", "", []                              # «¿qué sabes de la luna?» no es la estudiante Luna
    hits = {}
    for c in cursos:
        for n in set(aula.students(c)) | set(seguimiento.data.get(c, {})) | set(informes.data.get(c, {})):
            if ws <= set(PE.norm(n).split()):
                k = (n, c.split(" · ")[0])
                if k not in hits or len(seguimiento.data.get(c, {}).get(n, [])) > len(seguimiento.data.get(hits[k], {}).get(n, [])):
                    hits[k] = c                        # con varias asignaturas, la que tiene más notas
    if len(hits) == 1:
        (n, _g), c = next(iter(hits.items()))
        return c, n, []
    return "", "", sorted(f"{n} de {g}" for n, g in hits)[:5]


def mem123_resolve(spoken, crear=False):
    """→ {"titulo", "persona" (ficha o None), "curso", "est", "varios"} o None si no es alguien que Jarvis conozca."""
    art = bool(re.match(r"^\s*(?:el|la|los|las)\s", PE.norm(spoken)))
    r = PE.ref(spoken)
    if r.get("rel"):
        c, n, varios = mem123_student(r["de"])
        if varios:
            return {"varios": varios}
        if not n:
            return {"falta": r["de"]} if crear else None
        g = c.split(" · ")[0]
        p = PE.find(rel=r["rel"], de=n, curso=g) or (PE.ensure(f"{r['rel']} de {n}", r["rel"], n, g, "acudiente") if crear else None)
        return {"titulo": PE.label({"rel": r["rel"], "de": n, "alias": (p or {}).get("alias", [])}), "persona": p, "curso": c, "est": n, "rel": r["rel"]}
    if r.get("rol"):
        p = PE.find(r["rol"]) or (PE.ensure(r["rol"], tipo="colega") if crear else None)
        return {"titulo": "la " + r["rol"] if r["rol"].split()[0][-1] == "a" else "el " + r["rol"], "persona": p, "nombre": r["rol"]}
    c, n, varios = mem123_student(r["nombre"], art)
    p = PE.find(r["nombre"])
    if p and not n:
        if p.get("rel"):
            c2 = next((x for x in list(seguimiento.data) + list(aula.data.get("cursos", {})) if x.split(" · ")[0] == p["curso"]), p["curso"])
            return {"titulo": PE.label(p), "persona": p, "curso": c2, "est": p["de"], "rel": p["rel"]}
        return {"titulo": p["nombre"], "persona": p, "nombre": p["nombre"], "curso": p.get("curso", "")}
    if varios:
        return {"varios": varios}
    if n:
        g = c.split(" · ")[0]
        return {"titulo": f"{n} ({g})", "persona": PE.find(n, curso=g) or (PE.ensure(n, curso=g, tipo="estudiante") if crear else None), "curso": c, "est": n}
    known = [ln.split("=")[0].strip() for ln in str(J.settings.get("contacts") or "").splitlines() if "=" in ln]
    name = next((k for k in known if PE.norm(k) == PE.norm(r["nombre"])), "")
    if name or (crear and not art and 1 <= len(r["nombre"].split()) <= 4):
        name = name or r["nombre"].title()
        return {"titulo": name, "persona": PE.ensure(name, tipo="contacto") if crear else None, "nombre": name}
    return None


def _mem123_student_items(curso, est):
    c = J.student_card(curso, est)
    hoy, out = datetime.date.today().isoformat(), []

    def put(clase, texto, fuente, fecha=hoy):
        out.append({"clase": clase, "texto": texto, "fuente": fuente, "fecha": fecha})
    if c["promedio"] is not None:
        low = min(c["notas"], key=lambda x: x["n"], default=None)
        last = max((n["f"] for n in c["notas"]), default=hoy)
        put("alerta" if c["riesgo"] else "dato", f"Promedio {str(c['promedio']).replace('.', ',')}" + (f" ({c['desempeno']})" if c["desempeno"] else "") +
            (f"; la nota más baja, {str(low['n']).replace('.', ',')} en {low['a']}" if low and low["n"] < 3.5 else ""), "notas", last)
    if c["fallas"]:
        put("alerta" if c["fallas"] >= J.settings["risk_absences"] else "dato", f"{c['fallas']} falla{'s' if c['fallas'] != 1 else ''}; la última, el "
            f"{PE.fecha(c['ultimas_fallas'][-1])}", "asistencia", c["ultimas_fallas"][-1])
    for a in c["alertas"]:
        put("alerta", str(a)[:1].upper() + str(a)[1:], "alertas tempranas")
    for o in informes.entries(curso, est)[-6:]:
        put("positivo" if o.get("tipo") == "positiva" else "dato", o["texto"][:240], "observador", o["fecha"])
    return out


def mem123_items(r, correos=False):
    """Todo lo que se sabe de esa persona, con fuente y fecha. Los datos de su ficha llevan «hid» (se pueden corregir)."""
    out = []
    p = r.get("persona")
    if p:
        out += [{"clase": h["clase"], "texto": h["texto"], "fuente": h["fuente"], "fecha": h["fecha"], "pid": p["id"], "hid": h["id"]} for h in p["hechos"]]
    if r.get("est"):
        g = r["curso"].split(" · ")[0]
        out += _mem123_student_items(r["curso"], r["est"])
        for q in PE.data["personas"]:                  # lo hablado con la familia también cuenta (y al revés)
            if q is not p and q.get("curso") == g and r["est"] in (q.get("de"), q["nombre"]):
                out += [{"clase": h["clase"], "texto": h["texto"], "fuente": f"ficha de {PE.label(q) if q.get('rel') else q['nombre']}", "fecha": h["fecha"],
                         "pid": q["id"], "hid": h["id"]} for h in q["hechos"]]
    first = PE.norm(r.get("est", "")).split()[:1]

    def about(txt):
        if r.get("est"):
            return PE.mentions(r["est"], txt) or bool(r.get("rel") and first and PE.norm(r["rel"]) in PE.norm(txt).split() and first[0] in PE.norm(txt).split())
        names = [r.get("nombre", "")] + (p or {}).get("alias", [])
        return any(n and PE.mentions(n, txt) for n in names)
    for x in compromisos.pending():
        if about(x["texto"]):
            out.append({"clase": "pendiente", "texto": x["texto"] + (f" (para el {PE.fecha(x['fecha'])})" if x.get("fecha") else ""), "fuente": "tus compromisos",
                        "fecha": x["creado"][:10]})
    for x in notas.pending():
        if about(x["texto"]):
            out.append({"clase": "pendiente", "texto": x["texto"], "fuente": "tus pendientes", "fecha": str(x.get("creado", ""))[:10]})
    try:
        for ev in calendario.upcoming(limit=30):
            if about(calendario.what(ev)):
                out.append({"clase": "dato", "texto": "Cita: " + calendario.what(ev), "fuente": "calendario", "fecha": str(ev.get("inicio") or "")[:10]})
    except Exception as e:                              # noqa: BLE001
        J.log_terminal(f"Memoria conectada: no pude leer el calendario ({str(e)[:80]}).", "AVISO")
    if correos and not J.is_offline() and (J.gmail_ready() or J.settings.get("email_app_password")):
        try:
            for m in J.mail_fetch_recent(14):
                if not m.get("masivo") and about(f"{m['de_nombre']} {m['asunto']}"):
                    out.append({"clase": "dato", "texto": f"Correo de {m['de_nombre']}: {confianza.scan(m['asunto'])[0][:140]}", "fuente": "correo", "fecha": m["fecha"][:10]})
        except Exception as e:                          # noqa: BLE001
            J.log_terminal(f"Memoria conectada: no pude leer el correo ({str(e)[:80]}).", "AVISO")
    return PE.merge(out)


def mem123_say(r, items, n=5):
    mem123.update(items=items, titulo=r["titulo"], pid=(r.get("persona") or {}).get("id", ""))
    if not items:
        return f"Todavía no tengo nada de {r['titulo']}. Cuéntame: «anota sobre {r['titulo']} que…»."
    parts = [f"{i + 1}, {x['texto'].rstrip('.')} ({x['fuente']}, {PE.fecha(x.get('fecha'))})" for i, x in enumerate(items[:n])]
    return f"De {r['titulo']}: " + "; ".join(parts) + "." + (f" Hay {len(items) - n} más: di «abre el centro» para verlos." if len(items) > n else "")


def mem123_plan(r, items, motivo=""):
    base = PE.plan_base(items)
    if J.state.get("ai") == "ok" and items:
        try:
            d = J._extract_json(J.ai_chat([{"role": "user", "content": PE.prompt_plan(r["titulo"], items, motivo)}], json_mode=True, max_tokens=900))
            pts = [re.sub(r"\s+", " ", str(x)).strip()[:240] for x in (d.get("puntos") or []) if str(x).strip()][:5]
            if len(pts) >= 2:
                return pts
        except Exception as e:                          # noqa: BLE001
            J.log_terminal(f"Memoria conectada: plan sin IA ({getattr(e, 'why', e)}).", "AVISO")
    return base


# ============================================================================ VOZ
_J123 = r"^(?:jarvis\s+)?"
_M_ASK123 = re.compile(_J123 + r"que (?:sabes|se|sabemos|tienes|recuerdas) (?:de|del|sobre|acerca de|acerca del) (.+)$")
_M_PREP123 = re.compile(_J123 + r"(?:preparame|ayudame a prepararme|alistame) para (?:hablar|conversar|reunirme|encontrarme|llamar|la (?:reunion|cita|llamada|charla))"
                     r"(?: (?:con|a|de))? (.+?)(?: (?:sobre|acerca de|por lo de) (.+))?$")
_M_ADD123 = re.compile(_J123 + r"(?:anota|apunta|guarda|recuerda) (?:sobre|acerca de|en la ficha de|en la ficha del) (.+)$")
_M_TALK123 = re.compile(_J123 + r"(?:ya )?(?:hable con|converse con|me reuni con|llame a) (.+)$")
_M_DEL123 = re.compile(_J123 + r"(?:borra|quita|olvida|elimina) el dato (\d{1,2})$")
_M_FIX123 = re.compile(_J123 + r"(?:corrige|cambia) el dato (\d{1,2})\b")
_M_WIPE123 = re.compile(_J123 + r"(?:borra|elimina) (?:la )?ficha (?:de|del) (.+)$")
_SPLIT123 = re.compile(r"\s*:\s*|\s*,\s*(?=(?:qued|acord|me dij|dij|dice|cont))|\s+(?:que|y)\s+(?=\S)", re.I)


def _mem123_cut(raw, verbo):
    """«Anota sobre la mamá de Juan de 7A que trabaja de noche» → (quién, qué): corta donde el comienzo sí es una persona."""
    body = re.sub(verbo, "", raw.strip(), count=1, flags=re.I).strip()
    for m in _SPLIT123.finditer(body):
        who, what = body[:m.start()].strip(" ,"), body[m.end():].strip()
        if who and what:
            yield who, what


def _mem123_varios(r):
    J.reply("¿Cuál? " + ", ".join(r["varios"]) + ".", "MEMORIA")
    return True


def memoria123_voice(text, t):
    m = _M_ASK123.match(t)
    if m and not re.match(r"^(?:mi|mis|ti|tu|nosotros)\b", m.group(1)):
        r = mem123_resolve(m.group(1))
        if not r:
            return False                               # no es una persona que conozca: lo responde la IA
        if r.get("varios"):
            return _mem123_varios(r)
        J.reply(mem123_say(r, mem123_items(r)), "MEMORIA")
        return True
    m = _M_PREP123.match(t)
    if m:
        r = mem123_resolve(m.group(1))
        if not r:
            return False
        if r.get("varios"):
            return _mem123_varios(r)
        items = mem123_items(r, correos=True)
        if not items:
            J.reply(mem123_say(r, items), "MEMORIA")
            return True
        pts = mem123_plan(r, items, m.group(2) or "")
        J.reply(mem123_say(r, items, 4) + (" Te propongo: " + "; ".join(f"{i + 1}, {p.rstrip('.')}" for i, p in enumerate(pts)) + "." if pts else ""), "MEMORIA")
        return True
    if _M_ADD123.match(t) or _M_TALK123.match(t):
        talk = bool(_M_TALK123.match(t))
        verbo = (r"^(?:jarvis[, ]+)?(?:ya )?(?:habl[ée] con|convers[ée] con|me reun[íi] con|llam[ée] a)\s+" if talk else
                 r"^(?:jarvis[, ]+)?(?:anota|apunta|guarda|recuerda) (?:sobre|acerca del?|en la ficha del?)\s+")
        for who, what in _mem123_cut(text, verbo):
            r = mem123_resolve(who)
            if r and r.get("varios"):
                return _mem123_varios(r)
            if not r:
                r = mem123_resolve(who) if talk else None
                known = PE.ref(who)
                if talk and not (known.get("rel") or known.get("rol")):
                    continue                           # «llamé a un taxi y…» no es para la ficha
                if len(known.get("nombre", "").split()) > 4 or (known.get("nombre") and not re.match(r"^(?:[A-ZÁÉÍÓÚÑ]|(?:la|el|don|doña|mi)\s)", who)):
                    continue
            r = mem123_resolve(who, crear=True)
            if not r:
                continue
            if r.get("falta"):
                J.reply(f"No encuentro a «{r['falta']}» en tus cursos. Dímelo con el curso: «la mamá de Juan de 7A».", "MEMORIA")
                return True
            if r.get("varios"):
                return _mem123_varios(r)
            p = r["persona"]
            if PE.locked:
                J.reply("Tus fichas están cifradas con otra clave: no puedo escribir en ellas.", "MEMORIA")
                return True
            ac = re.search(r"\b(?:quedamos en|acordamos|quedó en|quedo en|quedaron en)\s+(?:que\s+)?(.+)$", what, re.I)
            if talk:
                before = what[:ac.start()].strip(" ,.;y") if ac else what
                if before:
                    PE.add(p, before, "charla", "lo que hablaron")
            elif not ac:
                PE.add(p, what)
            if ac:
                PE.add(p, ac.group(1), "acuerdo", "en lo que quedaron")
            J.reply(f"Anotado en la ficha de {r['titulo']}" + (": quedaron en " + ac.group(1).strip(" .") if ac else "") + ".", "MEMORIA")
            return True
        return False
    m = _M_DEL123.match(t) or _M_FIX123.match(t)
    if m:
        i = int(m.group(1)) - 1
        if not mem123["items"]:
            return False
        if not 0 <= i < len(mem123["items"]):
            J.reply(f"La última ficha tiene {len(mem123['items'])} datos.", "MEMORIA")
            return True
        x = mem123["items"][i]
        if not x.get("hid"):
            J.reply(f"Ese dato viene de {x['fuente']}: corrígelo allá y la ficha se actualiza sola.", "MEMORIA")
            return True
        new = None
        if _M_FIX123.match(t):
            n = re.search(r"dato\s+\d{1,2}\s*(?::|,|\bpor\b|\ba\b)\s*(.+)$", text, re.I)
            if not n:
                J.reply("¿Cómo queda? Di «corrige el dato 2: …».", "MEMORIA")
                return True
            new = n.group(1).strip()
        PE.edit(x["pid"], x["hid"], new)
        mem123["items"] = []
        J.reply("Corregido." if new else f"Borré «{x['texto'][:80]}» de la ficha.", "MEMORIA")
        return True
    m = _M_WIPE123.match(t)
    if m:
        r = mem123_resolve(m.group(1))
        if not r or not r.get("persona"):
            return False
        p = r["persona"]
        J.request_approval("memoria", f"Borrar la ficha de {r['titulo']}", f"{len(p['hechos'])} datos que me contaste. No se puede deshacer. Sus notas y su observador no se tocan.",
                           on_ok=lambda: (PE.remove(p["id"]), J.reply(f"Borré la ficha de {r['titulo']}.", "MEMORIA")),
                           on_no=lambda: J.reply("Vale, la dejo.", "MEMORIA"))
        return True
    return False


def memoria123_start():
    PE.configure(os.path.join(J.CONFIG_DIR, "personas.json"))


__all__ = ["mem123", "mem123_student", "mem123_resolve", "mem123_items", "mem123_say", "mem123_plan", "memoria123_voice", "memoria123_start"]
