"""12.95: laboratorio espacial, búsqueda del tesoro con QR, hologramas en pirámide, micro:bit/Arduino en vivo, música con
matemáticas, «¿Quién quiere ser matemático?» y laboratorio de datos reales. La lógica pura está en estelar.py.
"""
import base64
import collections
import io
import json
import os
import re
import secrets
import threading
import time
import urllib.parse

from nucleo import J
import estelar as ES

_O = {"esp": "ESPACIO", "tq": "TESORO", "holo": "HOLOGRAMA", "sen": "SENSORES", "mus": "MÚSICA", "qq": "CONCURSO", "dat": "DATOS"}


def _es95_local():
    from flask import abort, request
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)


def _es95_qr_data(url):
    import qrcode
    buf = io.BytesIO()
    qrcode.make(url, box_size=8, border=2).save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def _es95_lan(path):
    return f"http://{J.lan_ip()}:{J.settings['mobile_port']}{path}"


def _es95_browser(path):
    """Para imprimir: en el navegador de siempre (tiene «Imprimir»)."""
    import webbrowser
    webbrowser.open(J.URL + path)


def _es95_json(url):
    return json.loads(J._get_text(url, timeout=8))


def _es95_n(word):
    w = {"dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10}
    return int(word) if str(word).isdigit() else w.get(str(word), 0)


# ════════════════════════════════════════════════════════════════ 1. LABORATORIO ESPACIAL
_iss = {"data": None, "t": 0.0, "err": ""}


def es95_iss():
    """La posición de la Estación (se pregunta a internet como mucho cada 4 s)."""
    if time.time() - _iss["t"] < 4 and _iss["data"]:
        return _iss["data"]
    for url in (ES.ISS_URL, ES.ISS_URL_2):
        try:
            d = ES.iss_parse(_es95_json(url))
        except Exception as e:                                   # noqa: BLE001
            _iss["err"] = str(e)
            continue
        if d:
            d.update(ES.iss_facts(d))
            _iss.update(data=d, t=time.time(), err="")
            return d
    return None


@J.app.route("/espacio")
def es95_space_page():
    from flask import render_template
    _es95_local()
    return render_template("espacio95.html", bodies={k: [n, g] for k, (n, g) in ES.BODIES.items()},
                           mars_days=round(ES.hohmann_days()), mars_au=round(ES.earth_mars_au(), 3),
                           mars_light=round(ES.light_minutes(ES.earth_mars_au()), 1), cali=list(ES.CALI))


@J.app.route("/espacio/iss")
def es95_space_iss():
    _es95_local()
    d = es95_iss()
    return d or {"error": "No pude saber dónde está la Estación: revisa el internet."}


_ESP_OPEN = re.compile(r"\b(?:abre|muestra(?:me|nos|les)?|pon(?:me|nos)?|vamos al)\s+(?:el\s+)?laboratorio espacial\b|^laboratorio espacial$|"
                       r"\b(?:donde|por donde) (?:esta|va|anda|pasa) (?:ahora\s+)?la estacion espacial\b|"
                       r"\b(?:muestra(?:me|nos|les)?|sigue|rastrea) la estacion espacial\b")
_ESP_WEIGHT = re.compile(r"\bcuanto (?:pesaria|pesarias|pesariamos|pesarian|pesaria yo|pesa(?:ria)? una persona|pesa algo)\b|\bmi peso en\b")
_ESP_TRIP = re.compile(r"\bcuanto (?:tarda|dura|se demora|demora|tiempo dura|tiempo tarda)\s+(?:un |el )?viaje (?:a|hasta) marte\b|"
                       r"\bcuanto se (?:tarda|demora) (?:en )?llegar a marte\b")
_ESP_LIGHT = re.compile(r"\bcuanto (?:tarda|se demora|demora)\s+(?:la luz|un mensaje|una senal|la senal|un correo|una llamada)"
                        r"\s+(?:en llegar\s+)?(?:desde|de|a|hasta)\s+marte\b")


def _es95_space(text, t):
    if _ESP_OPEN.search(t):
        J.open_window("/espacio", "Laboratorio espacial")
        d = es95_iss()
        if d:
            J.reply(f"Ahí está la Estación Espacial Internacional: va a unos {d['alt']:.0f} km de altura y a {d['vel']:,.0f} km/h "
                    f"(¡{d['km_s']:.1f} km cada segundo!). Da una vuelta a la Tierra cada {d['periodo_min']:.0f} minutos: unas "
                    f"{d['vueltas_dia']:.0f} vueltas al día. Ahora está a {d['a_cali_km']:,.0f} km de Cali.".replace(",", "."), _O["esp"])
        else:
            J.reply("Abrí el laboratorio espacial; la Estación aparece cuando haya internet. Mientras tanto, prueben el peso en "
                    "otros planetas y el viaje a Marte.", _O["esp"])
        return True
    if _ESP_WEIGHT.search(t):
        body = ES.find_body(t) or "marte"
        m = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:kilos|kilogramos|kg|kilo)\b", t)
        mass = float(m.group(1).replace(",", ".")) if m else 50.0
        w = ES.weight_on(mass, body)
        J.reply(f"En {w['cuerpo']}, una masa de {mass:g} kg pesa {w['newtons']:.0f} newtons (en la Tierra serían "
                f"{mass * 9.81:.0f}). Se sentiría como cargar {w['kg_tierra']:.1f} kg aquí. La masa es la misma; lo que cambia "
                f"es la gravedad: {ES.BODIES[body][1]} m/s² contra 9,81.".replace(".", ","), _O["esp"])
        return True
    if _ESP_TRIP.search(t):
        J.reply(f"Por la ruta más económica (una órbita de transferencia de Hohmann), unos {ES.hohmann_days():.0f} días: casi "
                "8 meses y medio. Sale de la tercera ley de Kepler: el viaje es media vuelta de una elipse que toca la órbita de "
                "la Tierra y la de Marte. Y solo se puede salir cada 26 meses, cuando los planetas quedan bien alineados.", _O["esp"])
        return True
    if _ESP_LIGHT.search(t):
        au = ES.earth_mars_au()
        J.reply(f"Hoy Marte está a unas {au:.2f} unidades astronómicas, unos {au * 149.6:.0f} millones de km. La luz (y cualquier "
                f"mensaje de radio) tarda unos {ES.light_minutes(au):.1f} minutos en llegar. Según dónde estén los planetas, va "
                "de unos 3 a unos 22 minutos: por eso los robots en Marte no se manejan en tiempo real. (Cálculo aproximado, con "
                "órbitas circulares.)".replace(".", ",", 2), _O["esp"])
        return True
    return False


