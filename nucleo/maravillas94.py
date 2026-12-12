"""12.94: experiencias para el aula — escuchar funciones, el estudiante virtual, entrevistas a matemáticos de la historia,
debate entre dos IA con votación desde el celular y fractales en vivo.

La lógica pura está en maravillas.py (y la graficadora que suena en templates/graficadora.html).
"""
import re
import threading
import time
import urllib.parse

from nucleo import J
import graficadora as GF
import maravillas as MV

ROL_IDLE = 20 * 60                   # un personaje se despide solo tras 20 min sin hablarle
rol94 = {"on": False, "kind": "", "key": "", "name": "", "voice": None, "pitch": None, "system": "", "msgs": [], "t": 0.0,
         "progress": 0, "turns": 0, "persona": None, "lock": threading.Lock()}
db94 = {"d": None, "busy": False, "lock": threading.Lock()}
fr94 = {"seen": 0.0, "mode": "mandelbrot"}
_ORIG = {"tomas": "TOMÁS", "historia": "ENTREVISTA", "debate": "DEBATE", "fractal": "FRACTALES", "sonido": "GRAFICADORA"}


def _m94_local():
    from flask import abort, request
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)


def _ai_ok():
    return J.state.get("ai") == "ok"


def _say_as(text, voice, pitch=None):
    """Habla con la voz del personaje (Edge); sin internet, con la voz de siempre."""
    if voice and J.edge_tts is not None and not J.is_offline():
        J.speak(text, voice=voice, pitch=pitch, backend="edge")
    else:
        J.speak(text)


# ════════════════════════════════════════════════════════════════ 1. ESCUCHAR LAS FUNCIONES
_SHAPES = [(r"\bla parabola\b|\buna parabola\b", "x^2"), (r"\b(?:la funcion )?seno\b|\bla onda\b", "sin(x)"),
           (r"\b(?:la funcion )?coseno\b", "cos(x)"), (r"\bla recta\b|\buna recta\b|\bla funcion lineal\b", "x"),
           (r"\bla exponencial\b", "2^x"), (r"\bla raiz(?: cuadrada)?\b", "sqrt(x)"), (r"\bla hiperbola\b", "1/x"),
           (r"\bel valor absoluto\b", "abs(x)"), (r"\bla cubica\b|\bla funcion cubica\b", "x^3")]
_SND = re.compile(r"^(?:jarvis\s+)?(?:escucha(?:mos|r)?|escuchemos|haz(?:me|nos)? sonar|pon(?:me|nos)? a sonar|como suena|suena|sonar)\s+"
                  r"(?:(?:a|como suena)\s+)?(?:la funcion\s+|la grafica de\s+|la grafica\s+)?(.+)$")
_SND_GAME = re.compile(r"\b(?:que|cual) funcion suena\b|\badivina(?:r|mos)? (?:la|que) funcion (?:por|con) el sonido\b|"
                       r"\bjuego de (?:las )?funciones (?:que suenan|con sonido)\b|\bjuego de escuchar funciones\b")


