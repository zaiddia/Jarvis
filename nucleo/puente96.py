"""12.96: cuatro funciones para la casa (lógica pura en puente.py):

1. Pasar archivos entre el celular y el computador por la wifi: «recibe fotos del celular» muestra un código QR; lo que
   usted mande desde el celular llega a Descargas › Del celular. Al revés: lo que arrastre a la ventana «Pasar archivos»
   (o al HUD mientras esa ventana está abierta) se puede bajar desde el celular. Solo se mueve lo que usted elige.
2. ¿Quién está en mi wifi?: los aparatos conectados a la red de la casa, con su fabricante, y (si lo pide con «vigila
   mi wifi») un aviso cuando se conecta uno que nunca había visto. Solo mira la red /24 privada de este computador.
3. Vigilante de internet: anota cada caída y mide la velocidad unas veces al día. «¿Cómo estuvo el internet este mes?»
   da el resumen y abre un informe para imprimir (para reclamarle al operador).
4. Fondo de pantalla del día: la foto del día de Bing o la imagen astronómica de la NASA, con «¿qué es este fondo?» y
   «vuelve al fondo anterior» (guarda una copia del fondo que usted tenía antes del primer cambio).

Ajustes: xfer_folder, netmon_on, netmon_speeds, netmon_plan, lan_watch, wall_daily, wall_source.
"""
import datetime
import hmac
import io
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import threading
import time
import urllib.request

from nucleo import J
import puente as PU
from temas import tal_cual

_PU_O = {"xf": "ARCHIVOS", "lan": "WIFI", "nm": "INTERNET", "wall": "FONDO"}


# ════════════════════════════════════════════════════════════════ COMÚN
def _pu_dir(*sub):
    d = os.path.join(J.CONFIG_DIR, "puente96", *sub)
    os.makedirs(d, exist_ok=True)
    return d


def _pu_load(name, default):
    try:
        with open(os.path.join(_pu_dir(), name), encoding="utf-8") as f:
            return json.load(f)
    except Exception:                                            # noqa: BLE001
        return default


def _pu_save(name, data):
    path = os.path.join(_pu_dir(), name)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(tmp, path)


def _pu_local():
    from flask import abort, request
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)


def _pu_set(**kv):
    with J.settings_lock:
        J.settings.update(kv)
        try:
            J.save_settings_file()
        except Exception:                                        # noqa: BLE001
            pass
    try:
        J.socketio.emit("settings_updated", J.public_settings())
    except Exception:                                            # noqa: BLE001
        pass


def _pu_qr(url):
    import base64
    import qrcode
    buf = io.BytesIO()
    qrcode.make(url, box_size=8, border=2).save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def _pu_get(url, limit=30_000_000, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) Jarvis/{J.VERSION}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read(limit + 1)
    if len(data) > limit:
        raise ValueError("el archivo es demasiado grande")
    return data


def _pu_run(args, timeout=20):
    """Un comando de Windows sin ventana. → texto de la salida."""
    r = subprocess.run(args, capture_output=True, timeout=timeout, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    raw = r.stdout or b""
    for enc in ("utf-8", "cp850", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1", "replace")


# ════════════════════════════════════════════════════════════════ 1. PASAR ARCHIVOS
xf96 = {"token": "", "t": 0.0, "rx": [], "tx": [], "pend": [], "timer": None, "fails": {}, "seen": 0.0, "diag": None, "warned": False}
_xf96_lock = threading.Lock()
XF96_IDLE = 3600                                                 # el enlace se cierra solo tras una hora sin usarlo


def xf96_folder():
    d = J.settings.get("xfer_folder") or os.path.join(os.path.expanduser("~"), "Downloads", "Del celular")
    os.makedirs(d, exist_ok=True)
    return d


def xf96_url():
    return f"http://{J.lan_ip()}:{J.settings['mobile_port']}/pasa/{xf96['token']}" if xf96["token"] else ""


def xf96_urls():
    """Todas las direcciones posibles (la primera es la del código grande)."""
    return [f"http://{ip}:{J.settings['mobile_port']}/pasa/{xf96['token']}" for ip in J.lan_ips()] if xf96["token"] else []


_XF96_PS_FAST = (r"$ErrorActionPreference='SilentlyContinue';$o=@{{perfil='';activo='';otros=@()}};"
                 r"$i=(Get-NetIPAddress -IPAddress '{ip}').InterfaceIndex;"
                 r"if($i){{$o.perfil=(Get-NetConnectionProfile -InterfaceIndex $i).NetworkCategory.ToString()}};"
                 r"if($o.perfil){{$n=$o.perfil -replace 'DomainAuthenticated','Domain';$o.activo=(Get-NetFirewallProfile -Name $n).Enabled.ToString()}};"
                 r"$o.otros=@(Get-CimInstance -Namespace root/SecurityCenter2 -ClassName FirewallProduct | ForEach-Object {{$_.displayName}});"
                 r"$o | ConvertTo-Json -Compress")
_XF96_PS_RULES = (r"$ErrorActionPreference='SilentlyContinue';"
                  r"$r=@(Get-NetFirewallApplicationFilter -Program '{exe}' | Get-NetFirewallRule | "
                  r"Where-Object {{$_.Direction.ToString() -eq 'Inbound' -and $_.Enabled.ToString() -eq 'True'}} | "
                  r"ForEach-Object {{$_.Action.ToString()+'|'+$_.Profile.ToString()}});"
                  r"ConvertTo-Json -Compress -InputObject @{{reglas=$r}}")


def _xf96_ps(script, timeout):
    raw = J._pu_run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], timeout=timeout).strip()
    return json.loads(raw[raw.find("{"):]) if "{" in raw else {}


def _xf96_server_ok(ip):
    try:
        with socket.create_connection((ip, int(J.settings["mobile_port"])), timeout=2):
            return True
    except OSError:
        return False


def _xf96_neighbors(my_ip):
    """Cuántos aparatos (además del módem) contestan en la wifi. 0 = el módem los aísla. None = no se pudo saber."""
    hosts = PU.lan_hosts(my_ip)
    if not hosts:
        return None
    J._lan96_wake(hosts)
    time.sleep(lan96["wait"] * 1.5)
    seen = PU.parse_arp(J._pu_run(["arp", "-a", "-N", my_ip]), my_ip)
    gw = PU.parse_gateway(J._pu_run(["ipconfig"]), my_ip)
    return len([d for d in seen if d["ip"] != gw])