# ════════════════════════════════════════════════════════════════ 2. BÚSQUEDA DEL TESORO
tq95 = {"h": None, "lock": threading.Lock()}


def _tq_path():
    return os.path.join(J.CONFIG_DIR, "tesoro95.json")


def _tq_save():
    try:
        with open(_tq_path() + ".tmp", "w", encoding="utf-8") as f:
            json.dump(tq95["h"], f, ensure_ascii=False)
        os.replace(_tq_path() + ".tmp", _tq_path())
    except OSError:
        pass


def _tq_load():
    if tq95["h"] is None:
        try:
            with open(_tq_path(), encoding="utf-8") as f:
                h = json.load(f)
            if isinstance(h, dict) and h.get("estaciones") and not h.get("fin"):
                tq95["h"] = h
        except (OSError, ValueError):
            pass
    return tq95["h"]


def tq_public():
    h = _tq_load()
    if not h:
        return {"on": False}
    return {"on": True, "tema": h["tema"], "tabla": ES.board(h), "n": len(h["estaciones"]), "fin": bool(h.get("fin"))}


def _tq_emit():
    J.socketio.emit("tq95", tq_public())


_TQ_NEW = re.compile(r"\b(?:prepara|crea|organiza|arma|haz|hazme|preparame)\s+(?:una\s+)?busqueda del tesoro\b(.*)$")
_TQ_PRINT = re.compile(r"\b(?:imprime|imprimir|muestra|abre|dame)\s+(?:las\s+)?tarjetas del tesoro\b|\btarjetas de la busqueda\b")
_TQ_BOARD = re.compile(r"\b(?:muestra|abre|pon)(?:me|nos|les)?\s+(?:el\s+)?(?:tablero|marcador|puntaje)\s+del tesoro\b|"
                       r"\bcomo va la busqueda del tesoro\b")
_TQ_END = re.compile(r"\b(?:termina|cierra|acaba|finaliza)\s+(?:la\s+)?busqueda del tesoro\b")