def _m94_sound(text, t):
    if _SND_GAME.search(t):
        J.open_window("/graficadora?modo=juego", "¿Qué función suena?")
        J.reply("Abrí el juego «¿Qué función suena?»: suena una función escondida y el curso elige cuál es. El tono sube "
                "cuando la gráfica sube, el clic marca dónde cruza el eje x y el silencio, dónde no existe.", _ORIG["sonido"])
        return True
    m = _SND.match(t)
    if not m:
        return False
    what = m.group(1).strip()
    expr = next((e for rx, e in _SHAPES if re.search(rx, what)), None)
    if expr is None:
        raw = re.split(r"(?i)\b(?:escucha\w*|haz\w* sonar|pon\w* a sonar|c[oó]mo suena|suena|sonar)\s+(?:la funci[oó]n\s+|la gr[aá]fica(?: de)?\s+)?",
                       text, maxsplit=1)[-1]
        words = re.findall(r"[a-z]{2,}", GF.from_speech(raw))          # «escucha el texto»: palabras sueltas, no una función
        if any(w not in GF.FUNCS and w != "pi" for w in words):
            return False
        try:
            funcs = GF.parse_request(raw)
        except ValueError:
            return False                                      # «escucha música» y parecidos: no es una función
        if not funcs or not re.search(r"x", funcs[0][0]):
            return False
        exprs = [f for f, _p in funcs]
    else:
        exprs = [expr]
    q = urllib.parse.urlencode([("f", f) for f in exprs] + [("modo", "sonar")])
    J.open_window(f"/graficadora?{q}", "Escuchar la función")
    J.reply("Escuchen: un punto recorre la gráfica de izquierda a derecha; el tono sube cuando la función crece y baja cuando "
            "decrece, el clic marca dónde cruza el eje x y el silencio, dónde no existe o se sale de la pantalla.", _ORIG["sonido"])
    return True


# ════════════════════════════════════════════════════════════════ 2 y 3. PERSONAJES (TOMÁS Y LA HISTORIA)
def rol_start(kind, key, name, system, voice, pitch=None, persona=None):
    with rol94["lock"]:
        rol94.update(on=True, kind=kind, key=key, name=name, system=system, voice=voice, pitch=pitch, msgs=[], t=time.time(),
                     progress=0, turns=0, persona=persona)
    try:
        if J.live.get("active"):
            J.live_stop("personaje")                      # la voz en vivo no conoce al personaje
    except Exception:
        pass


def rol_end(say=True):
    if not rol94["on"]:
        return False
    kind, name, prog, turns = rol94["kind"], rol94["name"], rol94["progress"], rol94["turns"]
    rol94.update(on=False, msgs=[], persona=None)
    if say:
        if kind == "tomas":
            how = {0: "Tomás todavía no entendió; otro día lo intentan de nuevo.", 1: "Tomás quedó dudando: ¡ya iba cambiando de idea!",
                   2: "Tomás casi entiende: le faltó un último empujón.", 3: ""}[min(prog, 3)]
            J.reply(f"Se fue Tomás. {how} Hablaron con él {turns} {'vez' if turns == 1 else 'veces'}.".replace("  ", " ").strip(), _ORIG["tomas"])
        else:
            J.reply(f"Terminamos la entrevista con {name}. Recuerden: fue una recreación hecha con inteligencia artificial.", _ORIG["historia"])
    return True


def _rol_turn(text):
    """Lo que se le dice al personaje → su respuesta, con su voz."""
    with rol94["lock"]:
        rol94["msgs"].append({"role": "user", "content": text})
        rol94["t"] = time.time()
        rol94["turns"] += 1
        msgs = [{"role": "system", "content": rol94["system"]}] + rol94["msgs"][-14:]
    try:
        raw = J.ai_chat(msgs, max_tokens=260)
    except J.AIError as e:
        J.reply(J.ai_error_reply(e), _ORIG[rol94["kind"]])
        return
    out, prog = (MV.tomas_parse(raw) if rol94["kind"] == "tomas" else (str(raw or "").strip(), 0))
    if not out:
        return
    with rol94["lock"]:
        rol94["msgs"].append({"role": "assistant", "content": out})
        rol94["progress"] = max(rol94["progress"], prog)
    J.push_chat("jarvis", f"**{rol94['name']}:** {out}", _ORIG[rol94["kind"]])
    _say_as(out, rol94["voice"], rol94["pitch"])
    if rol94["kind"] == "tomas" and prog >= 3:
        turns = rol94["turns"]
        rol_end(say=False)
        J.reply(f"¡Lo lograron! Tomás entendió después de {turns} {'intervención' if turns == 1 else 'intervenciones'}. "
                "Enseñarle a otro es una de las mejores formas de aprender.", _ORIG["tomas"])


