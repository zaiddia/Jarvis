"""12.154: la memoria de lo que viste: «¿dónde estaba la página de fracciones que abrí el martes?», «¿qué estaba viendo ayer a las 3?», «ábrelo».

Viene apagada. Encendida, cada 15 segundos anota el título, la dirección y un trozo del texto de la ventana que estás usando; no guarda imágenes ni
manda nada a internet. No anota bancos, contraseñas, correos, chats, salud ni navegación privada, y borra sola lo de más de 30 días.
La lógica está en vistos.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import os
import re
import threading
import time
import webbrowser

import skills
import vistos as VI
from nucleo import J
from nucleo.manos124 import _back124, _run124

vi154 = {"on": False, "th": None, "hoy": [], "dia": None, "ult": None, "sucio": False, "hits": [], "t": 0.0, "ve": None, "n": 0}
_vi_lock154 = threading.RLock()
_NAV154 = {"chrome", "msedge", "brave", "opera", "firefox", "vivaldi"}


def vi154_carpeta():
    return os.path.join(J.CONFIG_DIR, "vistos")


class VeVistos154:
    def frente(self):
        h = skills.user32.GetForegroundWindow()
        return h, skills._title_of(h), _back124().programa(skills._pid_of(h)) or ""

    def ocioso(self):
        return J._idle_seconds()

    def lee(self, h, exe):
        """→ (dirección, texto visible)"""
        def go():
            import uiautomation as auto
            w, url, txt = auto.ControlFromHandle(h), "", ""
            t0, nav = time.time(), exe.lower() in _NAV154
            for c, _d in auto.WalkControl(w, includeTop=False, maxDepth=14):
                if time.time() - t0 > 2.5 or txt and (url or not nav):
                    break
                ty = c.ControlTypeName
                if nav and not url and ty == "EditControl":
                    v = c.GetPattern(auto.PatternId.ValuePattern)
                    url = VI.limpia_url(v.Value if v else "")
                elif ty in ("DocumentControl", "EditControl") and not txt and not c.IsPassword:
                    p = c.GetPattern(auto.PatternId.TextPattern)
                    if p:
                        txt = " ".join(r.GetText(VI.MAX_TXT) for r in p.GetVisibleRanges()[:60])[:VI.MAX_TXT * 2]
            return url, re.sub(r"\s+", " ", txt).strip()[:VI.MAX_TXT]
        try:
            return _run124(go, 6)
        except Exception:                               # noqa: BLE001  (ese programa no se deja leer: queda el título)
            return "", ""


def _vi_guarda154():
    with _vi_lock154:
        if vi154["sucio"] and vi154["dia"]:
            VI.guarda_dia(vi154_carpeta(), vi154["dia"], vi154["hoy"])
            vi154["sucio"] = False


def vi154_mira(ve, ahora=None):
    """Una mirada. → ¿quedó un apunte nuevo?"""
    ahora = ahora or datetime.datetime.now()
    if J.private_on() or J.lk_locked() or ve.ocioso() > 90:
        vi154["ult"] = None
        return False
    h, titulo, exe = ve.frente()
    lista = J.settings.get("seen_exclude", "")
    if not h or J.pa158_de(exe, titulo) == "nunca" or not VI.se_guarda(exe, titulo, "", J.SENSITIVE_TITLES, lista):
        vi154["ult"] = None
        return False
    if vi154["ult"] != (exe, titulo):                   # hay que verla dos miradas seguidas: lo que pasó de largo no se anota
        vi154["ult"] = (exe, titulo)
        return False
    with _vi_lock154:
        if vi154["dia"] != ahora.date():
            _vi_guarda154()
            vi154.update(dia=ahora.date(), hoy=VI.lee_dia(vi154_carpeta(), ahora.date()))
            VI.purga(vi154_carpeta(), ahora.date(), int(J.settings.get("seen_days", VI.DIAS)))
        u = vi154["hoy"][-1] if vi154["hoy"] else None
        if u and (u["exe"], u["titulo"]) == (exe, titulo) and u.get("txt"):
            u["fin"], vi154["sucio"] = ahora.strftime("%H:%M"), True
            return False
    url, txt = ve.lee(h, exe)
    if not VI.se_guarda(exe, titulo, url, J.SENSITIVE_TITLES, lista):
        return False
    with _vi_lock154:
        nuevo = VI.anota(vi154["hoy"], {"exe": exe, "titulo": re.sub(r" [-–—] (?:Google Chrome|Microsoft\W*Edge|Brave|Mozilla Firefox|Opera|Personal)$", "", titulo), "url": url, "txt": txt}, ahora)
        vi154["sucio"] = True
    return nuevo


def _vi_ciclo154():
    ve = vi154["ve"] or VeVistos154()
    try:
        while vi154["on"]:
            time.sleep(15)
            try:
                vi154_mira(ve)
                vi154["n"] += 1
                if vi154["n"] % 8 == 0:
                    _vi_guarda154()
            except Exception as e:                      # noqa: BLE001
                J.note_error("MEMORIA", e)
                time.sleep(60)
    finally:
        _vi_guarda154()


def vi154_pon(on):
    if on and not J.IS_WIN and vi154["ve"] is None:
        return "Eso funciona en Windows."
    if on and (not vi154["on"] or not vi154["th"] or not vi154["th"].is_alive()):
        vi154.update(on=True, th=threading.Thread(target=_vi_ciclo154, daemon=True, name="vistos"))
        vi154["th"].start()
    elif not on:
        vi154["on"] = False
        _vi_guarda154()
    return ""


def vi154_borra(desde, hasta):
    with _vi_lock154:
        _vi_guarda154()
        n = VI.borra(vi154_carpeta(), desde, hasta)
        vi154.update(dia=None, hoy=[], ult=None, hits=[])
    return n


def vi154_abre(x):
    """Vuelve a abrir lo que se vio: la página, o la ventana si sigue abierta. → lo que se dice"""
    if x.get("url", "").startswith(("http://", "https://")):
        webbrowser.open(x["url"])
        return f"Te abrí «{x['titulo'][:80]}»."
    for w in (skills.list_windows() if J.IS_WIN else []):
        if x["titulo"] in (w.get("title") or ""):
            skills.focus_window(w["hwnd"])
            return f"Aquí está «{x['titulo'][:80]}»."
    return f"Eso fue en {x['exe']}, con el título «{x['titulo'][:80]}». Ya no está abierto y no tiene una dirección web para volver a abrirlo."


def _vi_dice154(L, hoy):
    x = L[0]
    s = f"«{x['titulo'][:90]}», {VI.dia_txt(x['dia'], hoy)} a las {VI.hora_txt(x['h'])}, en {x['exe']}."
    if len(L) > 1:
        s += f" También encontré {'otra' if len(L) == 2 else f'otras {len(L) - 1}'}: " + "; ".join(f"{i}, «{y['titulo'][:50]}»" for i, y in enumerate(L[1:3], 2)) + "."
    return s


_VI_ABRE154 = re.compile(r"^(?:jarvis )?(?:si )?(?:abre(?:la|lo)|abremel[ao]|abre (?:la|el) (primer[ao]|segund[ao]|tercer[ao]|1|2|3)|llevame ahi)$")


def vistos154_voice(text, t):
    hoy = datetime.date.today()
    m = _VI_ABRE154.match(t)
    if m and vi154["hits"] and time.time() - vi154["t"] < 180:
        if getattr(J._tl, "remote", False):
            J.reply("Eso lo abro en el computador; desde el celular te lo puedo decir, pero no abrir.", "MEMORIA")
            return True
        i = {"p": 0, "1": 0, "s": 1, "2": 1, "t": 2, "3": 2}[m.group(1)[0]] if m.group(1) else 0
        J.reply(vi154_abre(vi154["hits"][i]) if i < len(vi154["hits"]) else f"Solo encontré {len(vi154['hits'])}.", "MEMORIA")
        return True
    p = VI.pide(t, hoy)
    if not p:
        return False
    _vi_guarda154()
    expl = bool(re.search(r"\b(?:vi|vimos|lei|leimos|abri|mire|encontre|estaba viendo|estaba leyendo|estuve viendo|estuve leyendo|tenia abiert[ao])\b", t))
    if p[0] in ("busca", "dia") and not vi154["on"] and not VI.dias_guardados(vi154_carpeta()):
        if p[0] == "busca" and not expl:
            return False
        J.reply("No lo sé, porque la memoria de pantalla está apagada. Si dices «activa la memoria de pantalla», desde hoy podré contestarte eso.", "MEMORIA")
        return True
    if getattr(J._tl, "via", None) in ("enlace", "mcp"):
        J.reply("La memoria de pantalla solo la uso contigo, no con un enlace ni con otra IA.", "MEMORIA")
        return True
    if p[0] in ("on", "off"):
        mal = vi154_pon(p[0] == "on")
        if not mal:
            J.settings["seen_on"] = p[0] == "on"
            J.save_settings_file()
            J.socketio.emit("settings_updated", J.public_settings())
        J.reply(mal or ("Memoria de pantalla encendida. Anoto el título, la dirección y algo del texto de lo que abras, solo en este equipo y por "
                        f"{J.settings.get('seen_days', VI.DIAS)} días. No anoto bancos, claves, correos, chats, salud ni ventanas privadas. Luego pregúntame «¿dónde vi…?»." if p[0] == "on" else
                        "La apagué. Lo que ya había sigue guardado; si quieres quitarlo, di «borra la memoria de pantalla»."), "MEMORIA")
        return True
    if p[0] == "abre":
        J.open_window("/vistos", "Lo que viste")
        J.reply("Te abro lo que has visto." if vi154["on"] else "Te lo abro. Ojo: la memoria de pantalla está apagada.", "MEMORIA")
        return True
    if p[0] == "borra":
        ahora = datetime.datetime.now()
        if p[1] is None:
            d0, d1 = datetime.datetime(2000, 1, 1), ahora
        elif isinstance(p[1], datetime.timedelta):
            d0, d1 = ahora - p[1], ahora
        else:
            d0, d1 = datetime.datetime.combine(p[1], datetime.time()), datetime.datetime.combine(p[2], datetime.time(23, 59))

        def ok():
            n = vi154_borra(d0, d1)
            J.reply(f"Listo, borré {n} {'apunte' if n == 1 else 'apuntes'}." if n else "No había nada guardado de ese tiempo.", "MEMORIA")
        if p[1] is None:
            J.request_approval("borrar", "Borrar toda la memoria de pantalla", "No se puede deshacer.", on_ok=ok, on_no=lambda: J.reply("Vale, la dejo.", "MEMORIA"),
                               say="Borro todo lo que tengo de tu pantalla. No se puede deshacer. ¿Lo hago?")
        else:
            ok()
        return True
    if p[0] == "busca":
        L = VI.busca(vi154_carpeta(), p[1], hoy, p[2], p[3], p[4], p[5])
        if not L and p[2]:                              # a veces uno se equivoca de día
            L = VI.busca(vi154_carpeta(), p[1], hoy)
            pre = "Ese día no, pero " if L else ""
        else:
            pre = ""
        if not L:
            if not expl:
                return False
            J.reply(f"No encontré nada sobre «{p[1] or 'eso'}» en lo que has visto.", "MEMORIA")
            return True
        vi154.update(hits=L, t=time.time())
        J.reply((pre + "e" if pre else "E") + "ra " + _vi_dice154(L, hoy) + " Di «ábrela» y te la abro.", "MEMORIA")
        return True
    L = sorted((dict(x, dia=d.isoformat()) for d in VI.dias_guardados(vi154_carpeta()) if p[1] <= d <= p[2] for x in VI.lee_dia(vi154_carpeta(), d)
                if p[3] <= int(x["fin"][:2]) and int(x["h"][:2]) < p[4]), key=lambda x: (x["dia"], x["h"]))
    if not L:
        J.reply("No tengo nada anotado de ese rato.", "MEMORIA")
        return True
    vi154.update(hits=L[-12:][::-1], t=time.time())
    ver = {}
    for x in L:
        ver.setdefault(x["titulo"], x)
    vs = list(ver.values())
    J.reply(f"{VI.dia_txt(L[0]['dia'], hoy).capitalize()}: " + "; ".join(f"a las {VI.hora_txt(x['h'])}, «{x['titulo'][:60]}»" for x in vs[:5]) +
            (f" y {len(vs) - 5} más. Di «abre lo que he visto» para verlas todas" if len(vs) > 5 else "") + ".", "MEMORIA")
    return True


@J.app.route("/vistos")
def vistos154_page():
    from flask import abort, render_template, request
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)
    return render_template("vistos154.html", version=J.VERSION)


@J.socketio.on("vistos154")
def handle_vistos154(data=None):
    d, msg, hoy = data or {}, "", datetime.date.today()
    if J.lk_locked():
        return {"ok": False, "msg": "Jarvis está bloqueado: escribe tu PIN."}
    a = str(d.get("accion") or "")
    _vi_guarda154()
    try:
        dia = datetime.date.fromisoformat(str(d.get("dia") or hoy.isoformat()))
    except ValueError:
        dia = hoy
    if a == "on":
        msg = vi154_pon(bool(d.get("on")))
        if not msg:
            J.settings["seen_on"] = bool(d.get("on"))
            J.save_settings_file()
    elif a == "borra_dia":
        n = vi154_borra(datetime.datetime.combine(dia, datetime.time()), datetime.datetime.combine(dia, datetime.time(23, 59)))
        msg = f"Borré {n} apuntes."
    elif a == "borra_uno":
        with _vi_lock154:
            L = VI.lee_dia(vi154_carpeta(), dia)
            q = [x for x in L if not (x["h"] == d.get("h") and x["titulo"] == d.get("titulo"))]
            VI.guarda_dia(vi154_carpeta(), dia, q)
            vi154.update(dia=None, hoy=[])
        msg = "Borrado."
    elif a == "abrir":
        x = next((x for x in VI.lee_dia(vi154_carpeta(), dia) if x["h"] == d.get("h") and x["titulo"] == d.get("titulo")), None)
        msg = vi154_abre(x) if x else "Ese apunte ya no está."
    q = str(d.get("q") or "").strip()
    if q:
        d0, d1, h0, h1, resto = VI.cuando(VI.norm(q), hoy)
        items = VI.busca(vi154_carpeta(), resto, hoy, d0, d1, h0, h1, 60)
    else:
        items = [dict(x, dia=dia.isoformat()) for x in reversed(VI.lee_dia(vi154_carpeta(), dia))]
    return {"ok": True, "msg": msg, "on": vi154["on"], "dia": dia.isoformat(), "dias": [x.isoformat() for x in VI.dias_guardados(vi154_carpeta())], "guarda": int(J.settings.get("seen_days", VI.DIAS)),
            "items": [{"h": x["h"], "fin": x["fin"], "exe": x["exe"], "titulo": x["titulo"], "url": x["url"], "txt": x["txt"][:220], "dia": x["dia"], "cuando": VI.dia_txt(x["dia"], hoy)} for x in items]}


def vistos154_start():
    if J.settings.get("seen_on") and J.IS_WIN:
        threading.Timer(30, lambda: vi154_pon(True)).start()


__all__ = ["vi154", "vi154_carpeta", "vi154_mira", "vi154_pon", "vi154_borra", "vi154_abre", "vistos154_voice", "vistos154_page", "handle_vistos154", "vistos154_start"]