def _tq_create(text, t, rest):
    if not J.state.get("ai") == "ok":
        J.reply("Para escribir los problemas del tesoro necesito la IA conectada.", _O["tq"])
        return True
    tema = re.split(r"\b(?:con|para|lugares|en los lugares)\b", re.sub(r"^\s*(?:de|sobre)\s+", "", rest))[0].strip(" ,.") or "repaso de matemáticas"
    m = re.search(r"\bcon\s+(\d+|tres|cuatro|cinco|seis|siete|ocho|nueve|diez)\s+(?:estaciones|pistas|tarjetas|problemas)\b", t)
    n = max(3, min(10, _es95_n(m.group(1)) if m else 6))
    m = re.search(r"\b(\d+|dos|tres|cuatro|cinco|seis|siete|ocho)\s+equipos\b", t)
    teams = max(2, min(8, _es95_n(m.group(1)) if m else 4))
    m = re.search(r"(?i)\blugares\s*:?\s*(.+)$", text)
    places = [p.strip(" .") for p in re.split(r",|\by\b", m.group(1))] if m else []
    grado = ""
    gm = J._COURSE_IN.search(t) if hasattr(J, "_COURSE_IN") else None
    if gm:
        grado = J._resolve_course(gm.group(1)) or ""
    J.reply(f"Preparo una búsqueda del tesoro de {tema} con {n} estaciones y {teams} equipos; dame un momento.", _O["tq"])

    def work():
        try:
            probs = ES.parse_problems(J.ai_chat([{"role": "user", "content": ES.hunt_prompt(tema, n + 2, grado)}], max_tokens=1800), n)
        except J.AIError as e:
            J.reply(J.ai_error_reply(e), _O["tq"])
            return
        if len(probs) < 3:
            J.reply("No me salieron problemas que pudiera comprobar; intentemos con otro tema.", _O["tq"])
            return
        with tq95["lock"]:
            tq95["h"] = ES.new_hunt(tema, probs, places, teams)
            _tq_save()
        phone = J.mobile_on()
        _es95_browser("/tesoro/tarjetas")
        J.open_window("/tesoro", "Búsqueda del tesoro")
        J.reply(f"¡Listo! {len(probs)} tarjetas para imprimir (se abrieron en el navegador). Escóndanlas: cada una dice dónde va"
                + (". Los lugares los escribí como «tarjeta número 1, 2…»: pongan el número en el sitio donde la escondan"
                   if not places else "") + ". Cada equipo escanea con el celular, resuelve y recibe la pista de su siguiente "
                "lugar; cada equipo empieza en una estación distinta. En el tablero se ve quién va adelante."
                + ("" if phone else " Ojo: el panel del celular está apagado, actívalo para que los códigos funcionen."), _O["tq"])
        _tq_emit()
    threading.Thread(target=work, daemon=True, name="tesoro").start()
    return True


def _es95_treasure(text, t):
    m = _TQ_NEW.search(t)
    if m:
        return _tq_create(text, t, m.group(1))
    h = _tq_load()
    if _TQ_PRINT.search(t):
        if not h:
            J.reply("No hay una búsqueda del tesoro preparada. Di, por ejemplo, «prepara una búsqueda del tesoro de fracciones».", _O["tq"])
            return True
        _es95_browser("/tesoro/tarjetas")
        J.reply("Abrí las tarjetas en el navegador para imprimirlas.", _O["tq"])
        return True
    if _TQ_BOARD.search(t) and h:
        J.open_window("/tesoro", "Búsqueda del tesoro")
        top = ES.board(h)[0]
        J.reply(f"Va adelante {top['nombre']}, con {top['hechas']} de {top['total']} estaciones.", _O["tq"])
        return True
    if _TQ_END.search(t) and h:
        with tq95["lock"]:
            h["fin"] = time.time()
            _tq_save()
        rows = ES.board(h)
        J.reply("Terminó la búsqueda del tesoro. " + "; ".join(f"{i + 1}.º {r['nombre']} ({r['hechas']} de {r['total']})"
                                                               for i, r in enumerate(rows[:3])) + ".", _O["tq"])
        _tq_emit()
        tq95["h"] = None
        return True
    return False


@J.app.route("/tesoro")
def es95_tq_page():
    from flask import render_template
    _es95_local()
    return render_template("tesoro95.html")


@J.app.route("/tesoro/estado")
def es95_tq_state():
    _es95_local()
    return tq_public()


@J.app.route("/tesoro/tarjetas")
def es95_tq_cards():
    from flask import abort, render_template
    _es95_local()
    h = _tq_load()
    if not h:
        abort(404)
    cards = [{"n": s["id"] + 1, "lugar": s["lugar"], "qr": _es95_qr_data(_es95_lan(f"/tq/{h['code']}/{s['token']}"))}
             for s in h["estaciones"]]
    starts = {t["nombre"]: h["estaciones"][t["inicio"]]["lugar"] for t in h["equipos"]}
    return render_template("tesoro95_tarjetas.html", tema=h["tema"], cards=cards, starts=starts,
                           respuestas=[(s["id"] + 1, s["texto"]) for s in h["estaciones"]])


def _tq_station(code, token):
    from flask import abort
    h = _tq_load()
    if not h or h.get("fin") or not secrets.compare_digest(str(code), h["code"]):
        abort(404)
    st = ES.station_by_token(h, token)
    if st is None:
        abort(404)
    return h, st


@J.mobile_app.route("/tq/<code>/<token>", methods=["GET"])
def es95_tq_phone(code, token):
    from flask import render_template
    h, st = _tq_station(code, token)
    return render_template("tesoro95_movil.html", code=code, token=token, n=st["id"] + 1, problema=st["problema"],
                           equipos=[t["nombre"] for t in h["equipos"]], tema=h["tema"])