_TOMAS_ON = re.compile(r"^(?:jarvis\s+)?(?:(?:activa|abre|pon|inicia|empieza|quiero)\s+(?:el\s+)?(?:modo\s+)?estudiante virtual|"
                       r"(?:trae|llama|invita|presenta)(?:me|nos|les)?\s+a\s+tomas|tomas tiene dudas|modo tomas|el estudiante virtual)"
                       r"(?:\s*(?:sobre|de|del|con|en|para|que no entiende|:)\s*(.+))?$")
_TOMAS_OFF = re.compile(r"\b(?:termina(?:mos)?|terminar|acaba|fin)\s+(?:con\s+)?(?:tomas|el estudiante virtual)\b|"
                        r"\b(?:adios|chao|chau|hasta luego)\s+tomas\b|\b(?:desactiva|cierra|quita|sal del)\s+(?:el\s+)?(?:modo\s+)?"
                        r"(?:estudiante virtual|tomas)\b")


def _m94_tomas_start(topic):
    if not _ai_ok():
        J.reply("Para el estudiante virtual necesito la IA conectada.", _ORIG["tomas"])
        return True
    topic = (topic or "").strip()
    key = MV.find_misconception(topic) if topic else None
    if not topic:
        key = __import__("random").choice(list(MV.MISCONCEPTIONS))
    m = MV.MISCONCEPTIONS.get(key) if key else None
    if m is None:
        try:
            m = MV.parse_custom(J.ai_chat([{"role": "user", "content": MV.tomas_custom_prompt(topic)}], max_tokens=300))
        except J.AIError:
            m = None
        if m is None:
            temas = ", ".join(v["tema"] for v in list(MV.MISCONCEPTIONS.values())[:6])
            J.reply(f"No encontré un error típico para «{topic}». Prueben con uno de estos: {temas}…", _ORIG["tomas"])
            return True
    rol_start("tomas", key or "otro", "Tomás", MV.tomas_prompt(m), "es-MX-JorgeNeural", "+18Hz", m)
    rol94["msgs"] += [{"role": "user", "content": "(Empieza la clase: di tu idea con tus palabras.)"},
                      {"role": "assistant", "content": m["abre"]}]
    J.reply(f"Les presento a Tomás, un estudiante virtual. Tiene una idea equivocada sobre {m['tema']}; su misión es explicarle "
            "hasta que entienda (sin solo darle la respuesta). Háblenle normalmente; para terminar digan «termina con Tomás».",
            _ORIG["tomas"])
    J.push_chat("jarvis", f"**Tomás:** {m['abre']}", _ORIG["tomas"])
    _say_as(m["abre"], "es-MX-JorgeNeural", "+18Hz")
    return True


_HIST_ON = re.compile(r"^(?:jarvis\s+)?(?:(?:haz|hagamos|quiero hacer)(?:le|les)?\s+una\s+entrevista\s+a|entrevista(?:r|mos)?\s+a|"
                      r"(?:quiero|queremos)\s+(?:hablar|conversar)\s+con|(?:trae|invita|llama)(?:me|nos|les)?\s+a|"
                      r"(?:habla|hablanos|hablame)\s+como|conversa(?:r|mos)?\s+con)\s+(.+)$")
_HIST_LIST = re.compile(r"\b(?:a )?(?:que|cuales) (?:matematicos|personajes) (?:puedo|podemos) (?:entrevistar|invitar|traer)\b|"
                        r"\bmatematicos (?:de la historia|para entrevistar)\b")
_HIST_OFF = re.compile(r"\b(?:termina(?:mos)?|terminar|acaba|fin de)\s+(?:la\s+)?entrevista\b|\b(?:sal|salir) del personaje\b")


def _m94_hist_list():
    names = [f["nombre"] for f in MV.FIGURES.values()]
    J.reply("Pueden entrevistar a: " + ", ".join(names[:-1]) + f" y {names[-1]}. Digan, por ejemplo, «entrevista a Hipatia».",
            _ORIG["historia"])
    return True


