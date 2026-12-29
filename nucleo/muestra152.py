"""12.152: «muéstramelo», «quiero ver el video que hizo Antigravity», «¿dónde quedó?». Enseña lo último que se hizo, sea quien sea el que lo hizo,
y prueba cada orden dicha de otra manera antes de ir a la IA (lógica en mostrar.py y maneras.py)."""
import os
import threading
import time

import antigravity as GR
import maneras as MA
import mostrar as MO
from nucleo import J

HORAS152 = 3 * 3600                                      # hasta cuándo «muéstramelo» se refiere a lo último que se hizo


def _mu_lista152():
    """Todo lo que se puede enseñar, lo más nuevo primero. → [(hora, ruta)]"""
    v = {}
    for p in list(getattr(J.generated_files, "order", ())):
        if MO.sirve(p, "") and os.path.exists(p):
            v[p] = os.path.getmtime(p)
    base = J.settings["output_dir"]
    if os.path.isdir(base):
        for h, p in MO.recientes(base):
            v.setdefault(p, h)
    return sorted(((h, p) for p, h in v.items()), reverse=True)


def _mu_anti152(clase):
    """Lo principal del último trabajo de Antigravity. → (hora, ruta) o None"""
    u = J.gy133_ultimo()
    if not u:
        return None
    fs = GR.archivos(u["carpeta"])
    de = [p for p in fs if MO.sirve(p, clase)] if clase else []
    p = GR.principal(de or fs, clase == "video" or GR.es_video(u.get("pedido", "")))
    return (max(os.path.getmtime(x) for x in fs), p) if p else None


def mu152_cual(q):
    """El archivo que pide. → ruta o "" """
    ahora = time.time()
    if q["anti"]:
        r = _mu_anti152(q["clase"])
        return r[1] if r else ""
    lista = _mu_lista152()
    an = _mu_anti152(q["clase"])
    if an:                                               # de su carpeta, lo principal: no el último archivo suelto
        raiz = os.path.join(J.settings["output_dir"], "Antigravity") + os.sep
        lista = sorted([x for x in lista if not x[1].startswith(raiz)] + [an], reverse=True)
    if q["tema"]:
        lista = [x for x in lista if MO.con_tema(x[1], q["tema"], J.settings["output_dir"])]
    de = [x for x in lista if MO.sirve(x[1], q["clase"])]
    if q["clase"] == "video" and not de and an and an[1].lower().endswith((".html", ".htm")):
        de = [an]                                        # «el video» que Antigravity entregó como animación
    if not de:
        return ""
    h, p = de[0]
    if q["pronombre"]:
        if J.ar124["hits"] and time.time() - J.ar124["t"] < 600 and os.path.exists(J.ar124["hits"][0]) and MO.sirve(J.ar124["hits"][0], "") and J.ar124["t"] >= h:
            return J.ar124["hits"][0]                    # lo último de lo que hablamos: lo que encontré o lo que quedó hecho
        return p if ahora - h < HORAS152 else ""
    return p if q["propio"] or q["tema"] or ahora - h < 24 * 3600 else ""


def _mu_haciendo152(q):
    """El trabajo en marcha que daría lo que pide. → frase o "" """
    if J.gy133["on"] and (q["anti"] or q["pronombre"] or not q["clase"] or (q["clase"] == "video") == GR.es_video(J.gy133["pedido"])):
        J.gy133["abrir"] = True
        return f"Antigravity todavía está con eso: {J.gy133['paso'].lower() or 'trabajando'}. Te lo abro apenas termine."
    if q["anti"]:
        return ""
    for j in J.jobs_list():
        t = MA.norm(j.get("t", ""))
        if q["clase"] in ("video", "") and any(w in t for w in ("video", "pelicula", "documental", "cortometraje", "doblaje", "tutorial")) and "buscando" not in t:
            return f"Todavía lo estoy haciendo: {j.get('paso') or j['t']}. Te aviso apenas esté."
    return ""