@J.mobile_app.route("/tq/<code>/<token>/responder", methods=["POST"])
def es95_tq_answer(code, token):
    from flask import request
    h, st = _tq_station(code, token)
    d = request.get_json(silent=True) or {}
    try:
        team = int(d.get("equipo", -1))
    except (TypeError, ValueError):
        team = -1
    with tq95["lock"]:
        res = ES.submit(h, team, token, str(d.get("respuesta", ""))[:40])
        _tq_save()
    _tq_emit()
    return res


# ════════════════════════════════════════════════════════════════ 3. HOLOGRAMA EN PIRÁMIDE
_HOLO = re.compile(r"\bholograma(?:s)?\s+(?:de(?:l| la| una| un| los| las)?\s+)?(\w+)|\b(?:modo\s+)?hologramas? de geometria\b|"
                   r"\bpiramide holografica\b|\bplantilla (?:de|para) (?:la|el) (?:piramide|holograma)\b")


def _es95_holo(text, t):
    m = _HOLO.search(t)
    if not m:
        return False
    solid = ES.find_solid(t)
    if m.group(1) and not solid and not re.search(r"geometria|piramide|plantilla", t):
        return False                                             # «muestra el holograma» a secas es el rostro de Jarvis
    if re.search(r"\bplantilla\b", t):
        _es95_browser("/holograma/plantilla")
        J.reply("Abrí la plantilla de la pirámide para imprimir (a tamaño real). Se calcan cuatro trapecios en acetato o en la "
                "tapa de una caja de CD, se pegan y la punta pequeña va hacia abajo, sobre el centro de la pantalla.", _O["holo"])
        return True
    J.open_window(f"/holograma?solido={solid or 'cubo'}", "Holograma")
    J.reply("Pongan la pirámide de acetato con la punta hacia abajo justo en el centro de la imagen y apaguen la luz: el sólido "
            "flota en el aire. Para hacerlo en los celulares, que escaneen el código de la esquina. «Plantilla de la pirámide» "
            "abre el molde para imprimir.", _O["holo"])
    return True


@J.app.route("/holograma")
def es95_holo_page():
    from flask import render_template, request
    _es95_local()
    solid = request.args.get("solido", "cubo")
    return render_template("holograma95.html", solido=solid if solid in ES.SOLIDS else "cubo", movil=False,
                           qr=_es95_qr_data(_es95_lan("/holo")) if J.mobile_on() else "")


@J.mobile_app.route("/holo", methods=["GET"])
def es95_holo_phone():
    from flask import render_template, request
    solid = request.args.get("solido", "cubo")
    return render_template("holograma95.html", solido=solid if solid in ES.SOLIDS else "cubo", movil=True, qr="")


@J.app.route("/holograma/plantilla")
def es95_holo_template():
    from flask import render_template
    _es95_local()
    sizes = {k: dict(v, lado=round(ES.trapezoid_side(v["base"], v["arriba"], v["alto"]), 1)) for k, v in ES.PYRAMID.items()}
    return render_template("holograma95_plantilla.html", sizes=sizes)


# ════════════════════════════════════════════════════════════════ 4. MICRO:BIT Y ARDUINO
sen95 = {"on": False, "port": "", "name": "", "buf": collections.deque(maxlen=4000), "seq": 0, "err": "", "thread": None,
         "stop": threading.Event(), "t0": 0.0}


def _sen_ports():
    from serial.tools import list_ports
    return [(p.device, p.vid, p.description or "") for p in list_ports.comports()]


def _sen_loop(port):
    import serial
    try:
        ser = serial.Serial(port, 115200, timeout=1)
    except Exception as e:                                       # noqa: BLE001
        sen95.update(on=False, err=f"No pude abrir {port}: {e}")
        return
    sen95["t0"] = time.time()
    try:
        while not sen95["stop"].is_set():
            try:
                raw = ser.readline()
            except Exception as e:                               # noqa: BLE001  (se desconectó la placa)
                sen95["err"] = f"Se perdió la conexión con la placa: {e}"
                break
            vals = ES.parse_line(raw.decode("utf-8", "replace"))
            if vals:
                sen95["seq"] += 1
                sen95["buf"].append({"seq": sen95["seq"], "t": round(time.time() - sen95["t0"], 2), "v": vals})
    finally:
        try:
            ser.close()
        except Exception:                                        # noqa: BLE001
            pass
        sen95["on"] = False


def sen_connect():
    if sen95["on"]:
        return True, f"Ya estoy leyendo {sen95['name']} en {sen95['port']}."
    try:
        ports = _sen_ports()
    except ImportError:
        return False, "Me falta la librería para el puerto USB (pyserial)."
    port, name = ES.pick_port(ports)
    if not port:
        return False, f"No pude conectar: {name}. Conecta el micro:bit o el Arduino con el cable USB (de datos, no solo de carga)."
    sen95["stop"].clear()
    sen95.update(on=True, port=port, name=name, err="", seq=0)
    sen95["buf"].clear()
    sen95["thread"] = threading.Thread(target=_sen_loop, args=(port,), daemon=True, name="sensores")
    sen95["thread"].start()
    return True, f"Conectado a {name} en {port}."