def xf96_diagnose(force=False):
    """¿Por qué el celular podría no llegar? Solo lee, no cambia nada de Windows. Va llenando xf96["diag"] por partes
    (lo rápido primero) para que la ventana lo muestre mientras tanto."""
    d = xf96["diag"]
    if d and not force and time.time() - d["t"] < 60:
        return d
    import sys
    ip = J.lan_ip()
    out = {"perfil": "", "firewall": "", "otros_fw": [], "vecinos": None, "servidor": None, "ips": J.lan_ips(),
           "t": time.time(), "revisando": True}
    xf96["diag"] = out
    if not (J.IS_WIN and re.fullmatch(r"[\d.]+", ip)):
        out["revisando"] = False
        return out
    out["servidor"] = J._xf96_server_ok(ip)
    rules_off = False
    try:
        data = _xf96_ps(_XF96_PS_FAST.format(ip=ip), 30)
        out["perfil"] = str(data.get("perfil") or "")
        others = data.get("otros") or []
        out["otros_fw"] = [str(o) for o in (others if isinstance(others, list) else [others]) if o]
        rules_off = str(data.get("activo", "")).lower() == "false"
        if rules_off:
            out["firewall"] = "apagado"
    except Exception as e:                                       # noqa: BLE001
        J.log_terminal(f"Pasar archivos: no pude revisar el tipo de red ({e}).", _PU_O["xf"])
    _xf96_emit()
    try:
        out["vecinos"] = J._xf96_neighbors(ip)
    except Exception as e:                                       # noqa: BLE001
        J.log_terminal(f"Pasar archivos: no pude ver los aparatos de la wifi ({e}).", _PU_O["xf"])
    _xf96_emit()
    if not rules_off and out["perfil"]:
        try:                                                     # lo lento: en algunos equipos tarda más de un minuto
            data = _xf96_ps(_XF96_PS_RULES.format(exe=sys.executable.replace("'", "''")), 150)
            rules = data.get("reglas") or []
            out["firewall"] = PU.fw_verdict(rules if isinstance(rules, list) else [rules], out["perfil"])
        except Exception as e:                                   # noqa: BLE001
            J.log_terminal(f"Pasar archivos: no pude revisar el firewall ({e}).", _PU_O["xf"])
    out["revisando"] = False
    out["t"] = time.time()
    return out


def xf96_tips():
    d = xf96["diag"] or {}
    return PU.xf_diagnosis(d.get("perfil", ""), d.get("firewall", ""), xf96_urls() or d.get("ips", []), xf96["seen"],
                           d.get("otros_fw", ()), d.get("vecinos"), d.get("servidor") is not False)


def _xf96_check_job(speak=False):
    J.xf96_diagnose(force=True)
    tips = J.xf96_tips()
    strong = [txt for k, txt in tips if k in PU.URGENT_TIPS or (k == "aislamiento" and (xf96["diag"] or {}).get("vecinos") == 0)]
    if speak:
        if xf96["seen"]:
            J.reply("El celular ya entró a la página, así que la conexión funciona.", _PU_O["xf"])
        elif strong:
            J.reply("Encontré esto: " + " ".join(strong[:2]), _PU_O["xf"])
        else:
            J.reply("Revisé la red, el firewall de Windows y los otros programas, y no encontré nada bloqueando. Lo que queda: "
                    "que el celular esté en otra wifi (la de invitados o la de 5G del mismo módem), o que el módem aísle los "
                    "aparatos. Pruebe conectando el computador a la zona Wi-Fi del celular.", _PU_O["xf"])
    elif strong and not xf96["warned"]:
        xf96["warned"] = True
        J.reply("Ojo, puede que el celular no logre abrir la página. " + strong[0] + " En la ventana le dejé el paso a paso.", _PU_O["xf"])
    _xf96_emit()


def xf96_public():
    d = xf96["diag"] or {}
    urls = xf96_urls()
    return {"abierto": bool(xf96["token"]), "url": urls[0] if urls else "", "carpeta": xf96_folder(),
            "celular": bool(xf96["seen"]), "otras": urls[1:4], "perfil": d.get("perfil", ""), "firewall": d.get("firewall", ""),
            "revisando": bool(d.get("revisando")), "chequeo": [{"e": e, "txt": t} for e, t in PU.xf_checklist(d)] if d else [],
            "consejos": [{"id": k, "txt": txt, "urgente": k in PU.URGENT_TIPS or (k == "aislamiento" and d.get("vecinos") == 0)}
                         for k, txt in xf96_tips()],
            "rx": [{"nombre": r["nombre"], "tam": PU.human_size(r["tam"]), "hora": time.strftime("%H:%M", time.localtime(r["t"]))}
                   for r in xf96["rx"][-60:]],
            "tx": [{"id": x["id"], "nombre": x["nombre"], "tam": PU.human_size(x["tam"])} for x in xf96["tx"]]}


def _xf96_emit():
    try:
        J.socketio.emit("xf96", xf96_public())
    except Exception:                                            # noqa: BLE001
        pass


def xf96_open():
    with _xf96_lock:
        fresh = not xf96["token"] or time.time() - xf96["t"] > XF96_IDLE
        if fresh:
            xf96.update(token=secrets.token_urlsafe(12), rx=[], seen=0.0, warned=False)
        xf96["t"] = time.time()
    ok = J.mobile_on()
    if ok and fresh and J.IS_WIN:
        threading.Thread(target=J._xf96_check_job, daemon=True, name="pasar-revisar").start()
    return ok


def xf96_close():
    with _xf96_lock:
        xf96.update(token="", t=0.0)
        for x in xf96["tx"]:
            try:
                os.remove(x["ruta"])
            except OSError:
                pass
        xf96["tx"] = []
    _xf96_emit()


def _xf96_ok(token):
    """El celular trae el código de esta sesión (y no está vencida)."""
    from flask import abort, request
    ip = request.remote_addr or "?"
    n, t0 = xf96["fails"].get(ip, (0, 0.0))
    if n >= 20 and time.time() - t0 < 600:
        abort(429)
    tok = xf96["token"]
    if not tok or not hmac.compare_digest(str(token), tok) or time.time() - xf96["t"] > XF96_IDLE:
        xf96["fails"][ip] = (n + 1, time.time())
        return False
    xf96["t"] = time.time()
    if not xf96["seen"]:
        xf96["seen"] = time.time()
        J.log_terminal(f"El celular ({ip}) abrió la página de pasar archivos.", _PU_O["xf"])
        _xf96_emit()
    return True