def _m94_hist_start(key):
    f = MV.FIGURES[key]
    if not _ai_ok():
        J.reply("Para la entrevista necesito la IA conectada.", _ORIG["historia"])
        return True
    first = f["nombre"].split()[0]
    rol_start("historia", key, f["nombre"], MV.figure_prompt(f), f["voz"], None, f)
    J.reply(f"Esta es una recreación con inteligencia artificial de {f['nombre']}: lo que diga se basa en lo que se sabe de su vida. "
            f"Pregúntenle lo que quieran; para terminar digan «gracias, {first}» o «termina la entrevista».", _ORIG["historia"])
    _rol_turn("Preséntate a la clase en dos frases (quién eres, dónde y cuándo viviste y por qué te recuerdan) y salúdalos.")
    rol94["turns"] = 0                                          # el saludo no cuenta como pregunta del curso
    return True


def _rol_bye(t):
    if rol94["kind"] == "tomas":
        return bool(_TOMAS_OFF.search(t))
    first = MV.plain(rol94["name"].split()[0])
    return bool(_HIST_OFF.search(t) or re.search(rf"\b(?:gracias|adios|chao|hasta luego)\s*,?\s+{re.escape(first)}\b", t)
                or re.fullmatch(rf"(?:muchas\s+)?gracias\s*,?\s*{re.escape(first)}(?:\s+.*)?", t))


# Órdenes cortas que siguen siendo para Jarvis aunque haya un personaje (las preguntas con «qué», «cómo»… son para él)
_ROL_PASS = {"abre", "abreme", "pon", "ponme", "sube", "subele", "baja", "bajale", "silencia", "pausa", "deten", "cierra", "apaga",
             "recuerdame", "reproduce", "quita", "activa", "desactiva", "alarma", "volumen", "temporizador"}


def _m94_roles(text, t):
    """Con un personaje activo, lo que no es una orden de Jarvis se le dice a él."""
    if not rol94["on"]:
        return False
    if time.time() - rol94["t"] > ROL_IDLE:
        rol_end(say=False)
        return False
    if _rol_bye(t):
        return rol_end()
    words = t.split()
    if words and words[0] in _ROL_PASS and len(words) <= 6:
        return False                                            # «abre youtube», «sube el volumen»…: órdenes de siempre
    if not _ai_ok():
        J.reply("Para seguir la conversación necesito la IA conectada.", _ORIG[rol94["kind"]])
        return True
    _rol_turn(text)
    return True


# ════════════════════════════════════════════════════════════════ 4. DEBATE ENTRE DOS IA
_DB_ON = re.compile(r"^(?:jarvis\s+)?(?:(?:haz|hagan|organiza|arma|prepara|pon|quiero)(?:me|nos|les)?\s+un\s+debate|"
                    r"debate(?:\s+entre\s+(?:dos\s+)?(?:ias?|inteligencias artificiales))?|que dos ias? debatan|debatan)"
                    r"\s*(?:sobre|acerca de|de|si|:)\s*(.+)$")
_DB_GO = re.compile(r"^(?:jarvis\s+)?(?:empieza|empiecen|comienza|arranca|inicia)\s+(?:el\s+)?debate$|^que empiece el debate$")
_DB_RES = re.compile(r"^(?:jarvis\s+)?(?:(?:muestra|dame|dime|ensena)(?:me|nos|les)?\s+)?(?:los\s+)?resultados(?:\s+del\s+debate)?$|"
                     r"^(?:cierra|termina) la (?:segunda )?votacion$")
_DB_OFF = re.compile(r"^(?:jarvis\s+)?(?:termina|cierra|acaba|cancela)\s+(?:el\s+)?debate$")