def sen_disconnect():
    sen95["stop"].set()
    sen95["on"] = False


_SEN_ON = re.compile(r"\b(?:conecta|lee|leer|usa|abre)\s+(?:el\s+|la\s+|mi\s+)?(?:micro\W?bit|arduino|placa|sensores? de la placa)\b|"
                     r"\b(?:muestra|abre)(?:me|nos|les)?\s+(?:los\s+)?sensores\b|\blaboratorio de sensores\b")
_SEN_OFF = re.compile(r"\b(?:desconecta|suelta|cierra)\s+(?:el\s+|la\s+)?(?:micro\W?bit|arduino|placa|sensores)\b")
_SEN_CODE = re.compile(r"\b(?:programa|codigo)\s+(?:para|del|de la|de el)\s+(?:el\s+|la\s+)?(?:micro\W?bit|arduino|placa)\b")


def _es95_sensors(text, t):
    if _SEN_OFF.search(t):
        sen_disconnect()
        J.reply("Listo, solté la placa.", _O["sen"])
        return True
    if _SEN_CODE.search(t):
        J.open_window("/sensores?codigo=1", "Sensores en vivo")
        J.reply("Abrí el programa que hay que cargarle a la placa: para el micro:bit, en makecode.microbit.org; para el Arduino, "
                "en el IDE de Arduino.", _O["sen"])
        return True
    if _SEN_ON.search(t):
        ok, msg = sen_connect()
        J.open_window("/sensores" + ("" if ok else "?codigo=1"), "Sensores en vivo")
        J.reply(msg + (" Los datos aparecen en la gráfica en vivo; con «ajustar» buscamos la función que los describe."
                       if ok else " Mientras tanto abrí el programa que hay que cargarle."), _O["sen"])
        return True
    return False


@J.app.route("/sensores")
def es95_sen_page():
    from flask import render_template, request
    _es95_local()
    return render_template("sensores95.html", codigo=request.args.get("codigo") == "1", microbit=ES.MICROBIT_CODE,
                           arduino=ES.ARDUINO_CODE)


@J.app.route("/sensores/datos")
def es95_sen_data():
    from flask import request
    _es95_local()
    try:
        since = int(request.args.get("desde", "0"))
    except ValueError:
        since = 0
    return {"on": sen95["on"], "placa": sen95["name"], "puerto": sen95["port"], "error": sen95["err"],
            "datos": [x for x in list(sen95["buf"]) if x["seq"] > since][-800:], "seq": sen95["seq"]}


@J.app.route("/sensores/conectar", methods=["POST"])
def es95_sen_connect():
    _es95_local()
    ok, msg = sen_connect()
    return {"ok": ok, "msg": msg}


# ════════════════════════════════════════════════════════════════ 5. MÚSICA CON MATEMÁTICAS
_MUS = re.compile(r"\b(?:toca(?:me|nos|les)?|pon(?:me|nos)?|reproduce|escuchemos|abre)\s+(?:la\s+)?(?:musica|melodia|cancion)\s+"
                  r"(?:de\s+(?:los\s+numeros\s+|la\s+sucesion\s+de\s+|las\s+)?|del\s+)(.+)$|\bmusica (?:con )?matematica(?:s)?\b|"
                  r"\b(?:las\s+)?proporciones de pitagoras(?: en la musica)?\b|\bmonocordio\b")
_MUS_SAY = {"pi": "Cada dígito de π es una nota (el 0 es do, el 1 re, el 2 mi…). π nunca se repite: su melodía tampoco.",
            "e": "Cada dígito del número e es una nota. Como π, sus decimales no se repiten nunca.",
            "fibonacci": "Cada número de Fibonacci, en su residuo al dividir entre 8, elige la nota: aparece un patrón que se repite "
                         "(los residuos de Fibonacci son periódicos).",
            "primos": "Cada número primo da una nota y la distancia hasta el siguiente primo da la duración: escuchen cómo los "
                      "primos se van separando.",
            "pitagoras": "Pitágoras descubrió que la música es proporción: con la mitad de la cuerda suena la octava (2:1), con dos "
                         "tercios la quinta (3:2) y con tres cuartos la cuarta (4:3). Toquen cada intervalo y miren la cuerda."}


def _es95_music(text, t):
    m = _MUS.search(t)
    if not m:
        return False
    mode = ES.find_music(t) or "pi"
    if m.group(1) and not ES.find_music(m.group(1)):
        return False                                             # «pon la música de Shakira»: no es esto
    J.open_window(f"/musica?modo={mode}", "Música con matemáticas")
    J.reply(_MUS_SAY[mode], _O["mus"])
    return True