def _xf96_save_upload(f, folder):
    name = PU.safe_name(f.filename or "archivo")
    path = PU.unique_path(folder, name)
    tmp = path + ".parte"
    f.save(tmp)
    os.replace(tmp, path)
    return name, path, os.path.getsize(path)


def _xf96_flush():
    with _xf96_lock:
        names, xf96["pend"], xf96["timer"] = xf96["pend"], [], None
    if names:
        J.notify(f"Llegó del celular: {PU.count_text(names)}. Está en la carpeta «{os.path.basename(xf96_folder())}».", _PU_O["xf"])


def _xf96_voice(text, t):
    op = PU.xf_parse(t)
    if not op:
        return False
    if op == "cerrar":
        if not xf96["token"]:
            J.reply("No estaba pasando archivos.", _PU_O["xf"])
        else:
            xf96_close()
            J.reply("Listo, cerré el paso de archivos: el código QR ya no sirve.", _PU_O["xf"])
        return True
    if op == "revisar":
        if not xf96["token"]:
            J.xf96_open()
            J.open_window("/pasar", "Pasar archivos")
        J.reply("Reviso por qué el celular no entra; tarda hasta un par de minutos. Mientras tanto, deje el celular con la wifi prendida.", _PU_O["xf"])
        J.start_job("Revisando la conexión con el celular", lambda: J._xf96_check_job(speak=True), name="pasar-revisar")
        return True
    if op == "carpeta":
        if J.IS_WIN:
            os.startfile(xf96_folder())                          # noqa: S606 (la carpeta donde llegan, por orden suya)
        J.reply("Le abrí la carpeta donde llega lo del celular.", _PU_O["xf"])
        return True
    phone = J.xf96_open()
    J.open_window("/pasar", "Pasar archivos")
    if not phone:
        J.reply("Para pasar archivos necesito el panel del celular encendido (Ajustes › Windows y celular). "
                "Le abrí la ventana: en cuanto lo encienda aparece el código.", _PU_O["xf"])
    elif PU.xf_direction(t) == "al_celular":
        J.reply("Arrastre a la ventana «Pasar archivos» lo que quiera mandar y escanee el código con el celular para bajarlo. "
                "El celular debe estar en la misma wifi.", _PU_O["xf"])
    else:
        J.reply("Escanee el código con el celular y escoja las fotos o archivos. Llegan a Descargas, carpeta «Del celular». "
                "El celular debe estar en la misma wifi.", _PU_O["xf"])
    _xf96_emit()
    return True


@J.app.route("/pasar")
def pu96_xf_page():
    from flask import render_template
    _pu_local()
    if not xf96["token"]:
        J.xf96_open()
    urls = xf96_urls() if J.mobile.get("server") else []
    return render_template("pasar96.html", qr=_pu_qr(urls[0]) if urls else "", url=urls[0] if urls else "",
                           otras=[{"url": u, "qr": _pu_qr(u)} for u in urls[1:4]])


@J.app.route("/pasar/estado")
def pu96_xf_state():
    _pu_local()
    return xf96_public()


@J.app.route("/pasar/compartir", methods=["POST"])
def pu96_xf_share():
    from flask import request
    _pu_local()
    if not xf96["token"]:
        return {"ok": False, "msg": "El paso de archivos está cerrado. Diga «pasar archivos»."}
    out = _pu_dir("salida")
    n = 0
    for f in request.files.getlist("f"):
        fid = secrets.token_hex(6)
        name = PU.safe_name(f.filename or "archivo")
        path = os.path.join(out, fid + os.path.splitext(name)[1])
        f.save(path)
        with _xf96_lock:
            xf96["tx"].append({"id": fid, "nombre": name, "ruta": path, "tam": os.path.getsize(path)})
        n += 1
    _xf96_emit()
    return {"ok": True, "n": n, "msg": f"Listo para bajar en el celular: {n} archivo{'s' if n != 1 else ''}."}


@J.app.route("/pasar/quitar", methods=["POST"])
def pu96_xf_remove():
    from flask import request
    _pu_local()
    fid = str((request.get_json(silent=True) or {}).get("id", ""))
    with _xf96_lock:
        for x in [x for x in xf96["tx"] if x["id"] == fid]:
            xf96["tx"].remove(x)
            try:
                os.remove(x["ruta"])
            except OSError:
                pass
    _xf96_emit()
    return {"ok": True}


@J.app.route("/pasar/carpeta", methods=["POST"])
def pu96_xf_folder():
    from flask import request
    _pu_local()
    i = (request.get_json(silent=True) or {}).get("i")
    if J.IS_WIN:
        if isinstance(i, int) and 0 <= i < len(xf96["rx"]):     # muestra ese archivo en su carpeta (no lo ejecuta)
            subprocess.Popen(["explorer", "/select,", xf96["rx"][i]["ruta"]])
        else:
            os.startfile(xf96_folder())                          # noqa: S606
    return {"ok": True}


@J.app.route("/pasar/ajustes", methods=["POST"])
def pu96_xf_settings():
    """Abre la página de Windows para arreglarlo (usted hace el cambio; Jarvis no cambia nada de Windows)."""
    from flask import request
    _pu_local()
    que = str((request.get_json(silent=True) or {}).get("que", ""))
    if J.IS_WIN:
        if que == "red_publica":
            os.startfile("ms-settings:network-wifi")             # noqa: S606
        elif que == "firewall":
            subprocess.Popen(["control.exe", "/name", "Microsoft.WindowsFirewall", "/page", "pageConfigureApps"])
    return {"ok": True}


@J.app.route("/pasar/revisar", methods=["POST"])
def pu96_xf_recheck():
    _pu_local()
    if not (xf96["diag"] or {}).get("revisando"):
        threading.Thread(target=J._xf96_check_job, daemon=True, name="pasar-revisar").start()
    return {"ok": True}


@J.app.route("/pasar/cerrar", methods=["POST"])
def pu96_xf_close():
    _pu_local()
    xf96_close()
    return {"ok": True}