def db_public():
    d = db94["d"]
    if not d:
        return {"on": False}
    g = d.get("guion")
    return {"on": True, "afirmacion": d["afirmacion"], "fase": d["fase"], "listo": bool(g), "error": d.get("error", ""),
            "turnos": [{"lado": x["lado"], "quien": MV.DEBATERS[x["lado"]]["nombre"], "texto": x["texto"]} for x in (g or {}).get("turnos", [])],
            "cierre": g["cierre"] if g and d["fase"] == "fin" else "", "antes": MV.tally(d, "antes"), "despues": MV.tally(d, "despues"),
            "cambios": MV.changes(d), "celular": d.get("celular", False), "url": m94_vote_url() if d.get("celular") else "",
            "nombres": {k: v["nombre"] for k, v in MV.DEBATERS.items()}, "opciones": MV.CHOICE_TEXT}


def _db_emit():
    J.socketio.emit("db94", db_public())


def _m94_db_start(claim):
    if not _ai_ok():
        J.reply("Para el debate necesito la IA conectada.", _ORIG["debate"])
        return True
    d = MV.new_debate(claim)
    d["celular"] = bool(J.mobile_on())
    with db94["lock"]:
        db94["d"] = d
    J.open_window("/debate", "Debate")
    J.reply(f"Preparo un debate entre {MV.DEBATERS['favor']['nombre']} (a favor) y {MV.DEBATERS['contra']['nombre']} (en contra) "
            f"sobre «{d['afirmacion']}». " + ("Mientras tanto, voten desde el celular con el código de la pantalla: ¿están de acuerdo? "
                                              if d["celular"] else "") + "Cuando quieran, digan «empieza el debate».", _ORIG["debate"])

    def work():
        try:
            g = MV.parse_debate(J.ai_chat([{"role": "user", "content": MV.debate_prompt(d["afirmacion"])}], max_tokens=1400))
        except J.AIError as e:
            g, d["error"] = None, J.ai_error_reply(e)
        if g is None and not d.get("error"):
            d["error"] = "No pude armar el debate; prueben con otra afirmación."
        d["guion"] = g
        _db_emit()
        if d.get("error"):
            J.reply(d["error"], _ORIG["debate"])
    threading.Thread(target=work, daemon=True, name="debate").start()
    _db_emit()
    return True


def _db_wait_quiet(then):
    """Cuando Jarvis termine de hablar (todo el debate), sigue con `then`."""
    def go():
        time.sleep(1.0)
        for _ in range(900):
            if J.tts_queue.empty() and not J.tts_playing.is_set():
                break
            time.sleep(0.4)
        then()
    threading.Thread(target=go, daemon=True, name="debate-espera").start()


def _m94_db_go():
    d = db94["d"]
    if not d:
        return False
    if not d.get("guion"):
        J.reply("Todavía estoy preparando el debate; un momento." if not d.get("error") else d["error"], _ORIG["debate"])
        return True
    if d["fase"] != "antes":
        J.reply("El debate ya se hizo; digan «resultados» para ver cómo votaron.", _ORIG["debate"])
        return True
    d["fase"] = "debate"
    _db_emit()
    J.push_chat("jarvis", "\n\n".join(f"**{MV.DEBATERS[x['lado']]['nombre']}:** {x['texto']}" for x in d["guion"]["turnos"]), _ORIG["debate"])
    for x in d["guion"]["turnos"]:
        _say_as(x["texto"], MV.DEBATERS[x["lado"]]["voz"])

    def after():
        d["fase"] = "despues"
        _db_emit()
        J.reply("Fin del debate. " + ("Ahora voten otra vez desde el celular; cuando terminen, digan «resultados»." if d.get("celular")
                                      else "Digan «resultados» para escuchar el cierre."), _ORIG["debate"])
    _db_wait_quiet(after)
    return True


def _m94_db_results():
    d = db94["d"]
    if not d or not d.get("guion") or d["fase"] in ("antes", "debate"):
        return False
    d["fase"] = "fin"
    _db_emit()
    J.reply((MV.results_text(d) + " " if d.get("celular") else "") + d["guion"]["cierre"], _ORIG["debate"])
    return True


