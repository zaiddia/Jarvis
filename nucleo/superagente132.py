"""12.132: el superagente: «busca tres talleres de fracciones, arma uno con lo mejor y guárdalo en Word».

Un solo encargo de principio a fin: planea, busca, lee, hace programas, crea documentos, revisa lo que quedó y lo arregla. Se ve en el HUD y se
para con «para el superagente». Lo que envía, borra o no se pidió con esas palabras espera tu «sí»; leer un archivo fuera de las carpetas
autorizadas, también. La lógica está en superagente.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import os
import re
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

import adjuntos
import archivosid as AR
import confianza
import documentos
import humano
import indice as IX
import investigar
import superagente as SA
from nucleo import J

sa132 = {"on": False, "stop": False, "meta": "", "paso": "", "n": 0, "t": 0.0, "espera": None}
_sa_lock132 = threading.Lock()


class _Corre132:
    """Un encargo en marcha: lo que ha salido y los archivos que conoce."""
    def __init__(self, meta, t):
        self.meta, self.t = meta, t
        self.hist, self.arch, self.modelos, self.creados, self.urls = [], {}, {}, [], set(SA.enlaces(meta))
        self.permitidos = set()
        for x in adjuntos.recent(1800, 12):
            self.permitidos.add(self.registrar(x["ruta"], x["nombre"]))

    def registrar(self, path, nombre=""):
        for k, v in self.arch.items():
            if v["path"] == path:
                return k
        k = f"A{len(self.arch) + 1}"
        self.arch[k] = {"path": path, "nombre": nombre or os.path.basename(path)}
        return k

    def lista(self):
        return "; ".join(f"{k} «{v['nombre']}»" for k, v in self.arch.items() if k in self.permitidos)


def _sa_paso132(txt):
    sa132["paso"] = str(txt)[:80]
    J._emit_jobs()


def sa132_jobs():
    if not sa132["on"]:
        return []
    return [{"t": f"Superagente: {sa132['meta'][:60]}", "s": int(time.time() - sa132["t"]), "parar": "Parar", "ev": "superagente_parar", "paso": f"{sa132['n']}. {sa132['paso']}" if sa132["n"] else sa132["paso"]}]


def sa132_stop():
    if not sa132["on"]:
        return False
    sa132["stop"] = True
    J.pr132_stop()
    J.gy133_stop()
    e = sa132["espera"]
    if e:
        e[1].set()
    return True


@J.socketio.on("superagente_parar")
def handle_superagente_parar(data=None):
    return {"ok": sa132_stop()}


def _sa_para132():
    return sa132["stop"] or J.alto124["on"]


def _sa_ask132(titulo, detalle=""):
    """Pide permiso en medio del encargo y espera. → True/False"""
    if getattr(J._tl, "encargo", None) is not None:
        return False                                    # dentro de «encárgate de A, B y C» no hay a quién preguntarle
    r = [False, threading.Event()]
    sa132["espera"] = r

    def di(v):
        r[0] = v
        r[1].set()
    antes = sa132["paso"]
    _sa_paso132("Espera tu permiso")
    cap, J._tl.capture = getattr(J._tl, "capture", None), None
    try:
        J.request_approval("superagente", titulo[:200], detalle[:800], on_ok=lambda: di(True), on_no=lambda: di(False), ttl=300)
    finally:
        J._tl.capture = cap
    r[1].wait(300)
    sa132["espera"] = None
    _sa_paso132(antes)
    return r[0] and not _sa_para132()


# ============================================================================ HERRAMIENTAS
def _sa_buscar132(c, p):
    if J.privacy_names_in(p["entrada"]):
        return "no busco en internet nombres de estudiantes; búscalo sin el nombre"
    rs = J._web_results(p["entrada"][:200])
    for r in rs or []:
        if str(r.get("url") or "").startswith("http"):
            c.urls.add(r["url"])
    links = "\n".join(f"- {r.get('titulo', '')}: {r['url']}" for r in (rs or [])[:6] if r.get("url"))
    return confianza.wrap(confianza.scan(humano.facts_text(rs) or "")[0] + ("\nEnlaces:\n" + links if links else ""), "BÚSQUEDA") if rs else "no encontré resultados; prueba con otras palabras"


def _sa_pagina132(c, p):
    us = SA.enlaces(p["entrada"])
    if not us or us[0] not in {u.rstrip(".,;:") for u in c.urls}:
        return "solo puedo leer enlaces que hayan salido en una búsqueda o que dio el usuario"
    txt = investigar.page_text(J._get_public(us[0], timeout=12)[:900000], 9000)
    return confianza.wrap(confianza.scan(txt)[0], "PÁGINA") if len(txt) > 120 else "esa página no dejó leer su texto; prueba con otra"


def _sa_archivos132(c, p):
    if J.ix132_folders():
        hs = J.ix132_search(p["entrada"], 6)
        for h in hs:
            c.permitidos.add(c.registrar(h["path"]))
        return confianza.wrap("\n".join(f"{c.registrar(h['path'])} «{h['nombre']}»: {h['trozo']}" for h in hs), "TUS ARCHIVOS") if hs else "ningún documento de las carpetas autorizadas dice eso"
    hs = AR.buscar(p["entrada"], J.ar124_folders(), limite=6, leer=lambda _p: "")
    return ("por el nombre encontré: " + "; ".join(f"{c.registrar(h['path'])} «{os.path.basename(h['path'])}»" for h in hs)) if hs else "no hay archivos que se llamen así (para buscar por dentro, el usuario debe autorizar una carpeta)"


def _sa_puede132(c, k):
    """Los que subiste, los que creó y los de carpetas autorizadas se leen; por los demás se pregunta."""
    a = c.arch.get(k)
    if not a:
        return f"no conozco el archivo {k}; usa los códigos que ya salieron"
    if k in c.permitidos or IX.dentro(a["path"], J.ix132_folders()):
        return ""
    if _sa_ask132(f"El superagente quiere leer «{a['nombre']}»", a["path"]):
        c.permitidos.add(k)
        return ""
    return f"el usuario no dejó leer {k}"


def _sa_leer132(c, p):
    m = re.match(r"\s*(A\d+)(?:\D+(\d+))?", p["entrada"].upper())
    k = m.group(1) if m else ""
    no = _sa_puede132(c, k)
    if no:
        return no
    a, i = c.arch[k], int(m.group(2) or 0)
    txt = adjuntos.text_of({"ruta": a["path"], "tipo": adjuntos.kind_of(a["path"]), "nombre": a["nombre"]}, 400000)
    if not txt.strip():
        return "ese archivo no tiene texto que se pueda leer (¿una foto o un PDF escaneado?)"
    J.esc_scan(txt[i:i + 6000], f"el archivo «{a['nombre']}»")
    return confianza.wrap(txt[i:i + 6000], a["nombre"]) + (f"\n(van {i + 6000} de {len(txt)} letras; sigue con «{k} desde {i + 6000}»)" if len(txt) > i + 6000 else "")


def _sa_programa132(c, p):
    ks = p.get("archivos") or [k for k in c.arch if k in c.permitidos]
    fs = []
    for k in ks:
        no = _sa_puede132(c, k)
        if no:
            return no
        fs.append((c.arch[k]["path"], c.arch[k]["nombre"]))
    if not fs:
        return "no hay archivos para el programa; primero búscalos con «archivos»"
    r = J.pr132_job(p["entrada"], fs, _sa_paso132)
    nuevos = []
    for x in r["archivos"][:60]:
        k = c.registrar(x)
        c.permitidos.add(k)
        c.creados.append(k)
        nuevos.append(f"{k} «{os.path.basename(x)}»")
    return confianza.wrap(r["salida"][:3000] or "(no imprimió nada)", "LO QUE DIJO EL PROGRAMA") + (f"\nArchivos nuevos: {'; '.join(nuevos)}" if nuevos else "")


def _sa_guardar132(fmt, kind, m, path=""):
    p = documentos.build(fmt, kind, m, J.settings["output_dir"], J.Document, J.settings["aula_docente"] if J.school_ok(J.normalize(m["titulo"])) else "",
                         J.settings["aula_institucion"] if J.school_ok(J.normalize(m["titulo"])) else "")
    if path and path != p:                              # un documento corregido reemplaza al que hizo el mismo encargo
        os.replace(p, path)
        p = path
    J.generated_files.add(p)
    return p


def _sa_documento132(c, p):
    fmt = SA.norm(p.get("formato") or "word").replace(" ", "")
    fmt = fmt if fmt in documentos.FORMATS else "word"
    tpl = SA.norm(p.get("plantilla") or "libre")
    tpl = tpl if tpl in documentos.TEMPLATES and tpl not in documentos.LOCAL and documentos.ok_format(tpl, fmt) else "libre"
    partes = []
    for k in p.get("usa") or []:
        i = re.fullmatch(r"R(\d+)", k)
        if i and 0 < int(i.group(1)) <= len(c.hist):
            partes.append(str(c.hist[int(i.group(1)) - 1][1]))
    tope = 14000 // max(1, len(partes))
    fuente = "\n\n".join(x[:tope] for x in partes)
    pr = documentos.build_prompt(fmt, tpl, p["entrada"][:3000], fuente=fuente, largo=p.get("largo") if p.get("largo") in documentos.LENGTHS else "medio")
    m = J._office_ai_json(pr + confianza.RULE + J.lessons_ctx() + J.fm132_ctx(f"{p['entrada']} {c.meta}", tpl if tpl != "libre" else {"powerpoint": "presentacion", "excel": "tabla"}.get(fmt, "")),
                          lambda d, r: documentos.validate(fmt, d, r), p["entrada"][:200])
    kind = documentos.kind_of(fmt)
    path = _sa_guardar132(fmt, kind, m)
    k = c.registrar(path)
    c.permitidos.add(k)
    c.creados.append(k)
    c.modelos[k] = (fmt, kind, m)
    documentos.history.add({"id": uuid.uuid4().hex[:8], "titulo": m["titulo"], "formato": fmt, "plantilla": tpl, "ruta": path, "fecha": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
                            "pedido": c.meta[:300], "texto": documentos.plain(kind, m)[:20000]})
    return f"creé {k} «{os.path.basename(path)}». Así quedó:\n{documentos.plain(kind, m)[:2500]}"


def _sa_corregir132(c, p):
    k = str(p.get("archivo") or (p.get("archivos") or [""])[0]).upper()
    if k not in c.modelos:
        return "solo puedo corregir documentos que creé en este encargo: " + (", ".join(c.modelos) or "ninguno todavía")
    fmt, kind, m = c.modelos[k]
    m = J._office_ai_json(documentos.revise_prompt(fmt, m, p["entrada"][:1500]), lambda d, r: documentos.validate(fmt, d, r), p["entrada"][:200])
    c.modelos[k] = (fmt, kind, m)
    _sa_guardar132(fmt, kind, m, c.arch[k]["path"])
    return f"corregí {k}. Así quedó:\n{documentos.plain(kind, m)[:2500]}"


def _sa_orden132(c, p):
    o = p["entrada"][:400]
    if (not SA.orden_libre(o, c.meta) or J.nl_risky(o, c.t)) and not _sa_ask132(f"El superagente quiere hacer esto: «{o}»", f"Para: {c.meta[:300]}"):
        return "el usuario no dio permiso para esa orden; termina sin ella y dilo"
    prev = (getattr(J._tl, "capture", None), getattr(J._tl, "remote", False))
    J._tl.capture, J._tl.remote = [], True              # como desde el celular: nada peligroso se cuela
    try:
        J.process_command(o)
        return " ".join(map(str, J._tl.capture))[:1500] or "Hecho."
    finally:
        J._tl.capture, J._tl.remote = prev


def _sa_calcular132(c, p):
    return J.cx104_compute(p["entrada"][:1500])[0]


def _sa_antigravity132(c, p):
    if "gravity" not in SA.norm(c.meta):
        return "el usuario no pidió usar Antigravity; hazlo con las otras herramientas"
    r = J.gy133_riesgos(p["entrada"], [])
    if r and not _sa_ask132(f"El superagente enviaría a Google (Antigravity) {r}", p["entrada"][:600]):
        return "el usuario no dejó enviar eso; quita los nombres de personas"
    x = J.gy133_run(p["entrada"], paso=lambda s: _sa_paso132(f"Antigravity: {s}"))
    nuevos = []
    for f in x["archivos"][:40]:
        k = c.registrar(f)
        c.permitidos.add(k)
        c.creados.append(k)
        nuevos.append(f"{k} «{os.path.basename(f)}»")
    return confianza.wrap(x["dicho"][:2000], "ANTIGRAVITY") + (f"\nArchivos nuevos: {'; '.join(nuevos)}" if nuevos else "\nNo dejó archivos.")


_SA_TOOLS132 = {"antigravity": _sa_antigravity132, "buscar": _sa_buscar132, "pagina": _sa_pagina132, "archivos": _sa_archivos132, "leer": _sa_leer132, "programa": _sa_programa132, "calcular": _sa_calcular132,
                "documento": _sa_documento132, "corregir": _sa_corregir132, "orden": _sa_orden132}


def _sa_hacer132(c, p):
    """→ (resultado, salió bien)"""
    try:
        return str(_SA_TOOLS132[p["herramienta"]](c, p)), True
    except J.EncargoCancelado:
        raise
    except J.AIError as e:
        if getattr(e, "kind", "") in ("config", "auth", "key"):
            raise
        return f"falló: {str(getattr(e, 'why', '') or e)[:200]}", False
    except Exception as e:                              # noqa: BLE001  (se le cuenta a la IA para que pruebe otro camino)
        J.log_terminal(f"Superagente, {p['herramienta']}: {str(e)[:120]}", "AVISO")
        return f"falló: {str(e)[:200]}", False


def _sa_juntas132(c, xs):
    seen = []

    def una(x):
        J._tl.in_job = True
        r = _sa_hacer132(c, x)
        seen.append(getattr(J._tl, "esc_seen", False))
        return r
    with ThreadPoolExecutor(max_workers=3) as ex:
        rs = list(ex.map(una, xs))
    if any(seen):
        J._tl.esc_seen = True                           # el escudo: este encargo ya vio cosas de afuera
    return "\n\n".join(f"[{x['entrada'][:80]}]\n{r[:6000]}" for x, (r, _ok) in zip(xs, rs)), any(ok for _r, ok in rs)


# ============================================================================ EL ENCARGO
def _sa_revisar132(c, plan, dicho):
    """Mira lo que quedó de verdad en los archivos. → lo que falta."""
    ent = []
    for k in list(dict.fromkeys(c.creados))[-4:]:
        a = c.arch[k]
        if os.path.exists(a["path"]):
            ent.append((a["nombre"], adjuntos.text_of({"ruta": a["path"], "tipo": adjuntos.kind_of(a["path"]), "nombre": a["nombre"]}, 6000)))
        else:
            ent.append((a["nombre"], "(el archivo no existe)"))
    try:
        return SA.falta(J._extract_json(J.ai_chat([{"role": "user", "content": SA.revisar_prompt(c.meta, plan, dicho, ent)}], json_mode=True, max_tokens=700)))
    except J.AIError:
        raise
    except Exception:                                   # noqa: BLE001  (no era JSON: no se bloquea la entrega)
        return []


def sa132_run(meta, t):
    """→ lo que se le dice al usuario al terminar."""
    c = _Corre132(meta, t)
    _sa_paso132("Haciendo el plan")
    plan = SA.plan_limpio(J._extract_json(J.ai_chat([{"role": "user", "content": SA.plan_prompt(meta, c.lista())}], json_mode=True, max_tokens=700)))
    if not plan:
        return "No supe cómo dividir ese encargo. ¿Me lo dices con más detalle?"
    if plan["falta"]:
        return f"Para empezar me falta un dato: {plan['falta']} Pídemelo otra vez con eso."
    J.show("Plan:\n" + "\n".join(f"{i}. {x}" for i, x in enumerate(plan["pasos"], 1)) + ("\n\nLo doy por listo cuando: " + "; ".join(plan["listo"]) + "." if plan["listo"] else ""), "SUPERAGENTE")
    malas, revs, pendientes, tope = 0, 0, [], 12 if J._is_local_ai() else SA.MAX_PASOS
    hecho = lambda: (" Alcancé a crear: " + ", ".join(f"«{c.arch[k]['nombre']}»" for k in dict.fromkeys(c.creados)) + ".") if c.creados else ""      # noqa: E731
    for i in range(tope):
        if _sa_para132():
            return "Paré el superagente." + hecho()
        if time.time() - sa132["t"] > SA.MAX_SEG:
            return "Paré porque ya llevaba quince minutos." + hecho()
        _sa_paso132("Pensando el siguiente paso")
        try:
            p = SA.leer_paso(J._extract_json(J.ai_chat(SA.mensajes(meta, plan, c.hist, c.lista(), SA.ANTIGRAVITY if "gravity" in SA.norm(meta) and J.gy133_exe() else ""), json_mode=True, max_tokens=1200)))
        except J.AIError:
            raise
        except Exception:                               # noqa: BLE001
            p = None
        sa132["n"] = i + 1
        if not p:
            malas += 1
            c.hist.append(({"paso": "", "herramienta": "?"}, "eso no era un JSON con una herramienta válida; responde con el formato pedido"))
        elif p.get("herramienta") == "final":
            if (c.creados or len(c.hist) > 2) and revs < SA.MAX_REVISIONES:
                _sa_paso132("Revisando cómo quedó")
                pendientes = _sa_revisar132(c, plan, p["entrada"])
                revs += 1
                if pendientes and i + 1 < tope:
                    J.log_terminal("Superagente, revisión: " + "; ".join(pendientes)[:200], "SUPERAGENTE")
                    c.hist.append((p, "todavía no se entrega. Una revisión encontró: " + "; ".join(pendientes) + ". Arréglalo (o, si no se puede, dilo en «final»)."))
                    continue
            else:
                pendientes = []
            return p["entrada"][:1800] + (" Ojo, me quedó pendiente: " + "; ".join(pendientes) + "." if pendientes else "") + _sa_donde132(c, p["entrada"])
        elif SA.repetido(c.hist, p):
            malas += 1
            c.hist.append((p, "eso ya lo hiciste y daría lo mismo: usa ese resultado o prueba otra cosa"))
        else:
            _sa_paso132(p["paso"] or p.get("herramienta") or "Buscando")
            J.log_terminal(f"Paso {i + 1}: {p['paso'] or p.get('herramienta')}", "SUPERAGENTE")
            r, ok = _sa_juntas132(c, p["juntas"]) if "juntas" in p else _sa_hacer132(c, p)
            c.hist.append((p, r))
            malas = 0 if ok else malas + 1
        if malas >= 5:
            return "No pude terminar: varios intentos seguidos fallaron." + hecho()
    return f"Paré en {tope} pasos sin terminar del todo." + hecho()


def _sa_donde132(c, dicho):
    fs = [c.arch[k] for k in dict.fromkeys(c.creados) if os.path.exists(c.arch[k]["path"])]
    faltan = [f for f in fs if f["nombre"].lower() not in dicho.lower()]
    if not fs:
        return ""
    J.show("Quedó en:\n" + "\n".join(f["path"] for f in fs[:20]), "SUPERAGENTE")
    J.ar124.update(hits=[f["path"] for f in fs[:5]], t=time.time())      # «abre el primero»
    return f" Guardé {', '.join('«' + f['nombre'] + '»' for f in faltan[:3])}{' y otros' if len(faltan) > 3 else ''}." if faltan else ""


def superagente132_voice(text, t):
    if SA.PARA.match(t) and sa132["on"]:
        sa132_stop()
        J.reply("Paro el superagente.", "SUPERAGENTE")
        return True
    if SA.ESTADO.match(t):
        J.reply(f"Va en el paso {sa132['n']}: {sa132['paso']}." if sa132["on"] else "El superagente no está trabajando.", "SUPERAGENTE")
        return True
    if getattr(J._tl, "sa132", False) or getattr(J._tl, "ag104", False) or getattr(J._tl, "via", None) in ("enlace", "mcp", "tarea") or not J.settings.get("agent_enabled", True):
        return False
    meta = SA.pide(text)
    if not meta or J.state.get("ai") != "ok":
        return False
    if not _sa_lock132.acquire(blocking=False):
        J.reply("El superagente ya está con otro encargo. Di «para el superagente» si prefieres este.", "SUPERAGENTE")
        return True
    sa132.update(on=True, stop=False, meta=meta, paso="Empezando", n=0, t=time.time(), espera=None)

    def work():
        J._tl.sa132 = J._tl.ag104 = True
        try:
            r = sa132_run(meta, t)
        except J.EncargoCancelado:
            raise
        except J.AIError as e:
            r = J.ai_error_reply(e)
        except Exception as e:                          # noqa: BLE001
            J.note_error("SUPERAGENTE", e)
            r = f"El superagente se detuvo: {str(e)[:160]}"
        finally:
            J._tl.sa132 = J._tl.ag104 = False
            sa132.update(on=False, paso="", espera=None)
            _sa_lock132.release()
            J._emit_jobs()
        J.notify(r, "SUPERAGENTE")
    J.reply("Me encargo de principio a fin. Te muestro el plan y te aviso al terminar; puedes seguir hablándome." +
            (" Con una IA pequeña en tu PC los encargos largos salen peor que con una de internet." if J._is_local_ai() else ""), "SUPERAGENTE")
    if getattr(J._tl, "encargo", None) is not None:
        work()                                          # es una tarea encargada: corre en su hilo
    else:
        threading.Thread(target=lambda: (setattr(J._tl, "in_job", True), work()), daemon=True, name="superagente").start()
        J._emit_jobs()
    return True


__all__ = ["sa132", "sa132_jobs", "sa132_stop", "handle_superagente_parar", "sa132_run", "superagente132_voice"]