@J.app.route("/musica")
def es95_music_page():
    from flask import render_template, request
    _es95_local()
    mode = request.args.get("modo", "pi")
    return render_template("musica95.html", modo=mode if mode in ES.MUSIC_MODES else "pi", pi=ES.pi_digits(600),
                           e=ES.e_digits(600), fib=[str(x) for x in ES.fibonacci(80)], primos=ES.primes(150),
                           pitagoras=ES.PYTHAGORAS)


# ════════════════════════════════════════════════════════════════ 6. ¿QUIÉN QUIERE SER MATEMÁTICO?
qq95 = {"g": None, "lock": threading.Lock()}


def qq_public():
    g = qq95["g"]
    if not g:
        return {"on": False}
    q = g["preguntas"][g["i"]] if g["preguntas"] else None
    reveal = g["estado"] in ("bien", "fin_mal", "ganador", "retiro")
    return {"on": True, "tema": g["tema"], "i": g["i"], "n": len(g["preguntas"]), "estado": g["estado"], "escalera": ES.LADDER,
            "seguras": sorted(ES.SAFE), "pregunta": q["pregunta"] if q else "", "opciones": q["opciones"] if q else [],
            "ocultas": g["ocultas"], "elegida": g["elegida"], "correcta": q["correcta"] if q and reveal else None,
            "explicacion": q["explicacion"] if q and reveal else "", "ayudas": g["ayudas"], "publico": ES.audience_tally(g),
            "publico_abierto": g["publico_abierto"], "pista": g.get("pista", ""),
            "qr": _es95_qr_data(_es95_lan(f"/qq/{g['code']}")) if g["publico_abierto"] else ""}


def _qq_emit():
    J.socketio.emit("qq95", qq_public())


_QQ_NEW = re.compile(r"\b(?:juguemos|vamos a jugar|juega|inicia|empieza|abre|pon)\s+(?:a\s+)?(?:el\s+)?(?:concurso\s+(?:de\s+)?)?"
                     r"quien quiere ser matematico\b(.*)$|\bconcurso (?:de matematicas )?(?:tipo|como el del?) millonario\b(.*)$")


def _qq_start(t, rest):
    if J.state.get("ai") != "ok":
        J.reply("Para escribir las preguntas del concurso necesito la IA conectada.", _O["qq"])
        return True
    tema = re.split(r"\b(?:para|con)\b", re.sub(r"^\s*(?:de|sobre)\s+", "", rest or ""))[0].strip(" ,.") or "matemáticas de repaso"
    gm = J._COURSE_IN.search(t) if hasattr(J, "_COURSE_IN") else None
    grado = (J._resolve_course(gm.group(1)) or "") if gm else ""
    J.reply(f"¡Bienvenidos a «¿Quién quiere ser matemático?»! Preparo diez preguntas de {tema}; un momento.", _O["qq"])

    def work():
        try:
            qs = ES.parse_quiz(J.ai_chat([{"role": "user", "content": ES.quiz_prompt(tema, grado)}], max_tokens=2600))
        except J.AIError as e:
            J.reply(J.ai_error_reply(e), _O["qq"])
            return
        if len(qs) < 5:
            J.reply("No me salieron suficientes preguntas comprobadas; probemos con otro tema.", _O["qq"])
            return
        with qq95["lock"]:
            qq95["g"] = ES.new_quiz(tema, qs)
        J.open_window("/concurso", "¿Quién quiere ser matemático?")
        _qq_emit()
        _qq_read_question()
    threading.Thread(target=work, daemon=True, name="concurso").start()
    return True


def _qq_read_question():
    g = qq95["g"]
    q = g["preguntas"][g["i"]]
    opts = ". ".join(f"{'ABCD'[i]}: {o}" for i, o in enumerate(q["opciones"]) if i not in g["ocultas"])
    J.reply(f"Pregunta {g['i'] + 1}, por {ES.LADDER[g['i']]:,} puntos. {q['pregunta']} {opts}.".replace(",", "."), _O["qq"])


def _qq_hint():
    g = qq95["g"]
    q = g["preguntas"][g["i"]]
    try:
        raw = J.ai_chat([{"role": "system", "content": "Eres Jarvis y te llaman como comodín en un concurso de matemáticas de "
                                                       "colegio. Da UNA pista corta (máx. 2 frases) que ayude a razonar, sin decir "
                                                       "la letra ni la respuesta exacta."},
                         {"role": "user", "content": f"Pregunta: {q['pregunta']} Opciones: {q['opciones']}. Correcta: "
                                                     f"{q['opciones'][q['correcta']]}. Explicación: {q['explicacion']}"}],
                        max_tokens=120)
        hint = str(raw or "").strip()
    except J.AIError:
        hint = ""
    if not hint or q["opciones"][q["correcta"]].lower() in hint.lower():
        wrong = [i for i in range(4) if i != q["correcta"] and i not in g["ocultas"]]
        hint = f"Mmm… yo no iría por la {'ABCD'[wrong[0]]}." if wrong else "Confíen en su procedimiento."
    g["pista"] = hint
    return hint


