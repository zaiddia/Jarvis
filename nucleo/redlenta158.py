"""12.158: «¿por qué está lento el internet?»: mide la señal, el router, internet y la velocidad, y dice dónde está el problema.
No cambia nada del equipo. La lógica está en redlenta.py. Los nombres globales de Jarvis se usan como J.<nombre>."""
import socket
import threading
import time

import puente as PU
import redlenta as RL
from nucleo import J

rl158 = {"busy": False, "ult": None}


def _rl_usa158():
    """(Mbps que este PC está bajando ahora, programas con más conexiones abiertas)."""
    try:
        import psutil
        a = psutil.net_io_counters().bytes_recv
        time.sleep(2)
        mb = (psutil.net_io_counters().bytes_recv - a) * 8 / 2e6
        cu = {}
        if mb >= 3:
            for c in psutil.net_connections(kind="tcp"):
                if c.status == "ESTABLISHED" and c.pid and c.raddr and not c.raddr.ip.startswith("127."):
                    cu[c.pid] = cu.get(c.pid, 0) + 1
        quien = [psutil.Process(p).name().rsplit(".", 1)[0] for p, _n in sorted(cu.items(), key=lambda x: -x[1])[:4]]
        return mb, list(dict.fromkeys(quien))
    except Exception:                                       # noqa: BLE001
        return 0.0, []


def _rl_dns158():
    """Lo que tarda en encontrar una página (la del medio de tres)."""
    v = []
    for h in ("www.wikipedia.org", "www.mineducacion.gov.co", "www.bbc.com"):
        t0 = time.perf_counter()
        try:
            socket.getaddrinfo(h, 443)
            v.append((time.perf_counter() - t0) * 1000)
        except OSError:
            v.append(2000.0)
    return sorted(v)[1]


def _rl_ping158(ip):
    try:
        return RL.lee_ping(J._pu_run(["ping", "-n", "10", "-w", "1000", ip], timeout=40))
    except Exception:                                       # noqa: BLE001
        return {"perdidos": 0, "ms": None, "max": None}


def rl158_mide():
    d = {"hay": J._internet_ok(), "plan": J.settings.get("netmon_plan", 0)}
    try:
        d["wifi"] = RL.lee_wifi(J._pu_run(["netsh", "wlan", "show", "interfaces"]))
    except Exception:                                       # noqa: BLE001
        d["wifi"] = {}
    try:
        gw = PU.parse_gateway(J._pu_run(["ipconfig"]), J.lan_ip())
    except Exception:                                       # noqa: BLE001
        gw = ""
    d["usando"], d["quien"] = _rl_usa158()
    res, ths = {}, []
    for k, ip in (("router", gw), ("internet", "1.1.1.1" if d["hay"] else "")):
        if ip:
            ths.append(threading.Thread(target=lambda k=k, ip=ip: res.__setitem__(k, _rl_ping158(ip)), daemon=True))
            ths[-1].start()
    for th in ths:
        th.join(45)
    d.update(res)
    if d["hay"]:
        d["dns"] = _rl_dns158()
        v = J.speed_test()
        if v.get("ok"):
            d.update(bajada=v["bajada"], subida=v["subida"])
            J.nm96_note_speed(v)
    return d


def _rl_job158():
    try:
        d = J.rl158_mide()
        r = RL.diagnostica(d)
        rl158["ult"] = (time.time(), d, r)
        J.notify(RL.frase(d, r), "INTERNET")
    except Exception as e:                                  # noqa: BLE001
        J.notify(f"No pude revisar el internet: {str(e)[:140]}.", "INTERNET")
    finally:
        rl158["busy"] = False


def redlenta158_voice(text, t):
    q = RL.pide(text)
    if q == "velocidad":
        return J.net_skills_voice("mide mi internet", "mide mi internet")
    if not q:
        return False
    if not J.IS_WIN:
        J.reply("Revisar la señal y el router funciona en Windows. La velocidad sí te la mido: di «mide mi internet».", "INTERNET")
        return True
    if rl158["busy"]:
        J.reply("Ya lo estoy revisando.", "INTERNET")
        return True
    rl158["busy"] = True
    J.reply("Reviso la señal, el router, tu proveedor y la velocidad; tarda unos 40 segundos.", "INTERNET")
    J.start_job("Revisando por qué está lento el internet", _rl_job158, name="internet-lento")
    return True


__all__ = ["rl158", "rl158_mide", "redlenta158_voice"]
