"""12.99: Jarvis maneja el televisor Samsung (Tizen) por la wifi de la casa (lógica pura en telesam.py).

«Conecta la tele» la busca y la empareja (la primera vez el televisor pregunta en pantalla si permite a «Jarvis»).
Luego: «prende / apaga la tele», «sube el volumen de la tele», «silencia la tele», «pon el canal 7», «canal
siguiente», «pausa la tele», «abre Netflix en la tele», «pon el video de … en la tele» (YouTube), «pasa las fotos a
la tele» y «abre el control remoto de la tele» (una ventana con el control completo y las fotos para proyectar).
Solo habla con el televisor de la red de la casa; no instala nada en él.
"""
import json
import os
import re
import secrets
import socket
import ssl
import threading
import time
import urllib.request

from nucleo import J
import puente as PU
import telesam as TS

_TV_O = "TELEVISOR"
tv99 = {"cfg": None, "apps": [], "apps_t": 0.0, "busy": False, "media": [], "tok": "", "avt": "", "avt_ip": "", "pair_wait": 30.0}
_tv99_lock = threading.Lock()
_TV99_KEY = re.compile(r"^KEY_[A-Z0-9_]{1,24}$")
_tv99_http = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # la tele está en la casa: sin proxy


# ──────────────────────────────────────────────── configuración guardada
def tv99_cfg():
    if tv99["cfg"] is None:
        tv99["cfg"] = J._pu_load("tele99.json", {}) or {}
    return tv99["cfg"]


def _tv99_save(cfg):
    tv99["cfg"] = cfg
    J._pu_save("tele99.json", cfg)


# ──────────────────────────────────────────────── buscar la tele
def tv99_info(ip, timeout=2.0):
    """Pregunta al televisor quién es (no necesita permiso). None si no contesta o no es un Samsung."""
    try:
        with _tv99_http.open(f"http://{ip}:8001/api/v2/", timeout=timeout) as r:
            return TS.parse_info(json.loads(r.read(200_000).decode("utf-8", "ignore")))
    except Exception:                                            # noqa: BLE001
        return None