def qq_do(op, idx=None):
    """Lo mismo por voz o con los botones de la página. → texto para decir (o "")."""
    g = qq95["g"]
    if not g:
        return ""
    with qq95["lock"]:
        if op == "responder" and g["estado"] == "pregunta" and idx is not None and idx not in g["ocultas"]:
            g["publico_abierto"] = False
            _st, txt = ES.answer(g, idx)
            q = g["preguntas"][g["i"]]
            txt += (f" {q['explicacion']}" if q["explicacion"] else "")
            if g["estado"] == "bien":
                txt += " Digan «siguiente» para la próxima pregunta, o «nos retiramos» para quedarse con lo que llevan."
        elif op == "5050" and g["ayudas"]["5050"] and g["estado"] == "pregunta":
            g["ayudas"]["5050"] = False
            g["ocultas"] = ES.fifty(g["preguntas"][g["i"]])
            txt = "Comodín cincuenta-cincuenta: quedan " + " y ".join("ABCD"[i] for i in range(4) if i not in g["ocultas"]) + "."
        elif op == "publico" and g["ayudas"]["publico"] and g["estado"] == "pregunta":
            g["ayudas"]["publico"] = False
            g["publico_abierto"] = True
            J.mobile_on()
            txt = "¡Pregunta al público! Voten desde el celular con el código de la pantalla."
        elif op == "jarvis" and g["ayudas"]["jarvis"] and g["estado"] == "pregunta":
            g["ayudas"]["jarvis"] = False
            txt = "Llamada a Jarvis… " + _qq_hint()
        elif op == "siguiente" and ES.next_question(g):
            txt = ""
        elif op == "retiro" and g["estado"] == "pregunta":
            txt = f"Se retiran con {ES.walk_away(g):,} puntos. ¡Muy bien jugado!".replace(",", ".")
        else:
            return ""
    _qq_emit()
    if op == "siguiente":
        _qq_read_question()
        return ""
    return txt


_QQ_5050 = re.compile(r"\b(?:cincuenta (?:y )?cincuenta|50 50|comodin del (?:cincuenta|50))\b")
_QQ_PUB = re.compile(r"\b(?:pregunta|preguntemos|preguntale)\s+al publico\b|\bayuda del publico\b|\bcomodin del publico\b")
_QQ_CALL = re.compile(r"\b(?:llama|llamemos|llamada)\s+(?:a\s+)?jarvis\b|\bcomodin de la llamada\b|^llamada$|"
                      r"^(?:llama|llamemos|llamale|llamen)(?:\s+a)?$")       # «llama a Jarvis»: el nombre se quita antes
_QQ_NEXT = re.compile(r"^(?:siguiente|la siguiente|siguiente pregunta|otra pregunta|continua|continuemos)$")
_QQ_QUIT = re.compile(r"\b(?:me retiro|nos retiramos|nos plantamos|me planto|nos quedamos (?:ahi|con eso))\b")
_QQ_END = re.compile(r"\b(?:termina|cierra|acaba)\s+(?:el\s+)?concurso\b")


def _es95_quiz(text, t):
    m = _QQ_NEW.search(t)
    if m:
        return _qq_start(t, m.group(1) if m.group(1) is not None else m.group(2))
    g = qq95["g"]
    if not g:
        return False
    if _QQ_END.search(t):
        qq95["g"] = None
        _qq_emit()
        J.reply("Terminó el concurso. ¡Gracias por jugar!", _O["qq"])
        return True
    li = ES.letter(t)
    op = ("responder" if li is not None else "5050" if _QQ_5050.search(t) else "publico" if _QQ_PUB.search(t) else
          "jarvis" if _QQ_CALL.search(t) else "siguiente" if _QQ_NEXT.match(t) else "retiro" if _QQ_QUIT.search(t) else None)
    if op is None:
        return False
    txt = qq_do(op, li)
    if txt:
        J.reply(txt, _O["qq"])
    elif op not in ("siguiente",):
        J.reply("Esa ayuda ya se usó o ahora no se puede.", _O["qq"])
    return True


@J.app.route("/concurso")
def es95_qq_page():
    from flask import render_template
    _es95_local()
    return render_template("concurso95.html")


@J.app.route("/concurso/estado")
def es95_qq_state():
    _es95_local()
    return qq_public()


@J.socketio.on("qq95_do")
def es95_qq_socket(data=None):
    d = data or {}
    try:
        idx = int(d["idx"]) if d.get("idx") is not None else None
    except (TypeError, ValueError):
        idx = None
    txt = qq_do(str(d.get("op", "")), idx)
    if txt:
        J.reply(txt, _O["qq"])
    return {"ok": bool(txt) or d.get("op") == "siguiente"}


def _qq_check(code):
    from flask import abort
    g = qq95["g"]
    if not g or not secrets.compare_digest(str(code), g["code"]):
        abort(404)
    return g


