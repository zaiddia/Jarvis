"""12.162: el celular y el PC se encuentran de verdad.

Tres arreglos: el QR lleva todas las direcciones del PC (no una sola, que a veces era la de un adaptador virtual), un botón deja entrar
al celular por el firewall de Windows, y, si tú lo enciendes, hay un camino por internet para cuando no están en la misma wifi o el
módem aísla los aparatos. Ese camino usa ntfy.sh (gratis, sin cuenta) con el mismo sobre cifrado de siempre: el servicio solo ve texto
cifrado. Por ahí solo van órdenes y respuestas; la pantalla, los cursos y las grabaciones siguen yendo por la wifi.
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import base64
import ctypes
import hashlib
import json
import os
import re
import sys
import threading
import time
import urllib.request

from nucleo import J

re162 = {"hilo": None, "fin": False, "agenda": [], "agenda_t": 0.0, "agenda_hilo": None, "visto": None, "estado": ""}
SITIO162 = "https://ntfy.sh/"
TROZO162 = 3000                                            # cada aviso de ntfy admite 4.096 bytes
RUTAS162 = ("/api/estado", "/api/orden", "/api/aprobar")
_O162R = "CELULAR"
_lk162r = threading.Lock()


def re162_canal():
    return "jarvis" + hashlib.sha256(b"jarvis-relevo-v1:" + J.settings["mobile_token"].encode()).hexdigest()[:40]


def re162_url():
    """La dirección del QR: la primera sirve de página web; las demás y el camino por internet los aprovecha la app."""
    ips = J.lan_ips()
    return (f"http://{ips[0] if ips else '127.0.0.1'}:{J.settings['mobile_port']}/?k={J.settings['mobile_token']}"
            + (f"&ips={','.join(ips[1:4])}" if len(ips) > 1 else "") + ("&net=1" if J.settings["mobile_net"] else ""))


def re162_agenda(espera=0.8):
    """La agenda de hoy sin hacer esperar al celular: consultar los calendarios puede tardar más de lo que él aguanta."""
    with _lk162r:
        h = re162["agenda_hilo"]
        if time.time() - re162["agenda_t"] > 60 and not (h and h.is_alive()):
            def trae():
                try:
                    re162["agenda"] = J.agenda("hoy", with_day=False)
                except Exception as e:                       # noqa: BLE001  (sin agenda el panel igual funciona)
                    J.log_terminal(f"Agenda para el celular: {str(e)[:100]}", "AVISO")
                re162["agenda_t"] = time.time()
            h = re162["agenda_hilo"] = threading.Thread(target=trae, daemon=True, name="agenda-celular")
            h.start()
    if h:
        h.join(espera)
    return re162["agenda"]


def re162_vio(ip, via):
    """El celular entró: se anota para mostrarlo en Ajustes."""
    nuevo = not re162["visto"] or time.time() - re162["visto"]["t"] > 600
    re162["visto"] = {"t": time.time(), "ip": ip, "via": via}
    if nuevo:
        J.socketio.emit("mobile_visto", re162_visto())


def re162_visto():
    v = re162["visto"]
    return {"hace": int(time.time() - v["t"]), "via": v["via"]} if v else None


# ------------------------------------------------------------------ el camino por internet
def re162_red(url, cuerpo=None, espera=15):
    r = urllib.request.Request(url, data=cuerpo, headers={"User-Agent": "Jarvis", "Content-Type": "text/plain"})
    return urllib.request.urlopen(r, timeout=espera)


def re162_resume(d):
    """El estado sin lo que no cabe por internet."""
    c = d.get("cuerpo")
    if not isinstance(c, dict):
        return d
    c = {k: v for k, v in c.items() if k not in ("cards", "timers")}
    c["chat"] = [dict(m, text=str(m.get("text") or "")[:500]) for m in (c.get("chat") or [])[-4:]]
    if "text" in c:
        c["text"] = str(c["text"])[:6000]
    return dict(d, cuerpo=c)


def re162_atiende(msg):
    """Un aviso de ntfy → los pedazos de la respuesta que se publican (lista vacía: no es para mí, o está repetido)."""
    d, err = J.sobre_recibe(json.loads(msg))
    if err or d["ruta"] not in RUTAS162:
        return []
    re162_vio("", "internet")
    r = re162_resume(J.sobre_hace(d))
    r["para"] = d["id"]                                    # así el celular sabe que es la respuesta a lo suyo
    txt = json.dumps(J.sobre_cerrar(r))
    n = (len(txt) + TROZO162 - 1) // TROZO162
    return [json.dumps({"i": d["id"], "k": k, "n": n, "p": txt[k * TROZO162:(k + 1) * TROZO162]}) for k in range(n)]


def _escucha162():
    visto, pausa = int(time.time()), 3
    while not re162["fin"]:
        tok = J.settings["mobile_token"]
        try:
            with J.re162_red(f"{SITIO162}{re162_canal()}/json?since={visto}", espera=120) as f:    # manda señal de vida cada 45 s
                re162["estado"] = "listo"
                for ln in f:
                    if re162["fin"] or tok != J.settings["mobile_token"]:
                        break
                    pausa = 3
                    try:
                        m = json.loads(ln)
                    except ValueError:
                        continue
                    if m.get("event") != "message":
                        continue
                    visto = max(visto, int(m.get("time") or 0))
                    threading.Thread(target=_contesta162, args=(str(m.get("message") or ""),), daemon=True, name="relevo-orden").start()
        except Exception as e:                              # noqa: BLE001  (sin internet, o el sitio cortó: se vuelve a conectar)
            re162["estado"] = "sin internet" if not isinstance(e, urllib.request.HTTPError) else f"ntfy respondió {e.code}"
        fin = time.time() + pausa
        while time.time() < fin and not re162["fin"]:
            time.sleep(0.5)
        pausa = min(pausa * 2, 300)


def _contesta162(msg):
    try:
        for p in re162_atiende(msg):
            J.re162_red(f"{SITIO162}{re162_canal()}r", p.encode()).close()
    except Exception as e:                                  # noqa: BLE001
        J.log_terminal(f"Celular por internet: {str(e)[:120]}", "AVISO")


def re162_aplica():
    """Enciende o apaga el camino por internet según los ajustes."""
    if os.environ.get("JARVIS_PRUEBAS"):
        return
    want = bool(J.settings["mobile_net"] and J.settings["mobile_enabled"] and J.settings["mobile_token"])
    h = re162["hilo"]
    if want and not (h and h.is_alive() and not re162["fin"]):
        if h and h.is_alive():
            h.join(3)
        re162["fin"] = False
        re162["hilo"] = threading.Thread(target=_escucha162, daemon=True, name="relevo")
        re162["hilo"].start()
    elif not want and h:
        re162["fin"] = True


# ------------------------------------------------------------------ el firewall de Windows
def re162_script(exe, puerto):
    """Lo que se corre con permiso de administrador: quita el bloqueo de Jarvis y deja entrar solo a los aparatos de la misma red, solo por ese puerto."""
    exe = str(exe).replace("'", "''")
    return ("$ErrorActionPreference='SilentlyContinue';"
            f"Get-NetFirewallApplicationFilter -Program '{exe}' | Get-NetFirewallRule | Where-Object {{$_.Direction -eq 'Inbound' -and $_.Action -eq 'Block'}} | Disable-NetFirewallRule;"
            "Remove-NetFirewallRule -Name 'JarvisCelular';"
            f"New-NetFirewallRule -Name 'JarvisCelular' -DisplayName 'Jarvis: celular en la misma red' -Direction Inbound -Action Allow -Protocol TCP -LocalPort {int(puerto)} -RemoteAddress LocalSubnet -Profile Any")


def _regla162():
    code, out = J._pc_ps("$r=Get-NetFirewallRule -Name 'JarvisCelular' -ErrorAction SilentlyContinue; if($r){($r | Get-NetFirewallPortFilter).LocalPort}", 40)
    return code == 0 and str(J.settings["mobile_port"]) in re.findall(r"\d+", str(out))


def re162_permite():
    """Abre el aviso de Windows que pide permiso; si lo aceptas, crea la regla. → (ok, mensaje)."""
    if not J.IS_WIN:
        return False, "Esto solo hace falta en Windows."
    cod = base64.b64encode(re162_script(sys.executable, J.settings["mobile_port"]).encode("utf-16-le")).decode()
    r = ctypes.windll.shell32.ShellExecuteW(None, "runas", "powershell.exe", f"-NoProfile -NonInteractive -WindowStyle Hidden -EncodedCommand {cod}", None, 0)
    if int(r) <= 32:
        return False, "No cambié nada: Windows necesita que aceptes el permiso."
    for _ in range(8):
        time.sleep(2)
        if _regla162():
            J.xf96["diag"] = None
            return True, "Listo: el firewall ya deja entrar al celular. Vuelve a probar desde la app."
    return False, "Windows no creó el permiso. Si tienes otro antivirus con firewall, permite Jarvis allí."


def re162_revisa():
    """Por qué no conecta, en orden de importancia. → lista de {"e": ok|mal|?, "txt"}."""
    J.xf96_diagnose(force=True)
    d = J.xf96["diag"] or {}
    import puente
    out = [{"e": e, "txt": t} for e, t in puente.xf_checklist(d)]
    if J.IS_WIN and d.get("firewall") in ("bloqueado", "sin_regla") and _regla162():
        out = [{"e": "ok", "txt": "El firewall de Windows deja entrar al celular"} if "firewall de Windows" in x["txt"] else x for x in out]
    elif d.get("firewall") in ("bloqueado", "sin_regla"):
        out.append({"e": "mal", "txt": "Toca «Permitir en el firewall» y acepta el aviso de Windows."})
    if d.get("vecinos") == 0 and not J.settings["mobile_net"]:
        out.append({"e": "mal", "txt": "Tu módem parece aislar los aparatos. Enciende «También por internet»."})
    return out


@J.socketio.on("relevo162")
def handle_relevo162(data=None):
    a = str((data or {}).get("a") or "") if isinstance(data, dict) else ""
    if J.lk_locked():
        return {"ok": False, "msg": "Jarvis tiene el candado puesto."}
    if a == "firewall":
        ok, msg = re162_permite()
        return {"ok": ok, "msg": msg}
    if a == "revisa":
        return {"ok": True, "lista": re162_revisa()}
    return {"ok": True, "visto": re162_visto(), "net": re162["estado"] if J.settings["mobile_net"] else ""}


_NOCON162 = re.compile(r"^(?:jarvis )?(?:por que )?(?:no (?:se )?(?:conecta|empareja|vincula)|no puedo (?:conectar|emparejar|vincular)) (?:el|mi|con el|con mi) (?:celular|telefono|movil)$")


def relevo162_voice(text, t):
    if _NOCON162.match(t):
        J.reply("Reviso la red y el firewall…", _O162R)

        def work():
            mal = [x["txt"] for x in re162_revisa() if x["e"] == "mal"]
            J.notify(("Encontré esto: " + " ".join(x.rstrip(".") + "." for x in mal[:3])) if mal else "De este lado todo está bien. Revisa que el celular esté en la misma wifi, sin VPN, y vuelve a escanear el QR. "
                     "Si sigue igual, enciende «También por internet» en Ajustes › Windows y celular.", _O162R)
        J.start_job("Revisando la conexión del celular", work, "relevo162")
        return True
    return False


__all__ = ["re162", "re162_agenda", "re162_aplica", "re162_atiende", "re162_canal", "re162_permite", "re162_red", "re162_revisa", "re162_script", "re162_url", "re162_vio", "re162_visto", "relevo162_voice", "handle_relevo162"]