def _tv99_ssdp(st, wait=2.5):
    """Pregunta en la red quién es un televisor Samsung (o quién recibe fotos y videos). → [respuestas]."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
    s.settimeout(0.4)
    out = []
    try:
        for _ in range(2):
            s.sendto(TS.ssdp_search(st), TS.SSDP_ADDR)
        end = time.time() + wait
        while time.time() < end:
            try:
                data, _addr = s.recvfrom(65507)
            except socket.timeout:
                continue
            out.append(TS.parse_ssdp(data))
    finally:
        s.close()
    return out


def tv99_discover():
    """→ [(ip, info)] de los televisores Samsung de la red."""
    ips = []
    try:
        ips = [r["ip"] for r in J._tv99_ssdp(TS.ST_SAMSUNG) if r["ip"]]
    except OSError:
        pass
    if not ips:                                                  # plan B: preguntar a cada aparato de la red /24
        my_ip = J.lan_ip()
        hosts = PU.lan_hosts(my_ip)
        if hosts:
            J._lan96_wake(hosts)
            time.sleep(1.5)
            ips = [d["ip"] for d in PU.parse_arp(J._pu_run(["arp", "-a", "-N", my_ip]), my_ip)] if J.IS_WIN else hosts
    found, lock = [], threading.Lock()

    def probe(ip):
        info = J.tv99_info(ip, 1.5)
        if info:
            with lock:
                found.append((ip, info))
    ths = [threading.Thread(target=probe, args=(ip,), daemon=True) for ip in dict.fromkeys(ips)]
    for th in ths:
        th.start()
    for th in ths:
        th.join(3)
    return sorted(found)


def _tv99_arp_mac(ip):
    if not J.IS_WIN:
        return ""
    try:
        for d in PU.parse_arp(J._pu_run(["arp", "-a", ip]), ""):
            if d["ip"] == ip:
                return d["mac"]
    except Exception:                                            # noqa: BLE001
        pass
    return ""


# ──────────────────────────────────────────────── conexión del control remoto
def _tv99_connect(cfg, wait):
    """Abre el canal del control remoto y espera el «bienvenido» del televisor. → (conexión, token nuevo)."""
    from websockets.sync.client import connect
    port = int(cfg.get("puerto") or 8002)
    ctx = None
    if port == 8002:                                             # el televisor usa un certificado propio, no uno público
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    ws = connect(TS.ws_url(cfg["ip"], port, cfg.get("token", "")), ssl=ctx, open_timeout=6, close_timeout=1, proxy=None,
                 max_size=4_000_000).__enter__()          # se cierra con ws.close() (igual que al salir de un «with»)
    end = time.time() + wait
    try:
        while time.time() < end:
            try:
                raw = ws.recv(timeout=max(0.1, end - time.time()))
            except TimeoutError:
                break
            ev, data = TS.parse_event(raw)
            if ev == "ms.channel.connect":
                return ws, str((data or {}).get("token") or "")
            if ev == "ms.channel.unauthorized":
                raise PermissionError("el televisor no dio permiso a Jarvis")
            if ev == "ms.channel.timeOut":
                raise TimeoutError("nadie aceptó el permiso en el televisor")
    except BaseException:
        ws.close()
        raise
    ws.close()
    raise TimeoutError("el televisor no contestó")


def tv99_pair(ip, info=None):
    """Empareja con el televisor: la primera vez él pregunta en pantalla si permite a «Jarvis»."""
    info = info or J.tv99_info(ip)
    if not info:
        raise ConnectionError("en esa dirección no contesta un televisor Samsung")
    cfg = {"ip": ip, "nombre": info["nombre"], "modelo": info["modelo"], "puerto": 8002 if info["token"] else 8001,
           "mac": J._tv99_arp_mac(ip) or info["mac"], "token": ""}
    ws, token = J._tv99_connect(cfg, tv99["pair_wait"])
    ws.close()
    cfg["token"] = token
    J._tv99_save(cfg)
    tv99.update(apps=[], apps_t=0.0, avt="", avt_ip="")
    return cfg


def tv99_keys(keys, gap=0.12):
    cfg = J.tv99_cfg()
    ws, token = J._tv99_connect(cfg, 6)
    try:
        if token and token != cfg.get("token"):
            cfg["token"] = token
            J._tv99_save(cfg)
        for i, k in enumerate(keys):
            ws.send(TS.key_msg(k))
            if i < len(keys) - 1:
                time.sleep(gap)
        time.sleep(0.15)
    finally:
        ws.close()


def tv99_apps(force=False):
    if tv99["apps"] and not force and time.time() - tv99["apps_t"] < 3600:
        return tv99["apps"]
    ws, _t = J._tv99_connect(J.tv99_cfg(), 6)
    try:
        ws.send(TS.apps_msg())
        end = time.time() + 6
        while time.time() < end:
            try:
                ev, data = TS.parse_event(ws.recv(timeout=max(0.1, end - time.time())))
            except TimeoutError:
                break
            if ev == "ed.installedApp.get":
                tv99.update(apps=TS.parse_apps(data), apps_t=time.time())
                break
    finally:
        ws.close()
    return tv99["apps"]


def tv99_launch(app_id, meta=""):
    ws, _t = J._tv99_connect(J.tv99_cfg(), 6)
    try:
        ws.send(TS.app_msg(app_id, meta))
        time.sleep(0.3)
    finally:
        ws.close()


# ──────────────────────────────────────────────── prender y apagar
def _tv99_wol(mac):
    pkt = TS.magic_packet(mac)
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    try:
        targets = ["255.255.255.255"]
        net = PU.lan_net(J.lan_ip())
        if net is not None:
            targets.append(str(net.broadcast_address))
        for _ in range(3):
            for tgt in targets:
                for port in (9, 7):
                    s.sendto(pkt, (tgt, port))
            time.sleep(0.2)
    finally:
        s.close()


def tv99_power_on(wait=20.0):
    cfg = J.tv99_cfg()
    info = J.tv99_info(cfg["ip"])
    if info and info["encendida"]:
        return "La tele ya está prendida."
    if info:                                                     # en reposo y conectada: basta la tecla de encender
        J.tv99_keys(["KEY_POWER"])
        return "Listo, prendí la tele."
    if not cfg.get("mac"):
        return "No sé la dirección física de la tele para despertarla. Préndala con el control una vez y diga «conecta la tele»."
    J._tv99_wol(cfg["mac"])
    end = time.time() + wait
    while time.time() < end:
        time.sleep(2)
        info = J.tv99_info(cfg["ip"], 1.5)
        if info and info["encendida"]:
            return "Listo, prendí la tele."
    return ("Le mandé la señal de encender, pero la tele no contestó. En el televisor active «Encender con dispositivo "
            "móvil» (Configuración › General › Administrador de dispositivos externos o Red › Configuración experta) "
            "y vuelva a intentarlo.")


def tv99_power_off():
    info = J.tv99_info(J.tv99_cfg()["ip"])
    if not info or not info["encendida"]:
        return "La tele ya está apagada."
    J.tv99_keys(["KEY_POWER"])
    return "Listo, apagué la tele."


# ──────────────────────────────────────────────── fotos y videos (DLNA)
def _tv99_media_dir():
    d = os.path.join(J.CONFIG_DIR, "tele99")
    os.makedirs(d, exist_ok=True)
    return d


def tv99_avt():
    """Dirección del servicio del televisor que recibe fotos y videos."""
    ip = J.tv99_cfg().get("ip", "")
    if tv99["avt"] and tv99["avt_ip"] == ip:
        return tv99["avt"]
    for r in J._tv99_ssdp(TS.ST_AVT):
        if r["ip"] == ip and r["location"]:
            with _tv99_http.open(r["location"], timeout=4) as f:
                url = TS.avt_control_url(f.read(500_000).decode("utf-8", "ignore"), r["location"])
            if url:
                tv99.update(avt=url, avt_ip=ip)
                return url
    raise ConnectionError("la tele no acepta fotos ni videos por la red (DLNA)")


def _tv99_soap(url, body_headers):
    body, headers = body_headers
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with _tv99_http.open(req, timeout=8) as r:
        return r.status


def tv99_show(fid):
    """Muestra en la tele una foto o un video de la lista (el televisor lo baja de este computador)."""
    item = next((m for m in tv99["media"] if m["id"] == fid), None)
    if not item:
        raise KeyError("ese archivo ya no está")
    if not J.mobile_on():
        raise ConnectionError("necesito el panel del celular encendido (es el que le entrega el archivo a la tele)")
    if not tv99["tok"]:
        tv99["tok"] = secrets.token_urlsafe(10)
    ext = os.path.splitext(item["ruta"])[1]
    url = f"http://{J.lan_ip()}:{J.settings['mobile_port']}/tv99/{tv99['tok']}/{fid}{ext}"
    avt = J.tv99_avt()
    J._tv99_soap(avt, TS.soap_set_uri(url, item["nombre"], item["mime"]))
    J._tv99_soap(avt, TS.soap_play())
    return item


@J.mobile_app.route("/tv99/<tok>/<name>", methods=["GET", "HEAD"])
def tv99_serve(tok, name):
    """El televisor baja de aquí la foto o el video (solo con el código de esta sesión)."""
    import hmac
    from flask import abort, send_file
    if not tv99["tok"] or not hmac.compare_digest(str(tok), tv99["tok"]):
        abort(403)
    fid = name.split(".")[0]
    item = next((m for m in tv99["media"] if m["id"] == fid), None)
    if not item:
        abort(404)
    resp = send_file(item["ruta"], mimetype=item["mime"], conditional=True)
    resp.headers["transferMode.dlna.org"] = "Interactive" if item["mime"].startswith("image/") else "Streaming"
    resp.headers["contentFeatures.dlna.org"] = "DLNA.ORG_OP=01;DLNA.ORG_FLAGS=01700000000000000000000000000000"
    return resp


# ──────────────────────────────────────────────── trabajos y voz
def _tv99_err(e):
    if isinstance(e, PermissionError):
        return "El televisor no le dio permiso a Jarvis. Diga «conecta la tele» y acepte en la pantalla del televisor."
    if isinstance(e, (OSError, TimeoutError, ConnectionError)):
        return "La tele no contesta: puede estar apagada del todo o conectada a otra wifi."
    return f"No pude con la tele: {e}."


def _tv99_job_pair(then=None):
    try:
        tvs = J.tv99_discover()
        if not tvs:
            J.reply("No encontré ningún televisor Samsung en la red. Revise que esté prendido y en la misma wifi que el computador.", _TV_O)
            return
        ip, info = tvs[0]
        J.reply(f"Encontré «{info['nombre']}». Mire el televisor: si pregunta si permite a «Jarvis», escoja «Permitir».", _TV_O)
        J.tv99_pair(ip, info)
        msg = f"Listo, quedé conectado a la tele «{info['nombre']}»."
        if then is None:
            msg += " Ya puede decirme «sube el volumen de la tele», «abre Netflix en la tele» o «pon el video de … en la tele»."
        J.reply(msg, _TV_O)
        if then:
            then()
    except Exception as e:                                       # noqa: BLE001
        J.reply(_tv99_err(e), _TV_O)
    finally:
        tv99["busy"] = False


def _tv99_do(op, arg):
    """Hace una orden con la tele ya conectada. → mensaje."""
    if op == "prender":
        return J.tv99_power_on()
    if op == "apagar":
        return J.tv99_power_off()
    if op == "volumen":
        key, n = arg
        J.tv99_keys([key] * n)
        return f"Listo, {'subí' if key == 'KEY_VOLUP' else 'bajé'} el volumen de la tele."
    if op == "tecla":
        J.tv99_keys(arg)
        return "Listo."
    if op == "app":
        apps = []
        try:
            apps = J.tv99_apps()
        except Exception:                                        # noqa: BLE001
            pass
        app_id, name = TS.match_app(arg, apps)
        if not app_id:
            return f"No encontré {arg} instalada en la tele."
        J.tv99_launch(app_id)
        return f"Abrí {name} en la tele."
    if op == "yt_id":
        J.tv99_launch(TS.YOUTUBE_ID, f"v={arg}")
        return "Puse el video en la tele."
    if op == "youtube":
        vid, title = J.video_find(arg)
        if not vid:
            return f"No encontré en YouTube «{arg}»."
        J.tv99_launch(TS.YOUTUBE_ID, f"v={vid}")
        return f"Puse en la tele «{title or arg}»."
    return ""


def _tv99_job(op, arg):
    try:
        msg = J._tv99_do(op, arg)
        if msg:
            J.reply(msg, _TV_O)
    except Exception as e:                                       # noqa: BLE001
        J.reply(_tv99_err(e), _TV_O)
    finally:
        tv99["busy"] = False


def tele99_voice(text, t):
    cmd = TS.tv_parse(t)
    vid = TS.youtube_id(text)
    if vid and re.search(r"\b(?:tele|televisor|tv)\b", t):
        cmd = ("yt_id", vid)
    if not cmd:
        return False
    op, arg = cmd
    if op == "olvidar":
        J._tv99_save({})
        J.reply("Listo, olvidé la tele. Para volver a usarla diga «conecta la tele».", _TV_O)
        return True
    if op in ("control", "fotos"):
        J.open_window("/tele", "Televisor")
        J.reply("Le abrí el control de la tele." if op == "control" else
                "Arrastre las fotos o videos a la ventana «Televisor» y toque uno para verlo en la tele.", _TV_O)
        return True
    if tv99["busy"]:
        J.reply("Un momento, todavía estoy con la tele.", _TV_O)
        return True
    tv99["busy"] = True
    if op == "buscar" or not J.tv99_cfg().get("ip"):
        if op != "buscar":
            J.reply("Todavía no estoy conectado a la tele; la busco primero.", _TV_O)
        else:
            J.reply("Busco la tele en la red.", _TV_O)
        then = None if op == "buscar" else (lambda: J.reply(J._tv99_do(op, arg) or "Listo.", _TV_O))
        J.start_job("Conectando la tele", lambda: J._tv99_job_pair(then), name="tele")
        return True
    J.start_job("Televisor", lambda: J._tv99_job(op, arg), name="tele")
    return True


# ──────────────────────────────────────────────── ventana del control remoto
def _tv99_local():
    from flask import abort, request
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)


def _tv99_api(fn):
    try:
        return {"ok": True, "msg": fn() or ""}
    except Exception as e:                                       # noqa: BLE001
        return {"ok": False, "msg": _tv99_err(e)}


@J.app.route("/tele")
def tv99_page():
    from flask import render_template
    _tv99_local()
    return render_template("tele99.html")


@J.app.route("/tele/estado")
def tv99_state():
    _tv99_local()
    cfg = J.tv99_cfg()
    return {"conectada": bool(cfg.get("ip")), "nombre": cfg.get("nombre", ""), "modelo": cfg.get("modelo", ""), "ip": cfg.get("ip", ""),
            "apps": tv99["apps"], "media": [{"id": m["id"], "nombre": m["nombre"], "tipo": m["mime"].split("/")[0]} for m in tv99["media"]],
            "busy": tv99["busy"]}


@J.app.route("/tele/tecla", methods=["POST"])
def tv99_key_route():
    from flask import request
    _tv99_local()
    keys = (request.get_json(silent=True) or {}).get("keys") or []
    keys = [k for k in keys if isinstance(k, str) and _TV99_KEY.match(k)][:40]
    if not keys:
        return {"ok": False, "msg": "Tecla no válida."}
    return _tv99_api(lambda: J.tv99_keys(keys))


@J.app.route("/tele/orden", methods=["POST"])
def tv99_cmd_route():
    """Prender, apagar, abrir app o YouTube desde la ventana."""
    from flask import request
    _tv99_local()
    d = request.get_json(silent=True) or {}
    op = str(d.get("op", ""))
    if op == "app" and d.get("id"):
        app_id = str(d["id"])[:40]
        return _tv99_api(lambda: (J.tv99_launch(app_id), "")[1])
    if op in ("prender", "apagar"):
        return _tv99_api(lambda: J._tv99_do(op, None))
    if op == "youtube" and str(d.get("q", "")).strip():
        q = str(d["q"]).strip()[:120]
        vid = TS.youtube_id(q)
        return _tv99_api(lambda: J._tv99_do("yt_id", vid) if vid else J._tv99_do("youtube", q))
    if op == "apps":
        return _tv99_api(lambda: (J.tv99_apps(force=True), "")[1])
    return {"ok": False, "msg": "Orden no válida."}


@J.app.route("/tele/buscar", methods=["POST"])
def tv99_find_route():
    _tv99_local()
    if tv99["busy"]:
        return {"ok": False, "msg": "Ya la estoy buscando."}
    tv99["busy"] = True
    J.start_job("Conectando la tele", lambda: J._tv99_job_pair(None), name="tele")
    return {"ok": True, "msg": "Buscando la tele… mire la pantalla del televisor por si pide permiso."}


@J.app.route("/tele/subir", methods=["POST"])
def tv99_upload():
    from flask import request
    _tv99_local()
    folder = _tv99_media_dir()
    n = 0
    for f in request.files.getlist("f"):
        name = PU.safe_name(f.filename or "archivo")
        mime = TS.mime_of(name)
        if not mime:
            continue
        fid = secrets.token_hex(5)
        path = os.path.join(folder, fid + os.path.splitext(name)[1])
        f.save(path)
        with _tv99_lock:
            tv99["media"].append({"id": fid, "nombre": name, "ruta": path, "mime": mime})
        n += 1
    return {"ok": n > 0, "n": n, "msg": f"{n} listo{'s' if n != 1 else ''} para la tele." if n else "Solo fotos, videos o música."}


@J.app.route("/tele/mostrar", methods=["POST"])
def tv99_show_route():
    from flask import request
    _tv99_local()
    fid = str((request.get_json(silent=True) or {}).get("id", ""))
    return _tv99_api(lambda: f"En la tele: {J.tv99_show(fid)['nombre']}")


@J.app.route("/tele/parar", methods=["POST"])
def tv99_stop_route():
    _tv99_local()
    return _tv99_api(lambda: (J._tv99_soap(J.tv99_avt(), TS.soap_stop()), "")[1])


@J.app.route("/tele/quitar", methods=["POST"])
def tv99_remove_route():
    from flask import request
    _tv99_local()
    fid = str((request.get_json(silent=True) or {}).get("id", ""))
    with _tv99_lock:
        for m in [m for m in tv99["media"] if m["id"] == fid]:
            tv99["media"].remove(m)
            try:
                os.remove(m["ruta"])
            except OSError:
                pass
    return {"ok": True}


__all__ = ["tv99", "tv99_cfg", "tv99_info", "tv99_discover", "tv99_pair", "tv99_keys", "tv99_apps", "tv99_launch",
           "tv99_power_on", "tv99_power_off", "tv99_avt", "tv99_show", "tv99_serve", "tele99_voice", "tv99_page", "tv99_state",
           "tv99_key_route", "tv99_cmd_route", "tv99_find_route", "tv99_upload", "tv99_show_route", "tv99_stop_route",
           "tv99_remove_route", "_tv99_save", "_tv99_ssdp", "_tv99_arp_mac", "_tv99_connect", "_tv99_wol", "_tv99_soap",
           "_tv99_job_pair", "_tv99_do", "_tv99_job", "_tv99_err"]