@J.mobile_app.route("/qq/<code>", methods=["GET"])
def es95_qq_phone(code):
    from flask import render_template
    _qq_check(code)
    return render_template("concurso95_movil.html", code=code)


@J.mobile_app.route("/qq/<code>/estado", methods=["GET"])
def es95_qq_phone_state(code):
    g = _qq_check(code)
    q = g["preguntas"][g["i"]]
    return {"abierto": g["publico_abierto"], "i": g["i"], "pregunta": q["pregunta"],
            "opciones": [o if i not in g["ocultas"] else "" for i, o in enumerate(q["opciones"])]}


@J.mobile_app.route("/qq/<code>/votar", methods=["POST"])
def es95_qq_vote(code):
    from flask import request
    g = _qq_check(code)
    d = request.get_json(silent=True) or {}
    try:
        idx = int(d.get("voto", -1))
    except (TypeError, ValueError):
        idx = -1
    with qq95["lock"]:
        ok, msg = ES.audience_vote(g, d.get("dev", ""), idx) if 0 <= idx <= 3 else (False, "Elige una opción.")
    if ok:
        _qq_emit()
    return {"ok": ok, "msg": msg}


# ════════════════════════════════════════════════════════════════ 7. LABORATORIO DE DATOS REALES
_DAT = re.compile(r"\blaboratorio de datos\b|\bdatos reales\b|\b(?:ajusta|ajustame|grafica y ajusta|busca la funcion de)\s+estos datos\b")


def es95_series(source):
    if source == "clima":
        return ES.weather_points(_es95_json(ES.WEATHER_URL))
    if source == "dolar":
        return ES.trm_points(_es95_json(ES.TRM_HIST_URL))
    return None


def _es95_data(text, t):
    if not _DAT.search(t):
        return False
    m = re.search(r"(?i)(?:datos|estos datos)\s*:\s*(.+)$", text)
    if m and ES.parse_points(m.group(1)):
        q = urllib.parse.urlencode({"fuente": "propios", "datos": m.group(1)})
        J.open_window(f"/datos-reales?{q}", "Laboratorio de datos")
        J.reply("Abrí sus datos en el laboratorio: miren qué modelo se acerca más y qué tan confiable es predecir con él.", _O["dat"])
        return True
    src = "clima" if re.search(r"\b(?:clima|temperatura|calor)\b", t) else "dolar" if re.search(r"\b(?:dolar|trm)\b", t) else ""
    J.open_window(f"/datos-reales?fuente={src or 'clima'}", "Laboratorio de datos")
    J.reply("Abrí el laboratorio de datos reales. Prueben la recta, la parábola y la exponencial: el R² dice qué tanto explica "
            "cada una. Ojo: predecir lejos de los datos es arriesgado (el clima y el dólar no siguen una fórmula).", _O["dat"])
    return True


@J.app.route("/datos-reales")
def es95_data_page():
    from flask import render_template, request
    _es95_local()
    return render_template("datos95.html", fuente=request.args.get("fuente", "clima"), datos=request.args.get("datos", ""))


@J.app.route("/datos-reales/serie")
def es95_data_series():
    from flask import request
    _es95_local()
    try:
        s = es95_series(request.args.get("fuente", ""))
    except Exception as e:                                       # noqa: BLE001
        return {"error": f"No pude traer los datos ({e}). Revisa el internet o escribe tus propios datos."}
    return s or {"error": "Fuente desconocida."}


@J.app.route("/datos-reales/ajustar", methods=["POST"])
def es95_data_fit():
    from flask import request
    _es95_local()
    d = request.get_json(silent=True) or {}
    pts = [(float(x), float(y)) for x, y in d.get("puntos", [])][:500] if d.get("puntos") else ES.parse_points(d.get("texto", ""))
    f = ES.fits(pts)
    return {"puntos": pts, "ajustes": f, "mejor": ES.best_fit(f, len(pts))}


# ════════════════════════════════════════════════════════════════ VOZ
def estelar95_voice(text, t):
    for fn in (_es95_quiz, _es95_space, _es95_treasure, _es95_holo, _es95_sensors, _es95_music, _es95_data):
        if fn(text, t):
            return True
    return False


__all__ = ["es95_iss", "es95_space_page", "es95_space_iss", "tq95", "tq_public", "es95_tq_page", "es95_tq_state", "es95_tq_cards",
           "es95_tq_phone", "es95_tq_answer", "es95_holo_page", "es95_holo_phone", "es95_holo_template", "sen95", "sen_connect",
           "sen_disconnect", "es95_sen_page", "es95_sen_data", "es95_sen_connect", "es95_music_page", "qq95", "qq_public", "qq_do",
           "es95_qq_page", "es95_qq_state", "es95_qq_socket", "es95_qq_phone", "es95_qq_phone_state", "es95_qq_vote",
           "es95_series", "es95_data_page", "es95_data_series", "es95_data_fit", "estelar95_voice"]
