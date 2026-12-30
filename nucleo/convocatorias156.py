"""12.156: «busca convocatorias para mí», «vigila las becas para docentes», «prepara los papeles de la convocatoria 1».

Busca, lee las páginas (las oficiales primero) y dice cuáles te sirven y por qué. No inscribe, no paga y no llena formularios.
La lógica está en convocatorias.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import compromisos
import convocatorias as CV
import investigar
import perfil
from nucleo import J

cv156 = {"busy": False}
_O156C = "CONVOCATORIAS"
_UTIL156 = re.compile(r"^(?:soy (?:profe|docente|licenciad|maestr|ingenier)|trabajo (?:en|como)|enseno|dicto|doy clase|vivo en|mi (?:colegio|institucion|materia|area)|estudie|tengo (?:maestria|especializacion|licenciatura))")


def cv156_perfil():
    """Lo que ayuda a saber si te sirve: lo que dijiste para esto y, de tu perfil, solo tu trabajo y tu ciudad."""
    L = [CV.data["perfil"]] if CV.data["perfil"] else []
    L += [f["texto"] for f in perfil.facts if _UTIL156.match(perfil.normalize(f["texto"]))][:6]
    return ". ".join(L)[:700]


def _lee156c(r):
    try:
        t = investigar.page_text(J._get_public(r["url"], timeout=15), 20000)
    except Exception:                                   # noqa: BLE001
        return None
    return {"url": r["url"], "texto": f"{r.get('titulo', '')}\n{t}"} if len(t) > 300 else None


def _lo_util156(t):
    """De una página larga, el comienzo y lo que rodea a las fechas y los requisitos."""
    if len(t) <= 3500:
        return t
    out, usado = [t[:1400]], 1400
    for m in re.finditer(r"(?i)cierre|inscripci[oó]n|requisito|documentos|plazo|hasta el", t[1400:]):
        a = 1400 + m.start()
        if a < usado:
            continue
        out.append(t[max(usado, a - 120):a + 420])
        usado = a + 420
        if sum(map(len, out)) > 3300:
            break
    return "\n…\n".join(out)[:3500]


def cv156_busca(pedido=""):
    """→ [convocatorias]. ValueError si no se pudo leer nada."""
    res = []
    for q in CV.consultas(cv156_perfil(), pedido):
        res += J.ws118_search(q, limit=6)
    res = CV.ordena(res)[:12]
    if not res:
        raise ValueError("los buscadores no respondieron en este momento")
    with ThreadPoolExecutor(4) as ex:
        pags = [p for p in ex.map(_lee156c, res) if p][:7]
    if not pags:
        raise ValueError("encontré páginas, pero ninguna se dejó leer")
    corto = [dict(p, texto=_lo_util156(p["texto"])) for p in pags]
    raw = J.ai_chat([{"role": "user", "content": CV.prompt(cv156_perfil(), corto)}], json_mode=True, max_tokens=2600)
    return CV.limpia(J._extract_json(raw), pags)


def cv156_papeles(x):
    """La lista de papeles en Word y el aviso de la fecha. → ruta o "" """
    pl = CV.plan(x)
    ruta = ""
    if J.Document is not None:
        d = J.Document()
        d.add_heading(x["titulo"], 1)
        d.add_paragraph(f"{CV.TIPOS[x['tipo']]}" + (f" de {x['entidad']}" if x["entidad"] else "") + ". " + (f"Cierra el {CV.fecha_dicha(x['cierra'])}." if x["cierra"] else "La fecha de cierre está por confirmar."))
        d.add_paragraph(x["url"])
        if x["requisitos"]:
            d.add_heading("Requisitos", 2)
            for r in x["requisitos"]:
                d.add_paragraph(r, style="List Bullet")
        d.add_heading("Papeles y pasos", 2)
        tb = d.add_table(rows=1, cols=3)
        tb.style = "Table Grid"
        for c, s in zip(tb.rows[0].cells, ("Listo", "Qué", "Para cuándo")):
            c.text = s
        for q, f in pl:
            cs = tb.add_row().cells
            cs[0].text, cs[1].text, cs[2].text = "☐", q, CV.fecha_dicha(f) if f else ""
        d.add_paragraph("Hecho por Jarvis a partir de la página enlazada" + ("" if x["papeles"] else " (la página no traía la lista de papeles: estos son los habituales)") + ". Confirma todo en los términos oficiales.")
        carpeta = os.path.join(J.settings["output_dir"], "Convocatorias")
        os.makedirs(carpeta, exist_ok=True)
        ruta = os.path.join(carpeta, re.sub(r'[\\/:*?"<>|]+', " ", x["titulo"])[:80].strip(" .") + ".docx")
        d.save(ruta)
        J.generated_files.add(ruta)
        J.ar124.update(hits=[ruta], t=time.time())
    if x["cierra"]:
        dia = next(f for q, f in pl if q.startswith("Inscribirme"))
        compromisos.add(f"Inscribirme en {x['titulo'][:120]} el {CV.fecha_dicha(dia)}", "convocatoria")
    return ruta


def _cv_trabaja156(pedido, solo_nuevas=False):
    if cv156["busy"]:
        return
    cv156["busy"] = True
    try:
        its = cv156_busca(pedido)
        nuevas = CV.guarda(its)
        CV.data["ult"] = datetime.date.today().isoformat()
        CV.save()
        if solo_nuevas:
            its = [x for x in nuevas if x["encaje"] != "bajo"]
            if not its:
                return
        if not its:
            J.notify("No encontré convocatorias abiertas que pueda confirmar en este momento. Si quieres, di «vigila convocatorias para mí» y te aviso cuando salga alguna.", _O156C)
            return
        J.notify(("Salieron convocatorias nuevas. " if solo_nuevas else "") + CV.hablado(its), _O156C)
        J.push_chat("jarvis", CV.escrito(CV.data["items"]), _O156C)
    except J.AIError as e:
        J.log_terminal(str(e), "AVISO") if solo_nuevas else J.notify(J.ai_error_reply(e), _O156C)
    except Exception as e:                              # noqa: BLE001
        J.log_terminal(f"Convocatorias: {e}", "AVISO") if solo_nuevas else J.notify(f"No pude buscar convocatorias: {str(e)[:160]}.", _O156C)
    finally:
        cv156["busy"] = False


def convocatorias156_voice(text, t):
    p = CV.pide(text)
    if not p:
        return False
    k, v = p
    its = CV.data["items"]
    if k in ("ver", "papeles", "no"):
        if not 1 <= v <= len(its):
            J.reply(f"Tengo {len(its)} convocatoria{'s' if len(its) != 1 else ''} en la lista." if its else "Todavía no tengo una lista. Di «busca convocatorias para mí».", _O156C)
            return True
        x = its[v - 1]
        if k == "ver":
            J.webbrowser.open(x["url"])
            J.reply(f"Abrí la página de {CV.linea(x)}.", _O156C)
        elif k == "no":
            CV.descarta(v)
            J.reply(f"Listo, no te vuelvo a mostrar «{x['titulo']}».", _O156C)
        else:
            ruta = cv156_papeles(x)
            if ruta:
                J._open_doc(ruta)
            J.reply(f"Te dejé la lista de papeles de «{x['titulo']}»" + (" en Word, en la carpeta Convocatorias" if ruta else "") +
                    (f", y anoté la inscripción en tus compromisos, dos días antes del cierre ({CV.fecha_dicha(x['cierra'])})." if x["cierra"] else ". La página no dice con claridad la fecha de cierre: confírmala.") +
                    " La inscripción la haces tú.", _O156C)
        return True
    if k == "lista":
        J.reply(CV.hablado(its) if its else "Todavía no tengo una lista. Di «busca convocatorias para mí».", _O156C)
        return True
    if k == "perfil":
        CV.data["perfil"] = v[:400]
        CV.save()
        J.reply("Anotado para las convocatorias. Lo uso solo para decirte cuáles te sirven.", _O156C)
        return True
    if k == "deja":
        CV.data["vigila"] = False
        CV.save()
        J.reply("Listo, dejo de vigilar convocatorias.", _O156C)
        return True
    if J.is_offline():
        J.reply("Para buscar convocatorias necesito internet, y ahora no hay.", _O156C)
        return True
    if k == "vigila":
        CV.data["vigila"] = True
        CV.save()
        J.reply("Listo. Miro cada tres días, con el computador encendido, y te aviso solo si sale algo nuevo que te sirva." +
                ("" if cv156_perfil() else " Para acertar mejor, dime por ejemplo: «para convocatorias, soy licenciado en matemáticas y me interesan becas de maestría»."), _O156C)
        return True
    if cv156["busy"]:
        J.reply("Ya estoy buscando. Te aviso al terminar.", _O156C)
        return True
    J.reply("Busco convocatorias abiertas y leo las páginas, primero las oficiales. Te cuento en un momento." +
            ("" if cv156_perfil() else " Todavía no sé tu perfil: puedes decirme «para convocatorias, soy licenciado en matemáticas y me interesan becas de maestría»."), _O156C)
    if getattr(J._tl, "capture", None) is not None:
        _cv_trabaja156(v)
    else:
        J.start_job("Buscando convocatorias", lambda: _cv_trabaja156(v), "convocatorias")
    return True


def _cv_ciclo156():
    time.sleep(420)
    while True:
        try:
            if CV.toca(datetime.date.today()) and not J.is_offline() and J.state.get("ai") == "ok" and 7 <= datetime.datetime.now().hour < 21:
                CV.data["ult"] = datetime.date.today().isoformat()
                CV.save()
                _cv_trabaja156("", True)
        except Exception as e:                          # noqa: BLE001
            J.note_error("CONVOCATORIAS", e)
        time.sleep(3600)


def convocatorias156_start():
    CV.configure(os.path.join(J.CONFIG_DIR, "convocatorias.json"))
    threading.Thread(target=_cv_ciclo156, daemon=True, name="convocatorias").start()


__all__ = ["cv156", "cv156_perfil", "cv156_busca", "cv156_papeles", "convocatorias156_voice", "convocatorias156_start"]