@J.mobile_app.route("/pasa/<token>", methods=["GET"])
def pu96_xf_phone(token):
    from flask import render_template
    ok = _xf96_ok(token)
    return render_template("pasar96_movil.html", ok=ok, token=token if ok else "")


@J.mobile_app.route("/pasa/<token>/subir", methods=["POST"])
def pu96_xf_upload(token):
    from flask import request
    if not _xf96_ok(token):
        return {"ok": False, "msg": "Este código ya no sirve. Pídale a Jarvis uno nuevo."}, 403
    folder = xf96_folder()
    got = []
    for f in request.files.getlist("f"):
        name, path, size = _xf96_save_upload(f, folder)
        with _xf96_lock:
            xf96["rx"].append({"nombre": os.path.basename(path), "ruta": path, "tam": size, "t": time.time()})
            xf96["pend"].append(name)
        got.append(os.path.basename(path))
        J.log_terminal(f"Del celular: {os.path.basename(path)} ({PU.human_size(size)})", _PU_O["xf"])
    with _xf96_lock:
        if got and xf96["timer"] is None:
            xf96["timer"] = threading.Timer(4.0, _xf96_flush)    # varios seguidos → un solo aviso
            xf96["timer"].daemon = True
            xf96["timer"].start()
    _xf96_emit()
    return {"ok": True, "nombres": got}


@J.mobile_app.route("/pasa/<token>/lista", methods=["GET"])
def pu96_xf_list(token):
    if not _xf96_ok(token):
        return {"ok": False}, 403
    return {"ok": True, "tx": xf96_public()["tx"]}


@J.mobile_app.route("/pasa/<token>/bajar/<fid>", methods=["GET"])
def pu96_xf_download(token, fid):
    from flask import abort, send_file
    if not _xf96_ok(token):
        abort(403)
    for x in xf96["tx"]:
        if x["id"] == fid:
            return send_file(x["ruta"], as_attachment=True, download_name=x["nombre"])
    abort(404)


# ════════════════════════════════════════════════════════════════ 2. QUIÉN ESTÁ EN MI WIFI
lan96 = {"busy": False, "last": None, "t": 0.0, "oui": None, "next": 0.0, "wait": 2.0}
LAN96_OUI_URL = "https://standards-oui.ieee.org/oui/oui.csv"


def _lan96_oui():
    """Tabla de fabricantes (lista pública de la IEEE), bajada una vez y guardada 90 días."""
    if lan96["oui"] is not None:
        return lan96["oui"]
    path = os.path.join(_pu_dir(), "oui.csv")
    fresh = os.path.exists(path) and time.time() - os.path.getmtime(path) < 90 * 86400
    if not fresh and not J.net["offline"]:
        try:
            data = _pu_get(LAN96_OUI_URL, limit=12_000_000, timeout=30)
            if b"Assignment" in data[:300]:
                with open(path, "wb") as f:
                    f.write(data)
        except Exception as e:                                   # noqa: BLE001
            J.log_terminal(f"No pude bajar la lista de fabricantes: {e}", _PU_O["lan"])
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            lan96["oui"] = PU.parse_oui_csv(f.read())
    except OSError:
        lan96["oui"] = {}
    return lan96["oui"]