@J.app.route("/debate")
def m94_debate_page():
    from flask import render_template
    _m94_local()
    return render_template("debate94.html")


@J.app.route("/debate/estado")
def m94_debate_state():
    _m94_local()
    return db_public()


@J.app.route("/debate-qr.png")
def m94_debate_qr():
    import io

    import qrcode
    from flask import Response, abort
    _m94_local()
    d = db94["d"]
    if not d:
        abort(404)
    buf = io.BytesIO()
    qrcode.make(m94_vote_url(), box_size=10, border=2).save(buf, format="PNG")
    return Response(buf.getvalue(), mimetype="image/png", headers={"Cache-Control": "no-store"})


def m94_vote_url():
    d = db94["d"]
    return f"http://{J.lan_ip()}:{J.settings['mobile_port']}/db/{d['code']}" if d else ""


def _db_check(code):
    import secrets

    from flask import abort
    d = db94["d"]
    if not d or not secrets.compare_digest(str(code), d["code"]):
        abort(404)
    return d


@J.mobile_app.route("/db/<code>", methods=["GET"])
def m94_vote_page(code):
    from flask import render_template
    d = _db_check(code)
    return render_template("debate94_movil.html", code=d["code"], afirmacion=d["afirmacion"], opciones=MV.CHOICE_TEXT)


@J.mobile_app.route("/db/<code>/estado", methods=["GET"])
def m94_vote_state(code):
    d = _db_check(code)
    return {"fase": d["fase"]}


@J.mobile_app.route("/db/<code>/votar", methods=["POST"])
def m94_vote(code):
    from flask import request
    d = _db_check(code)
    data = request.get_json(silent=True) or {}
    with db94["lock"]:
        ok, msg = MV.vote(d, str(data.get("fase", "")), data.get("dev", ""), str(data.get("voto", "")))
    if ok:
        _db_emit()
    return {"ok": ok, "msg": msg}


def _m94_debate(text, t):
    if _DB_OFF.match(t) and db94["d"]:
        db94["d"] = None
        _db_emit()
        J.reply("Cerré el debate.", _ORIG["debate"])
        return True
    if db94["d"] and _DB_GO.match(t):
        return _m94_db_go()
    if db94["d"] and _DB_RES.match(t):
        return _m94_db_results()
    m = _DB_ON.match(t)
    if m:
        claim = re.split(r"(?i)\b(?:sobre|acerca de|si)\s+|:\s*", text, maxsplit=1)[-1]
        claim = re.sub(r"(?i)^(?:(?:si|que|de|acerca de)\s+)+", "", claim).strip(" .¿?¡!") or m.group(1)
        return _m94_db_start(claim)
    return False


# ════════════════════════════════════════════════════════════════ 5. FRACTALES
_FR_ON = re.compile(r"^(?:jarvis\s+)?(?:(?:muestra|muestrame|muestrales|abre|abreme|pon|ponme|ensename|ensenales|vamos a ver|quiero ver)\s+)?"
                    r"(?:los\s+|el\s+|un\s+|una\s+)?(?:fractales?|conjunto de mandelbrot|mandelbrot|conjuntos? de julia|"
                    r"triangulo de sierpinski|sierpinski|juego del caos|copo de (?:nieve de )?koch|curva de koch)"
                    r"(?:\s+(?:de|del)\s+(.+))?$")
_FR_CMD = [(re.compile(r"^(?:acercate|acercate mas|mas cerca|zoom|haz zoom|entra|entra mas|sigue entrando)$"), "zoom_in"),
           (re.compile(r"^(?:alejate|mas lejos|sal|aleja)$"), "zoom_out"),
           (re.compile(r"^(?:otro lugar|llevame a otro lugar|cambia de lugar|otra parte|otra zona)$"), "poi"),
           (re.compile(r"^(?:siguiente nivel|un nivel mas|otro nivel|otro paso|siguiente paso|mas niveles)$"), "next"),
           (re.compile(r"^(?:otra vez|reinicia|desde el principio|vuelve a empezar)$"), "reset"),
           (re.compile(r"^(?:explicame|explicanos|explicales|que es esto|que estamos viendo|explica este fractal)$"), "explain")]