def muestra152_voice(text, t):
    q = MO.pide(text)
    if not q or getattr(J._tl, "via", None) in ("enlace", "mcp", "tarea"):
        return False
    p = _mu_haciendo152(q) if q["propio"] or not q["tema"] else ""
    if p:
        J.reply(p, "MOSTRAR")
        return True
    p = mu152_cual(q)
    if not p:
        if q["propio"] and not q["pronombre"]:
            J.reply(f"No encuentro {'ese ' + q['nombre'] if q['nombre'] and not q['nombre'].endswith(('a', 'as', 'ion', 'es')) else 'eso'} entre lo que hemos hecho"
                    + (" con Antigravity" if q["anti"] else "") + ". Puede que no haya terminado o que se haya movido de carpeta. Di «¿qué hiciste hoy?» para ver la lista.", "MOSTRAR")
            return True
        return False                                     # «muéstrame el video de los volcanes»: lo busca en internet, como siempre
    nom = os.path.basename(p)
    donde = os.path.basename(os.path.dirname(p))
    if q["donde"]:
        J.ar124.update(hits=[p], t=time.time())
        J.reply(f"Está en la carpeta «{donde}», con el nombre «{nom}». Di «muéstramelo» y te lo abro.", "MOSTRAR")
        J.log_terminal(p, "MOSTRAR")
        return True
    if getattr(J._tl, "remote", False):
        J.reply(f"Ya está hecho: «{nom}», en la carpeta «{donde}» del computador. Desde aquí no lo puedo abrir.", "MOSTRAR")
        return True
    J.ar124.update(hits=[p], t=time.time())
    if p.startswith(os.path.join(J.settings["output_dir"], "Antigravity")):
        J.gy134.update(cerca=4, t=time.time())           # lo que sigue puede ser «ponle música»
    try:
        os.startfile(p)                                  # noqa: S606 (solo lo de MO.SEGURO)
    except (OSError, AttributeError):
        J.reply(f"No pude abrirlo. Está en {p}.", "MOSTRAR")
        return True
    J.reply(f"Aquí está: {nom}.", "MOSTRAR")
    return True


# ============================================================================ LA MISMA ORDEN, DICHA DE OTRA MANERA
_ma_uso152 = threading.local()


def maneras152_directa(text, t):
    """Al empezar: si la frase es una orden con otra forma, primero se prueba como orden directa. → True si alguna regla la atendió."""
    if (J.dictation_on.is_set() or J._st.get("session") or J._st.get("convo") or getattr(_ma_uso152, "on", False)
            or any(x["skill"] and time.time() < x["expires"] for x in (J.followup, J.pending))):
        return False                                     # lo que dices ahí es una respuesta o texto, no una orden
    p = MA.principal(text)
    if not p or MA.norm(p[0]) == t and MA.norm(MA.sin_me(p)[0]) == t or p[1] in ("escribe", "despierta"):     # (esos dos ya tienen su propia regla)
        return False
    x = MA.verbo(t.split()[0])
    if x and x[2] == "inf" and not x[1] or J.nl_conversational(t) and t.endswith(MA.norm(p[0])):
        return False                                     # «sacar la basura se turnan…» no es una orden; «oye, pon algo de música que…» la entiende mejor la IA
    _ma_uso152.on = True
    try:
        for v in MA.sin_me(p):                           # «me activas los gestos» = «actívame los gestos» = «activa los gestos»
            if J.nl_run(v):
                J.log_terminal(f"«{text.strip()}» → «{v}»", "COMPRENSIÓN")
                return True
    finally:
        _ma_uso152.on = False
        J._tl.cmd_text = text
    return False


def maneras152_pasa(text, t):
    """Ninguna regla reconoció la frase: prueba con las otras formas de decirla. → True si alguna la atendió."""
    if getattr(J._tl, "nl_pass", False) or getattr(_ma_uso152, "on", False):
        return False
    if J.cotidiano154(text, t, tarde=True):
        return True
    _ma_uso152.on = True
    try:
        for v in MA.variantes(text):
            if J.nl_risky(v, t):                         # borrar, apagar, enviar…: que lo confirme la comprensión de siempre
                return False
            if J.nl_run(v):
                J.log_terminal(f"«{text.strip()}» → «{v}»", "COMPRENSIÓN")
                return True
    finally:
        _ma_uso152.on = False
    return False


__all__ = ["muestra152_voice", "maneras152_directa", "maneras152_pasa", "mu152_cual"]