def _lan96_wake(hosts):
    """Un paquete vacío a cada dirección de la red de la casa: así Windows pregunta quién la tiene y anota la respuesta en su
    tabla (ARP). No abre conexiones ni revisa puertos."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setblocking(False)
    try:
        for h in hosts:
            try:
                s.sendto(b"", (h, 9))
            except OSError:
                pass
    finally:
        s.close()


def _lan96_names(ips, wait=3.0):
    names = {}

    def go(ip):
        try:
            names[ip] = socket.gethostbyaddr(ip)[0].split(".")[0]
        except Exception:                                        # noqa: BLE001
            pass
    ths = [threading.Thread(target=go, args=(ip,), daemon=True) for ip in ips]
    for th in ths:
        th.start()
    end = time.time() + wait
    for th in ths:
        th.join(max(0.0, end - time.time()))
    return dict(names)


def lan96_scan():
    """→ {"red", "aparatos": [...], "nuevos": [...], "vigilar"} y actualiza lo guardado."""
    if not J.IS_WIN:
        raise RuntimeError("esto funciona en Windows")
    my_ip = J.lan_ip()
    hosts = PU.lan_hosts(my_ip)
    if not hosts:
        raise RuntimeError("este computador no está en una red de casa (wifi o cable)")
    J._lan96_wake(hosts)
    time.sleep(lan96["wait"])
    J._lan96_wake(hosts)                                         # segunda vuelta: los celulares dormidos tardan en contestar
    time.sleep(lan96["wait"] * 1.25)
    seen = PU.parse_arp(J._pu_run(["arp", "-a", "-N", my_ip]), my_ip)
    gw = PU.parse_gateway(J._pu_run(["ipconfig"]), my_ip)
    table = J._lan96_oui()
    names = J._lan96_names([d["ip"] for d in seen])
    gw_mac = next((d["mac"] for d in seen if d["ip"] == gw), "")
    key = gw_mac or f"red-{gw or my_ip.rsplit('.', 1)[0]}"
    store = J._pu_load("red96.json", {"redes": {}})
    first = key not in store["redes"]
    net = store["redes"].setdefault(key, {"vigilar": False, "creada": time.time(), "aparatos": {}})
    known = net["aparatos"]
    devs = [{"ip": my_ip, "mac": "", "yo": True, "tipo": "este computador", "fabricante": "", "host": socket.gethostname()}]
    for d in seen:
        v = PU.vendor_of(d["mac"], table)
        rnd = PU.is_random_mac(d["mac"])
        host = names.get(d["ip"], "")
        dev = {"ip": d["ip"], "mac": d["mac"], "fabricante": v, "host": host, "aleatoria": rnd,
               "tipo": PU.guess_kind(v, host, gateway=d["ip"] == gw, random=rnd), "router": d["ip"] == gw}
        k = known.get(d["mac"], {})
        dev["nombre"] = k.get("nombre", "")
        dev["visto"] = k.get("visto", time.time())
        devs.append(dev)
    new = [] if first else PU.diff_new(known, devs)
    now = time.time()
    for d in devs:
        if d.get("yo"):
            continue
        k = known.setdefault(d["mac"], {"visto": now})
        k.update(ultimo=now, ip=d["ip"], fabricante=d["fabricante"], host=d["host"] or k.get("host", ""), tipo=d["tipo"])
    for d in new:
        d["nuevo"] = True
    J._pu_save("red96.json", store)
    res = {"red": key, "aparatos": devs, "nuevos": new, "vigilar": net["vigilar"], "primera": first, "t": now}
    lan96.update(last=res, t=now)
    try:
        J.socketio.emit("lan96", {"t": now})
    except Exception:                                            # noqa: BLE001
        pass
    return res


def _lan96_job(watch=None):
    try:
        res = J.lan96_scan()
        if watch is not None:
            store = J._pu_load("red96.json", {"redes": {}})
            store["redes"][res["red"]]["vigilar"] = watch
            J._pu_save("red96.json", store)
            res["vigilar"] = watch
        msg = PU.describe_devices(res["aparatos"], res["nuevos"])
        if watch:
            msg += " Desde ahora vigilo esta red y le aviso si se conecta un aparato que nunca había visto."
        elif not res["vigilar"]:
            msg += " Si quiere que le avise cuando se conecte uno nuevo, diga «vigila mi wifi»."
        J.reply(msg, _PU_O["lan"])
    except Exception as e:                                       # noqa: BLE001
        J.reply(f"No pude revisar la red: {e}.", _PU_O["lan"])
    finally:
        lan96["busy"] = False


def lan96_watch_tick():
    """Cada 15 minutos, si usted lo pidió para esta red: ¿se conectó alguien nuevo?"""
    if not J.settings.get("lan_watch") or lan96["busy"] or time.time() < lan96["next"]:
        return
    lan96["next"] = time.time() + 900
    store = J._pu_load("red96.json", {"redes": {}})
    if not any(n.get("vigilar") for n in store["redes"].values()):
        return
    lan96["busy"] = True
    try:
        res = J.lan96_scan()
        if res["vigilar"]:
            for d in res["nuevos"][:3]:
                who = d["tipo"] + (f" {d['fabricante']}" if d["fabricante"] and d["fabricante"] not in d["tipo"] else "")
                J.av126_notify("wifi", f"Se conectó a su wifi un aparato que nunca había visto: {who} ({d['ip']}). "
                         "Si lo reconoce, póngale nombre en «muéstrame mi red».", _PU_O["lan"])
    except Exception as e:                                       # noqa: BLE001
        J.log_terminal(f"Vigilancia del wifi: {e}", _PU_O["lan"])
    finally:
        lan96["busy"] = False


def _lan96_voice(text, t):
    op = PU.lan_parse(t)
    if not op:
        return False
    if op == "no_vigilar":
        store = J._pu_load("red96.json", {"redes": {}})
        for n in store["redes"].values():
            n["vigilar"] = False
        J._pu_save("red96.json", store)
        _pu_set(lan_watch=False)
        J.reply("Listo, ya no vigilo el wifi.", _PU_O["lan"])
        return True
    if not J.IS_WIN:
        J.reply("Revisar quién está en la red funciona en Windows.", _PU_O["lan"])
        return True
    if lan96["busy"]:
        J.reply("Ya estoy revisando la red.", _PU_O["lan"])
        return True
    watch = None
    if op == "vigilar":
        _pu_set(lan_watch=True)
        watch = True
    lan96["busy"] = True
    J.reply("Reviso quién está conectado a su red; tarda unos 10 segundos.", _PU_O["lan"])
    J.open_window("/mi-red", "Mi red")
    J.start_job("Revisando la red de la casa", lambda: J._lan96_job(watch), name="mired")
    return True


@J.app.route("/mi-red")
def pu96_lan_page():
    from flask import render_template
    _pu_local()
    return render_template("mired96.html")


@J.app.route("/mi-red/datos")
def pu96_lan_data():
    _pu_local()
    res = lan96["last"]
    if not res:
        return {"aparatos": [], "busy": lan96["busy"], "t": 0}
    store = J._pu_load("red96.json", {"redes": {}})
    known = store["redes"].get(res["red"], {}).get("aparatos", {})
    devs = []
    for d in res["aparatos"]:
        d = dict(d)
        if d.get("mac") in known:
            d["nombre"] = known[d["mac"]].get("nombre", "")
            d["visto_txt"] = time.strftime("%d/%m/%Y", time.localtime(known[d["mac"]].get("visto", res["t"])))
        devs.append(d)
    return {"aparatos": devs, "busy": lan96["busy"], "t": res["t"], "hora": time.strftime("%H:%M", time.localtime(res["t"])),
            "vigilar": bool(store["redes"].get(res["red"], {}).get("vigilar")) and bool(J.settings.get("lan_watch")),
            "resumen": PU.describe_devices(devs, res["nuevos"])}


@J.app.route("/mi-red/escanear", methods=["POST"])
def pu96_lan_rescan():
    _pu_local()
    if not lan96["busy"] and J.IS_WIN:
        lan96["busy"] = True

        def go():
            try:
                J.lan96_scan()
            except Exception as e:                               # noqa: BLE001
                J.log_terminal(f"Mi red: {e}", _PU_O["lan"])
            finally:
                lan96["busy"] = False
        threading.Thread(target=go, daemon=True, name="mired").start()
    return {"ok": True}


@J.app.route("/mi-red/nombre", methods=["POST"])
def pu96_lan_name():
    from flask import request
    _pu_local()
    d = request.get_json(silent=True) or {}
    mac, name = PU.norm_mac(d.get("mac", "")), re.sub(r"\s+", " ", str(d.get("nombre", ""))).strip()[:40]
    res = lan96["last"]
    if not mac or not res:
        return {"ok": False}
    store = J._pu_load("red96.json", {"redes": {}})
    dev = store["redes"].get(res["red"], {}).get("aparatos", {}).get(mac)
    if dev is None:
        return {"ok": False}
    dev["nombre"] = name
    J._pu_save("red96.json", store)
    return {"ok": True}


@J.app.route("/mi-red/vigilar", methods=["POST"])
def pu96_lan_watch():
    from flask import request
    _pu_local()
    on = bool((request.get_json(silent=True) or {}).get("on"))
    res = lan96["last"]
    store = J._pu_load("red96.json", {"redes": {}})
    if res and res["red"] in store["redes"]:
        store["redes"][res["red"]]["vigilar"] = on
        J._pu_save("red96.json", store)
    _pu_set(lan_watch=on or any(n.get("vigilar") for n in store["redes"].values()))
    return {"ok": True}


# ════════════════════════════════════════════════════════════════ 3. VIGILANTE DE INTERNET
nm96 = {"st": None, "saved": 0.0, "busy": False}
_nm96_lock = threading.Lock()


def _nm96_state():
    if nm96["st"] is None:
        st = J._pu_load("internet96.json", None)
        nm96["st"] = st if isinstance(st, dict) and st.get("v") == 1 else PU.nm_new()
    return nm96["st"]


def _nm96_flush(force=False):
    if nm96["st"] is not None and (force or time.time() - nm96["saved"] > 300):
        nm96["saved"] = time.time()
        try:
            J._pu_save("internet96.json", nm96["st"])
        except OSError:
            pass


def nm96_note_speed(r, auto=False):
    """Cualquier medición de velocidad (también las que usted pide) entra al registro."""
    if not r or not r.get("ok"):
        return
    with _nm96_lock:
        PU.nm_add_speed(_nm96_state(), time.time(), r["bajada"], r["subida"], r.get("ping", 0), auto=auto)
    _nm96_flush(force=True)


def nm96_tick():
    """Cada 30 segundos: ¿hay internet? A las horas de medir, la velocidad (si no está en clase ni en una videollamada)."""
    if not J.settings.get("netmon_on", True):
        return
    ok = J._internet_ok()
    with _nm96_lock:
        st = _nm96_state()
        ev = PU.nm_probe(st, time.time(), ok)
    for kind, data in ev:
        if kind == "volvio":
            J.log_terminal(f"Internet: caída de {PU.minutes_text((data['hasta'] - data['desde']) / 60)} anotada.", _PU_O["nm"])
    _nm96_flush(force=bool(ev))
    if ok and not nm96["busy"] and PU.nm_speed_due(st, time.time(), J.settings.get("netmon_speeds", 3)):
        try:
            if J.dnd_reason() in ("clase", "videollamada"):
                return                                           # no le quita internet a la clase ni a la llamada
        except Exception:                                        # noqa: BLE001
            pass
        nm96["busy"] = True
        try:
            r = J.speed_test()
            if r.get("ok"):
                J.nm96_note_speed(r, auto=True)
        finally:
            nm96["busy"] = False


def nm96_report(t="", now=None):
    now = now or time.time()
    a, b, label = PU.period_bounds(t, now)
    with _nm96_lock:
        rep = PU.nm_report(_nm96_state(), a, b, J.settings.get("netmon_plan", 0))
    return rep, label, a, b


def _nm96_voice(text, t):
    cmd = PU.nm_parse(t)
    if not cmd:
        return False
    op, val = cmd
    if op == "plan":
        _pu_set(netmon_plan=val, netmon_on=True)
        J.reply(f"Anotado: su plan es de {val} megas. En el informe le comparo lo que de verdad le llega.", _PU_O["nm"])
        return True
    if op == "no_vigilar":
        _pu_set(netmon_on=False)
        J.reply("Listo, ya no anoto las caídas ni mido la velocidad sola. Lo anotado se queda guardado.", _PU_O["nm"])
        return True
    if op == "vigilar":
        _pu_set(netmon_on=True)
        J.reply("Listo: anoto cada caída del internet y mido la velocidad "
                f"{J.settings.get('netmon_speeds', 3)} veces al día, mientras el computador esté prendido.", _PU_O["nm"])
        return True
    rep, label, a, _b = J.nm96_report(t)
    msg = PU.nm_text(rep, label)
    if not J.settings.get("netmon_on", True):
        msg += " Ojo: el vigilante está apagado; diga «vigila el internet» para encenderlo."
    if rep["n"] or rep["velocidades"]:
        J.open_browser_page(f"/internet-informe?desde={int(a)}&periodo={label.replace(' ', '_')}")
        msg += " Le abrí el informe con fechas y horas, listo para imprimir."
    J.reply(msg, _PU_O["nm"])
    return True


def open_browser_page(path):
    """Para imprimir: en el navegador de siempre (tiene «Imprimir»)."""
    import webbrowser
    webbrowser.open(J.URL + path)


@J.app.route("/internet-informe")
def pu96_nm_page():
    from flask import render_template, request
    _pu_local()
    label = request.args.get("periodo", "este_mes").replace("_", " ")
    rep, label, a, b = J.nm96_report(label)
    fmt = lambda ts: time.strftime("%d/%m/%Y %H:%M", time.localtime(ts))   # noqa: E731
    outs = [{"desde": fmt(o["desde"]), "hasta": "sigue caído" if o.get("ahora") else fmt(o["hasta"]),
             "dur": PU.minutes_text(o["min"]), "nota": "el computador se apagó durante la caída" if o.get("corte") else ""}
            for o in rep["caidas"]]
    sp = [{"t": s["t"], "fecha": fmt(s["t"]), "bajada": s["bajada"], "subida": s["subida"], "ping": s["ping"],
           "bajada_txt": f"{s['bajada']:.1f}".replace(".", ","), "subida_txt": f"{s['subida']:.1f}".replace(".", ","),
           "pct": round(100 * s["bajada"] / rep["plan"]) if rep["plan"] else None} for s in rep["velocidades"]]
    return render_template("internet96.html", resumen=PU.nm_text(rep, label), periodo=label, caidas=outs, vel=sp,
                           plan=rep["plan"], desde=time.strftime("%d/%m/%Y", time.localtime(a)),
                           hasta=time.strftime("%d/%m/%Y %H:%M", time.localtime(b)), vigilado=rep["vigilado_h"],
                           total=PU.minutes_text(rep["minutos"]) if rep["n"] else "")


# ════════════════════════════════════════════════════════════════ 4. FONDO DE PANTALLA DEL DÍA
wall96 = {"busy": False, "next": 0.0}
_WALL96_KEY = r"Control Panel\Desktop"


def _wall96_get_current():
    import ctypes
    buf = ctypes.create_unicode_buffer(1024)
    ctypes.windll.user32.SystemParametersInfoW(0x0073, 1024, buf, 0)        # SPI_GETDESKWALLPAPER
    return buf.value


def _wall96_style(style=None, tile=None):
    """Lee (y si se pide, cambia) cómo se acomoda el fondo: 10 = rellenar."""
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _WALL96_KEY, 0, winreg.KEY_READ | winreg.KEY_SET_VALUE) as k:
        old = []
        for name in ("WallpaperStyle", "TileWallpaper"):
            try:
                old.append(str(winreg.QueryValueEx(k, name)[0]))
            except OSError:
                old.append("")
        if style is not None:
            winreg.SetValueEx(k, "WallpaperStyle", 0, winreg.REG_SZ, str(style))
            winreg.SetValueEx(k, "TileWallpaper", 0, winreg.REG_SZ, str(tile if tile is not None else 0))
    return old


def _wall96_apply(path):
    import ctypes
    if not ctypes.windll.user32.SystemParametersInfoW(0x0014, 0, path, 3):       # SPI_SETDESKWALLPAPER, guardar y avisar
        raise OSError("Windows no aceptó el fondo")


def _wall96_compose(data, out_path):
    """La foto, lista para la pantalla: si no es apaisada (muchas de la NASA), centrada sobre la misma foto desenfocada."""
    from PIL import Image, ImageEnhance, ImageFilter
    im = Image.open(io.BytesIO(data)).convert("RGB")
    W, H = 2560, 1440
    w, h = im.size
    if abs(w / h - W / H) < 0.12:
        if w > 3840:
            im = im.resize((3840, round(h * 3840 / w)), Image.LANCZOS)
        im.save(out_path, "JPEG", quality=92)
        return
    nw, nh, x, y = PU.cover_box(w, h, W // 4, H // 4)
    bg = im.resize((nw, nh), Image.BILINEAR).crop((-x, -y, -x + W // 4, -y + H // 4)).filter(ImageFilter.GaussianBlur(10))
    bg = ImageEnhance.Brightness(bg.resize((W, H), Image.BILINEAR)).enhance(0.45)
    fw, fh, fx, fy = PU.fit_box(w, h, W, H)
    bg.paste(im.resize((fw, fh), Image.LANCZOS), (fx, fy))
    bg.save(out_path, "JPEG", quality=92)


def wall96_fetch(source):
    """→ (info, bytes). Si la NASA hoy publicó un video, usa la foto de Bing."""
    note = ""
    if source == "nasa":
        try:
            info = PU.parse_apod(json.loads(_pu_get(PU.APOD_URL, limit=200_000)))
        except Exception as e:                                   # noqa: BLE001
            info, note = None, f"la NASA no respondió ({e})"
        if info is None:
            note = note or "hoy la NASA publicó un video, no una foto"
            source = "bing"
    if source.startswith("tema:"):                               # 12.139: una foto de lo que usted pidió (Wikimedia Commons)
        vistos = J._pu_load("fondo96.json", {}).get("vistos") or []
        q = source[5:]
        info = PU.parse_commons(json.loads(_pu_get(PU.commons_url(q), limit=3_000_000)), vistos)
        if info is None:
            raise ValueError(f"no encontré una foto grande y apaisada de «{q}»")
    if source == "bing":
        info = PU.parse_bing(json.loads(_pu_get(PU.BING_URL, limit=200_000)))
        if info is None:
            raise ValueError("Bing no mandó la foto de hoy")
    info["nota"] = note
    return info, _pu_get(info["url"], limit=30_000_000, timeout=40)


def wall96_change(source="", quiet=False):
    """Pone el fondo del día. → mensaje para decir."""
    st = J._pu_load("fondo96.json", {})
    src = source or PU.pick_source(J.settings.get("wall_source", "bing"), datetime.date.today().toordinal())
    info, data = J.wall96_fetch(src)
    folder = _pu_dir("fondos")
    path = os.path.join(folder, f"fondo-{datetime.date.today():%Y%m%d}-{info['fuente']}.jpg")
    J._wall96_compose(data, path)
    cur = J._wall96_get_current()
    if not cur.startswith(folder) and cur and os.path.exists(cur):      # el fondo que usted tenía: una copia, por si quiere volver
        keep = os.path.join(_pu_dir(), "fondo_anterior" + (os.path.splitext(cur)[1] or ".jpg"))
        shutil.copyfile(cur, keep)
        st["anterior"] = {"archivo": keep, "estilo": J._wall96_style()}
    J._wall96_style(10, 0)
    J._wall96_apply(path)
    if info.get("id"):
        st["vistos"] = ((st.get("vistos") or []) + [info["id"]])[-40:]
    st.update(actual=dict(info, archivo=path), fecha=datetime.date.today().isoformat(), explicacion="")
    J._pu_save("fondo96.json", st)
    for old in sorted(f for f in os.listdir(folder) if f.startswith("fondo-"))[:-10]:   # guarda los últimos 10
        try:
            os.remove(os.path.join(folder, old))
        except OSError:
            pass
    what = "la imagen astronómica de hoy de la NASA" if info["fuente"] == "nasa" else "esta foto de Wikimedia Commons" if info["fuente"] == "commons" else "la foto del día de Bing"
    msg = (f"Listo, le puse {what}: «{info['titulo']}»." + (f" ({info['nota'].capitalize()}.)" if info.get("nota") else "")
           + " Si quiere saber qué es, pregúnteme «¿qué es este fondo?».")
    if quiet:
        J.log_terminal(msg, _PU_O["wall"])
    return msg


def wall96_restore():
    st = J._pu_load("fondo96.json", {})
    prev = st.get("anterior") or {}
    if not prev.get("archivo") or not os.path.exists(prev["archivo"]):
        return "No tengo guardado el fondo que tenía antes. Puede escogerlo en Configuración › Personalización › Fondo."
    vals = list(prev.get("estilo") or []) + ["", ""]
    J._wall96_style(vals[0] or "10", vals[1] or "0")
    J._wall96_apply(prev["archivo"])
    st.pop("actual", None)
    J._pu_save("fondo96.json", st)
    return "Listo, volví a poner su fondo de antes y dejé de cambiarlo cada día."


def wall96_explain():
    st = J._pu_load("fondo96.json", {})
    info = st.get("actual")
    if not info:
        return PU.explain_fallback(None) + " Diga «cámbiame el fondo de pantalla» para estrenar uno."
    if st.get("explicacion"):
        return st["explicacion"]
    out = ""
    try:
        if info.get("texto"):
            J.esc_scan(info["texto"], "la explicación de la NASA")
        out = (J.ai_chat([{"role": "system", "content": "Eres Jarvis. Respondes en español, breve, para decirlo en voz alta."},
                          {"role": "user", "content": PU.explain_prompt(info)}], max_tokens=220) or "").strip()
    except Exception:                                            # noqa: BLE001
        out = ""
    head = PU.explain_fallback(info)
    msg = head + (" " + out if out else "")
    st["explicacion"] = msg
    J._pu_save("fondo96.json", st)
    return msg


def wall96_save_copy():
    st = J._pu_load("fondo96.json", {})
    info = st.get("actual")
    if not info or not os.path.exists(info.get("archivo", "")):
        return "Ahora no tiene puesto un fondo del día."
    dest_dir = os.path.join(os.path.expanduser("~"), "Pictures", "Fondos de Jarvis")
    os.makedirs(dest_dir, exist_ok=True)
    dest = PU.unique_path(dest_dir, PU.safe_name((info.get("titulo") or "Fondo")[:60]) + ".jpg")
    shutil.copyfile(info["archivo"], dest)
    return f"Guardado en Imágenes, carpeta «Fondos de Jarvis», como «{os.path.basename(dest)}»."


def wall96_tick():
    """Cada mañana (desde las 6), si usted lo pidió: el fondo nuevo."""
    if not J.settings.get("wall_daily") or wall96["busy"] or time.time() < wall96["next"] or not J.IS_WIN:
        return
    wall96["next"] = time.time() + 1800
    if datetime.datetime.now().hour < 6 or J.net["offline"]:
        return
    if J._pu_load("fondo96.json", {}).get("fecha") == datetime.date.today().isoformat():
        return
    wall96["busy"] = True
    try:
        J.wall96_change(quiet=True)
    except Exception as e:                                       # noqa: BLE001
        J.log_terminal(f"Fondo del día: {e}", _PU_O["wall"])
    finally:
        wall96["busy"] = False


def _wall96_job(op, src):
    try:
        if op == "anterior":
            _pu_set(wall_daily=False)
            J.reply(J.wall96_restore(), _PU_O["wall"])
            return
        msg = J.wall96_change(src)
        if op == "diario":
            _pu_set(wall_daily=True)
            msg += " Desde mañana le pongo uno nuevo cada día; para dejarlo, diga «deja de cambiar el fondo»."
        J.reply(msg, _PU_O["wall"])
    except Exception as e:                                       # noqa: BLE001
        J.reply(f"No pude cambiar el fondo: {e}.", _PU_O["wall"])
    finally:
        wall96["busy"] = False


def _wall96_voice(text, t):
    tema = PU.wall_tema(t)
    op = "tema" if tema else PU.wall_parse(t)
    if not op:
        return False
    if op == "que_es":
        J.start_job("Mirando el fondo", lambda: J.reply(J.wall96_explain(), _PU_O["wall"]), name="fondo")
        return True
    if op == "no_diario":
        _pu_set(wall_daily=False)
        J.reply("Listo, ya no le cambio el fondo cada día. Si quiere su fondo de antes, diga «vuelve al fondo anterior».", _PU_O["wall"])
        return True
    if op == "guardar":
        J.reply(J.wall96_save_copy(), _PU_O["wall"])
        return True
    if not J.IS_WIN:
        J.reply("Cambiar el fondo de pantalla funciona en Windows.", _PU_O["wall"])
        return True
    if op != "anterior" and J.is_offline():
        J.reply("Para traer la foto del día necesito internet.", _PU_O["wall"])
        return True
    if wall96["busy"]:
        J.reply("Ya lo estoy cambiando.", _PU_O["wall"])
        return True
    src = "tema:" + tal_cual(text, tema) if tema else PU.wall_source_in(t)
    if src and op in ("ahora", "diario"):
        _pu_set(wall_source=src)
    wall96["busy"] = True
    if op != "anterior":
        J.reply(f"Busco una foto de {src[5:]}." if tema else "Traigo la foto de hoy.", _PU_O["wall"])
    J.start_job("Fondo de pantalla", lambda: J._wall96_job(op, src), name="fondo")
    return True


# ════════════════════════════════════════════════════════════════ ARRANQUE Y VOZ
pu96 = {"thread": None}


def _pu96_loop():
    n = 0
    while True:
        for fn in (J.nm96_tick,) + ((J.lan96_watch_tick, J.wall96_tick) if n % 2 == 0 else ()):
            try:
                fn()
            except Exception as e:                               # noqa: BLE001
                J.log_terminal(f"{fn.__name__}: {e}", "SISTEMA")
        if xf96["token"] and time.time() - xf96["t"] > XF96_IDLE:
            J.xf96_close()
        n += 1
        time.sleep(30)


def pu96_start():
    if pu96["thread"] is None:
        pu96["thread"] = threading.Thread(target=_pu96_loop, daemon=True, name="puente96")
        pu96["thread"].start()


def puente96_voice(text, t):
    for fn in (_xf96_voice, _lan96_voice, _nm96_voice, _wall96_voice):
        if fn(text, t):
            return True
    return False


__all__ = ["xf96_tips", "_xf96_server_ok", "_xf96_neighbors", "xf96_urls", "xf96_diagnose", "_xf96_check_job", "pu96_xf_settings", "pu96_xf_recheck", "xf96", "xf96_folder", "xf96_url", "xf96_public", "xf96_open", "xf96_close", "pu96_xf_page", "pu96_xf_state",
           "pu96_xf_share", "pu96_xf_remove", "pu96_xf_folder", "pu96_xf_close", "pu96_xf_phone", "pu96_xf_upload", "pu96_xf_list",
           "pu96_xf_download", "lan96", "lan96_scan", "lan96_watch_tick", "pu96_lan_page", "pu96_lan_data", "pu96_lan_rescan",
           "pu96_lan_name", "pu96_lan_watch", "nm96", "nm96_note_speed", "nm96_tick", "nm96_report", "open_browser_page",
           "pu96_nm_page", "wall96", "wall96_fetch", "wall96_change", "wall96_restore", "wall96_explain", "wall96_save_copy",
           "wall96_tick", "pu96", "pu96_start", "puente96_voice",
           "_pu_load", "_pu_save", "_pu_run", "_lan96_wake", "_lan96_names", "_lan96_oui", "_lan96_job", "_wall96_get_current",
           "_wall96_style", "_wall96_apply", "_wall96_compose", "_wall96_job"]