_FR_MODE = re.compile(r"^(?:cambia a|pasa a|muestra|ahora)\s+(?:el\s+|los\s+|la\s+)?(mandelbrot|julia|sierpinski|koch|copo|caos)")


def fr_active():
    return time.time() - fr94["seen"] < 15


def _fr_send(op, mode=None):
    J.socketio.emit("fr94", {"op": op, "mode": mode or fr94["mode"]})


def _fr_explain(mode):
    J.reply(MV.FRACTALS[mode]["dice"], _ORIG["fractal"])


def _m94_fractal(text, t):
    m = _FR_ON.match(t)
    if m:
        mode = MV.find_fractal(t) or "mandelbrot"
        fr94.update(mode=mode, seen=time.time())
        J.open_window(f"/fractales?modo={mode}", "Fractales")
        _fr_explain(mode)
        return True
    if not fr_active():
        return False
    mm = _FR_MODE.match(t)
    if mm:
        mode = MV.find_fractal(mm.group(1)) or "mandelbrot"
        fr94["mode"] = mode
        _fr_send("mode", mode)
        _fr_explain(mode)
        return True
    for rx, op in _FR_CMD:
        if rx.match(t):
            if op == "explain":
                _fr_explain(fr94["mode"])
            else:
                _fr_send(op)
                J.reply({"zoom_in": "Me acerco.", "zoom_out": "Me alejo.", "poi": "Vamos a otro lugar.", "next": "Un nivel más.",
                         "reset": "Desde el principio."}[op], _ORIG["fractal"])
            return True
    return False


@J.app.route("/fractales")
def m94_fractal_page():
    from flask import render_template, request
    _m94_local()
    mode = request.args.get("modo", "mandelbrot")
    return render_template("fractales94.html", modo=mode if mode in MV.FRACTALS else "mandelbrot",
                           nombres={k: v["nombre"] for k, v in MV.FRACTALS.items()})


@J.socketio.on("fr94_alive")
def m94_fr_alive(data=None):
    fr94["seen"] = time.time()
    mode = str((data or {}).get("mode", ""))
    if mode in MV.FRACTALS:
        fr94["mode"] = mode
    return {"ok": True}


@J.socketio.on("fr94_explain")
def m94_fr_explain(data=None):
    mode = str((data or {}).get("mode", fr94["mode"]))
    if mode in MV.FRACTALS:
        fr94["mode"] = mode
        _fr_explain(mode)


# ════════════════════════════════════════════════════════════════ VOZ
def maravillas94_voice(text, t):
    """Va temprano en process_command: con un personaje activo, lo que se diga es para él."""
    if _m94_roles(text, t):
        return True
    if _HIST_LIST.search(t):
        return _m94_hist_list()
    m = _TOMAS_ON.match(t)
    if m:
        return _m94_tomas_start(m.group(1) or "")
    m = _HIST_ON.match(t)
    if m:
        key = MV.find_figure(m.group(1))
        if key:
            return _m94_hist_start(key)
        if re.search(r"\b(?:matematic|cientific|historia)\w*\b", t):
            return _m94_hist_list()
    for fn in (_m94_debate, _m94_fractal, _m94_sound):
        if fn(text, t):
            return True
    return False


__all__ = ["ROL_IDLE", "rol94", "db94", "fr94", "rol_start", "rol_end", "db_public", "m94_debate_page", "m94_debate_state",
           "m94_debate_qr", "m94_vote_url", "m94_vote_page", "m94_vote_state", "m94_vote", "fr_active", "m94_fractal_page",
           "m94_fr_alive", "m94_fr_explain", "maravillas94_voice"]
