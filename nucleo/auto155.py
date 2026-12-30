"""12.155: la IA se escoge sola, por trabajo, y si una no puede sigue otra (de internet o de tu equipo).

  · au155_cfg(): la que toca ahora mismo (la usa _ai_cfg, así todo Jarvis pregunta a la misma).
  · au155_chat(): pregunta; si falla —sin cupo, clave mala, caída, Ollama cerrado, modelo que no está— sigue con la
    siguiente hasta que una conteste.
  · Ollama: se busca donde esté instalado, sin pasar por el proxy del colegio, y lo largo se recibe por partes para que
    un equipo lento no se quede a medias.

La lógica pura está en autoia.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import json
import os
import re
import threading
import time
import urllib.request

import autoia as AU
import enrutador as EN
from nucleo import J

au155 = {"mal": {}, "seg": {}, "tps": {}, "items": [], "items_t": 0.0, "leyendo": False, "dicho": "", "uso": 0, "exe": "", "exe_t": 0.0,
         "nombres": [], "motivo": ""}
_lk155 = threading.Lock()
MAX_VUELTAS155 = 7


def au155_on():
    return bool(J.settings.get("ai_auto", True))


def _ram155():
    try:
        return J.psutil.virtual_memory().total / 1e9
    except Exception:                                  # noqa: BLE001
        return 8.0


# ============================================================================ LAS DE INTERNET
def _elegida_nube155():
    pid = J.settings.get("ai_provider", "")
    sp = J.PROVIDERS.get(pid) or {}
    return pid if pid not in ("ollama", "motor") and sp else ""


def _con_cupo155():
    """Las de internet con clave que no están descansando. Las manuales (sin censura, de vídeo…) solo si la elegiste tú."""
    pid = J.settings.get("ai_provider", "")
    out = {p for p in J.c73_keys() if p == pid or not J.PROVIDERS[p].get("manual")}
    sp = J.PROVIDERS.get(pid) or {}
    if sp.get("custom") and str(J.settings.get("openai_base_url") or "").strip():
        out.add(pid)
    return {p for p in out if not J.c73_is_down(p)}


def _nube155(trab, nombres=False):
    want = str(J.settings.get("ai_backup_provider", "auto") or "off")
    el = _elegida_nube155()
    cupo = _con_cupo155()
    if want == "off" and el:
        return [el] if el in cupo else []
    med = {p: (s, n) for (p, tr), (s, n, t) in list(au155["seg"].items()) if tr == trab and time.time() - t < 900}
    return AU.nube(el, cupo, med if trab in (AU.CHARLA, AU.ORDEN) else {}, want if want not in ("auto", "off") else "", nombres)


# ============================================================================ LAS DE TU EQUIPO
def _leer155():
    """Lo que hay en el disco y lo que diga Ollama si está abierto. No enciende nada."""
    items, vistos = [], set()

    def mas(tipo, nombre, gb=0.0):
        i = {"id": f"{tipo}:{nombre}", "tipo": tipo, "nombre": nombre, "gb": gb}
        if i["id"] not in vistos:
            vistos.add(i["id"])
            items.append(i)
    if J.motor_ready():
        files = J._motor_files()
        for f, size in files:
            mas("motor", f, size / 1e9)
        if not files and J.motor_name():
            mas("motor", J.motor_name())
    if J.ollama is not None:
        host = AU.host_ollama(J.settings.get("ollama_host"))
        if AU.es_de_aqui(host):
            for n, size in J.ollama_on_disk():
                mas("ollama", n, size / 1e9)
        for n in au155["nombres"]:
            mas("ollama", n if ":" in n else n + ":latest")
    return items


def au155_locales():
    now = time.time()
    if now - au155["items_t"] > 30:
        au155["items_t"] = now
        try:
            au155["items"] = _leer155()
        except Exception:                              # noqa: BLE001
            pass
    items = list(au155["items"])
    m = J.net.get("local_model") or ""                 # la que ya se comprobó para cuando no hay internet
    if m and not m.startswith("motor:"):
        i = "ollama:" + (m if ":" in m else m + ":latest")
        if all(x["id"] != i for x in items):
            items.append({"id": i, "tipo": "ollama", "nombre": i[7:], "gb": 0.0})
    elif m and all(x["tipo"] != "motor" for x in items):
        items.append({"id": m, "tipo": "motor", "nombre": m[6:], "gb": 0.0})
    return items


def au155_nombres(names):
    """Ollama contestó qué modelos tiene (puede guardarlos en otra carpeta)."""
    names = [n for n in names if "embed" not in n.lower()]
    if names != au155["nombres"]:
        au155.update(nombres=names, items_t=0.0)


def _pref155():
    p = str(J.settings.get("offline_model") or "").strip()
    if p:
        return p if p.startswith(("motor:", "ollama:")) else "ollama:" + (p if ":" in p else p + ":latest")
    return ""


def au155_rank(trab):
    now = time.time()
    malas = {k for k, t in au155["mal"].items() if t > now}
    items = [i for i in J.au155_locales() if not (i["tipo"] == "ollama" and "ollama" in malas)]
    cargado = "motor:" + os.path.basename(J.motor_paths()[1]) if J._mt_alive() else au155["dicho"]
    return AU.locales(items, trab, _ram155(), _pref155(), cargado, au155["tps"], malas)


def au155_local_cfg(it, offline=False):
    if it["tipo"] == "motor":
        c = dict(J._ai_cfg({"ai_provider": "motor"}), archivo=it["nombre"])
        if it["nombre"].lower().endswith(".gguf"):
            c["model"] = it["nombre"]
        c["label"] = "Jarvis local (sin internet)" if offline else "Jarvis local"
    else:
        c = dict(J._ai_cfg({"ai_provider": "ollama", "ollama_model": it["nombre"]}), label="Ollama (sin internet)" if offline else "Ollama")
    if offline:
        c["offline"] = True
    return dict(c, auto=it["id"])


# ============================================================================ LA QUE TOCA AHORA
def au155_cfg(trab=None):
    """La IA para este momento y este trabajo, o None si sirve la que tienes elegida (o el modo automático está apagado)."""
    una = J.co159_cfg()                                # 12.159: «usarla esta vez»
    if una:
        return una
    if not au155_on():
        return None
    trab = trab or getattr(J._tl, "trabajo155", "") or AU.CHARLA
    off = J.is_offline()
    if not off:
        pids = _nube155(trab, bool(getattr(J._tl, "nombres155", False)))
        if pids:
            if pids[0] == J.settings.get("ai_provider"):
                return None
            return dict(J._ai_cfg({"ai_provider": pids[0]}), auto="nube:" + pids[0])
        if _elegida_nube155() and str(J.settings.get("ai_backup_provider", "auto") or "off") == "off":
            return None
    r = au155_rank(trab)
    return au155_local_cfg(r[0], off) if r else None


def _id155(cfg):
    if cfg.get("ai_provider") == "motor":
        return cfg.get("auto") or "motor:" + os.path.basename(J.motor_paths()[1] or "")
    if cfg["kind"] == "ollama":
        m = cfg.get("model") or ""
        return "ollama:" + (m if ":" in m else m + ":latest")
    return "nube:" + str(cfg.get("ai_provider"))


def au155_falla(cfg, e):
    """Esa no pudo: descansa un rato según el motivo, y las siguientes preguntas van directo a otra."""
    kind = getattr(e, "kind", "bad")
    if J._is_local_ai(cfg):
        i = _id155(cfg)
        if kind in ("model", "mem"):
            au155["mal"][i] = time.time() + 1800
        elif kind == "net" and cfg["kind"] == "ollama":
            au155["mal"]["ollama"] = time.time() + 60  # no abre: ningún modelo suyo sirve por ahora
        elif kind != "bad":
            au155["mal"][i] = time.time() + 60
    elif kind in ("net", "model", "config") or kind in EN.DOWN_SECS:
        if kind == "net" and J.net_recheck():          # no es la IA: se cayó el internet
            return
        J.c73_mark(cfg, kind)
        if kind == "quota" and AU.es_cupo_diario(getattr(e, "raw", "")):
            J.c73["down"][cfg["ai_provider"]] = time.time() + 2 * 3600


def au155_volvio():
    """Volvió el internet: lo que falló por la red se puede usar otra vez."""
    for p in [p for p, k in J.c73.get("why", {}).items() if k == "net"]:
        J.c73["down"].pop(p, None)


def au155_ajustes(changed):
    """Cambiaste una clave o un modelo: esa IA se vuelve a probar ya."""
    for k in changed:
        m = re.match(r"(\w+?)_(?:api_key|model)$", k)
        if m:
            J.c73["down"].pop(m.group(1), None)
    if changed & {"ollama_host", "ollama_model", "offline_model", "motor_model", "ai_provider", "ai_auto"}:
        au155["mal"].clear()
        au155["items_t"] = 0.0


def au155_mide(cfg, trab, seg):
    """Cuánto tardó de verdad la que respondió (media que se va actualizando)."""
    if J._is_local_ai(cfg) or trab not in (AU.CHARLA, AU.ORDEN):
        return
    k = (cfg.get("ai_provider"), trab)
    s, n, t = au155["seg"].get(k, (seg, 0, 0))
    if time.time() - t > 900:
        s, n = seg, 0
    au155["seg"][k] = (s * 0.6 + seg * 0.4 if n else seg, n + 1, time.time())


def _dice155(cfg, trab, motivo=""):
    i = _id155(cfg)
    if i == au155["dicho"]:
        return
    antes, au155["dicho"] = au155["dicho"], i
    if antes or cfg.get("auto"):
        para = {AU.CODIGO: " para programar", AU.LARGO: " para este trabajo"}.get(trab, "")
        name = J.local_label(cfg.get("archivo") or cfg.get("model") or "") if J._is_local_ai(cfg) else str(cfg.get("model") or "").split("/")[-1]
        J.log_terminal(f"IA automática: uso {cfg['label']}{' · ' + name if name else ''}{para}{motivo}.", "IA")


def au155_chat(messages, json_mode=False, max_tokens=None):
    """Pregunta a la que mejor convenga y, si no puede, a la siguiente. Una sola respuesta, sin que tengas que hacer nada."""
    if not au155_on() or getattr(J._tl, "forzada155", None) or getattr(J._tl, "dentro155", False):
        return J._ai_chat_una(messages, json_mode, max_tokens)
    tl = J._tl
    trab = AU.trabajo(EN.is_code(messages, getattr(tl, "task", "") == "code"), json_mode, max_tokens)
    antes = getattr(tl, "trabajo155", ""), getattr(tl, "nombres155", False)
    tl.trabajo155, tl.dentro155 = trab, True
    try:
        tl.nombres155 = bool(J.privacy_names_in(json.dumps(messages, ensure_ascii=False)))
        probadas, hechas, ultimo = [], set(), None
        estricta, mala = json_mode and (max_tokens or 0) >= 400, None      # 12.157: una respuesta larga que debía venir en JSON y no vino
        for _ in range(MAX_VUELTAS155):
            cfg = J._ai_cfg()
            i = _id155(cfg) + "|" + str(cfg.get("model") or "")
            if i in hechas:                            # las que quedan ya fallaron en esta misma pregunta
                cfg = _resta155(trab, hechas)
                if cfg is None:
                    break
                i = _id155(cfg) + "|" + str(cfg.get("model") or "")
            hechas.add(i)
            tl.forzada155 = cfg if ultimo is not None else None
            _dice155(cfg, trab, " (la anterior no pudo)" if ultimo is not None else "")
            t0 = time.time()
            try:
                out = J._ai_chat_una(messages, json_mode, max_tokens)
            except J.AIError as e:
                ultimo = e
                probadas.append((cfg["label"].split(" (")[0], getattr(e, "corto", "") or
                                 (J._SHORT_REASON.get(e.kind) if not J._is_local_ai(cfg) else "") or e.why))
                au155_falla(cfg, e)
                if e.kind == "bad" and "demasiado" in str(e.why):
                    break
                continue
            finally:
                tl.forzada155 = None
            pid = J.ia125.get("id")
            if pid == cfg.get("ai_provider"):
                au155_mide(cfg, trab, time.time() - t0)
            if estricta and not AU.es_json(out) and not (J._is_local_ai(cfg) and str(out).strip()):
                J.log_terminal(f"{cfg['label']} respondió algo incompleto; lo vuelvo a pedir.", "IA")
                out = _repite155(cfg, messages, max_tokens) or out
                if not AU.es_json(out):
                    mala = mala or out
                    if len(hechas) < 3 and (otra := _resta155(trab, hechas)) is not None and not J._is_local_ai(otra):
                        ultimo = J.AIError("respuesta incompleta", kind="bad", why="respondió algo incompleto")
                        continue
                    return mala
            if J.state.get("ai") in ("error", "warn"):
                J.set_state(ai="ok", ai_label=f"{cfg['label']} · {cfg.get('model') or 'auto'}")
            return out
        if mala is not None:
            return mala
        if ultimo is None:
            return J._ai_chat_una(messages, json_mode, max_tokens)
        ultimo.probadas = probadas
        raise ultimo
    finally:
        tl.trabajo155, tl.nombres155, tl.dentro155 = antes[0], antes[1], False


def _repite155(cfg, messages, max_tokens):
    """La misma IA, con más espacio y recordándole el formato (las que «piensan» a veces gastan el espacio antes de contestar)."""
    ms = [*messages[:-1], dict(messages[-1], content=str(messages[-1].get("content") or "") + "\n\nImportante: contesta únicamente con el JSON completo, sin nada antes ni después.")]
    J._tl.forzada155 = cfg
    try:
        return J._ai_chat_una(ms, True, min(16000, max(3000, max_tokens * 2)))
    except J.AIError as e:
        J.log_terminal(f"{cfg['label']}: {e.why}", "AVISO")
        return ""
    finally:
        J._tl.forzada155 = None


def _resta155(trab, hechas):
    """Otra que no se haya probado en esta pregunta. → cfg o None."""
    ya = {h.split("|")[0] for h in hechas}
    if not J.is_offline():
        for p in _nube155(trab, bool(getattr(J._tl, "nombres155", False))):
            if "nube:" + p not in ya:
                return J._ai_cfg({"ai_provider": p})
        if _elegida_nube155() and str(J.settings.get("ai_backup_provider", "auto") or "off") == "off":
            return None
    for it in au155_rank(trab):
        if it["id"] not in ya:
            return au155_local_cfg(it, J.is_offline())
    return None


def au155_otra(cfg, e):
    """Respondiendo en voz: la IA falló antes de decir nada. Anota el fallo. → True si ahora hay otra distinta para seguir."""
    if not au155_on() or getattr(e, "kind", None) is None and not J._is_local_ai(cfg):
        return False
    if getattr(e, "kind", None) is None:
        e = J.oll155_error(e, cfg)
    au155_falla(cfg, e)
    n = J._ai_cfg()
    return (_id155(n), n.get("model")) != (_id155(cfg), cfg.get("model"))


# ============================================================================ OLLAMA: DÓNDE ESTÁ Y CÓMO SE LE HABLA
def _registro155():
    """La carpeta de Ollama según Windows (lo instalaste en otro disco) y el PATH de ahora, no el de cuando abrió Jarvis."""
    out = []
    try:
        import winreg as W
    except ImportError:
        return out
    base = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
    for root in (W.HKEY_CURRENT_USER, W.HKEY_LOCAL_MACHINE):
        try:
            with W.OpenKey(root, base) as k:
                for i in range(W.QueryInfoKey(k)[0]):
                    try:
                        with W.OpenKey(k, W.EnumKey(k, i)) as s:
                            if str(W.QueryValueEx(s, "DisplayName")[0]).lower().startswith("ollama"):
                                out.append(str(W.QueryValueEx(s, "InstallLocation")[0]).strip('"'))
                    except OSError:
                        continue
        except OSError:
            continue
    for root, key in ((W.HKEY_CURRENT_USER, "Environment"), (W.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment")):
        try:
            with W.OpenKey(root, key) as k:
                out += [os.path.expandvars(p) for p in str(W.QueryValueEx(k, "Path")[0]).split(";") if "ollama" in p.lower()]
        except OSError:
            continue
    return out


def ollama_busca155():
    """La ruta de ollama.exe esté donde esté instalado, o "" (lo recuerda 5 minutos)."""
    if au155["exe"] and os.path.isfile(au155["exe"]):
        return au155["exe"]
    if time.time() - au155["exe_t"] < 300:
        return ""
    au155["exe_t"] = time.time()
    name = "ollama.exe" if J.IS_WIN else "ollama"
    dirs = _registro155() if J.IS_WIN else ["/usr/local/bin", "/usr/bin", "/opt/ollama"]
    if J.IS_WIN:
        home = os.path.expanduser("~")
        dirs += [os.path.join(home, "AppData", "Local", "Programs", "Ollama"), os.path.join(home, "scoop", "apps", "ollama", "current")]
        dirs += [f"{d}:\\{r}" for d in "CDEFG" for r in ("Ollama", "Programs\\Ollama", "Program Files\\Ollama", "Programas\\Ollama")]
    for d in dirs:
        p = os.path.join(d, name) if d else ""
        if p and os.path.isfile(p):
            au155["exe"] = p
            return p
    try:                                               # está abierto ahora mismo: su propia ruta
        for pr in J.psutil.process_iter(["name"]):     # solo el nombre: pedir la ruta de todos es lento en Windows
            if (pr.info.get("name") or "").lower() == name:
                exe = pr.exe() or ""
                if os.path.isfile(exe):
                    au155["exe"] = exe
                    return exe
    except Exception:                                  # noqa: BLE001
        pass
    return ""


_directo155 = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def abre155(req, timeout):
    """urlopen, pero lo que está en este mismo equipo nunca pasa por el proxy (en el colegio, Windows lo mandaba allí)."""
    url = req if isinstance(req, str) else req.full_url
    if AU.es_de_aqui(url) and urllib.request.getproxies() and not urllib.request.proxy_bypass("127.0.0.1"):
        return _directo155.open(req, timeout=timeout)
    return urllib.request.urlopen(req, timeout=timeout)


def oll_client(host, timeout=180):
    """El cliente de Ollama, sin proxy si está en este equipo."""
    host = AU.host_ollama(host)
    if AU.es_de_aqui(host) and urllib.request.getproxies():
        try:
            return J.ollama.Client(host=host, timeout=timeout, trust_env=False)
        except TypeError:
            pass
    return J.ollama.Client(host=host, timeout=timeout)


def oll155_error(e, cfg):
    """Cualquier fallo de Ollama, como un AIError que dice qué pasó de verdad."""
    if isinstance(e, J.AIError):
        return e
    kind, why = AU.causa_ollama(e, J.local_label(cfg.get("model") or ""), bool(J._ollama_exe()))
    return J.AIError(f"Ollama ({cfg.get('model')}): {e}", kind=kind, why=why)


def oll155_opts(messages, opts):
    """Que quepan la pregunta y la respuesta: Ollama, si no se le dice, corta a los 4.096."""
    ctx, pred = AU.contexto(sum(len(str(m.get("content") or "")) for m in messages), opts.get("num_predict"), _ram155())
    return dict(opts, num_ctx=ctx, num_predict=pred) if ctx else opts


def oll155_junta(it, cfg):
    """Lo largo llega por partes: mientras siga escribiendo no hay límite de tiempo, y se puede cancelar."""
    if isinstance(it, dict) or hasattr(it, "message"):
        return it
    out = []
    for part in it:
        J.en128_check()
        out.append((part.get("message") or {}).get("content") or "")
        if part.get("done"):
            oll155_mide(cfg, part)
    return {"message": {"content": "".join(out)}}


def oll155_mide(cfg, r):
    try:
        n, ns = r.get("eval_count") or 0, r.get("eval_duration") or 0
        if n >= 20 and ns:
            au155["tps"][_id155(cfg)] = round(n / (ns / 1e9), 1)
    except AttributeError:
        pass


# ============================================================================ LA IA INTEGRADA: EL MODELO Y EL ESPACIO QUE PIDE EL TRABAJO
def motor155_prepara(cfg, messages, max_tokens):
    """Deja la integrada con el modelo escogido y espacio para la respuesta. → max_tokens que caben."""
    E = J.engine
    f = cfg.get("archivo") or ""
    lee = int(sum(len(str(m.get("content") or "")) for m in messages) / 3.2) + 64
    pide = max_tokens or 0
    with _lk155:
        libre = au155["uso"] <= 1                      # nadie más la está usando ahora
        cambia = f.lower().endswith(".gguf") and J.motor_paths()[1] and os.path.basename(J.motor_paths()[1]) != f
        if cambia and libre:
            J.motor_stop()
            J.settings["motor_model"] = f              # solo en memoria: tu elección guardada no cambia
        ctx = E.get("ctx") or 4096
        if pide and lee + pide > ctx and libre:
            quiere = min(16384 if _ram155() >= 14 else 8192, (lee + pide + 1023) // 1024 * 1024)
            if quiere > ctx:
                E["ctx_min"] = ctx = quiere
                J.motor_stop()
    return max(256, min(pide, ctx - lee)) if pide else max_tokens


def motor155_largo(cfg, messages, json_mode, max_tokens):
    """Una respuesta larga de la integrada, recibida por partes (un equipo lento puede tardar más de 10 minutos)."""
    body, opt = J._oa_body(cfg, messages, max_tokens, json_mode, stream=True)
    resp = J._post(cfg["base"] + "/chat/completions", J._oa_headers(cfg), body, opt, timeout=600, stream=True)
    out = []
    for chunk in J._sse_lines(resp):
        J.en128_check()
        try:
            d = json.loads(chunk)
        except ValueError:
            continue
        for ch in d.get("choices") or []:
            out.append((ch.get("delta") or {}).get("content") or "")
        v = (d.get("timings") or {}).get("predicted_per_second")
        if v:
            au155["tps"][_id155(cfg)] = round(float(v), 1)
    return "".join(out).strip()


COMPACTO155 = "\n\n(Sé compacto: en total, como mucho unas 1200 palabras. Termina y cierra bien todo lo que abras.)"


def compacto155(messages, max_tokens):
    """A una IA de tu equipo, lo largo se le pide compacto: así termina en minutos y no se corta."""
    if (max_tokens or 0) < 3000 or not messages:
        return messages
    return [*messages[:-1], dict(messages[-1], content=str(messages[-1].get("content") or "") + COMPACTO155)]


# ============================================================================ POR VOZ
_AU_ON155 = re.compile(r"\b(?:elige|escoge|selecciona|decide|elijas|escojas)\s+(?:siempre\s+)?(?:tu|solo|sola|tu sol[oa]|tu mism[oa])\s+(?:(?:la|cual|que)\s+)?(?:mejor\s+)?(?:ia|inteligencia artificial)\b|"
                       r"\b(?:elige|escoge|selecciona|cambia|decide)\s+(?:la|de)\s+(?:mejor\s+)?(?:ia|inteligencia artificial)\s+(?:tu|sol[oa]|tu sol[oa]|tu mism[oa]|automaticamente|que (?:quieras|convenga|haga falta|tenga cupo))\b|"
                       r"\b(?:activa|pon|usa|enciende|vuelve a)\s+(?:la\s+|el\s+)?(?:modo\s+)?(?:(?:ia|inteligencia artificial|seleccion|eleccion)\s+(?:en\s+)?(?:modo\s+)?automatic[oa]|automatic[oa]\s+(?:de|para|en)\s+(?:la\s+)?(?:ia|inteligencia artificial))\b")
_AU_OFF155 = re.compile(r"\b(?:no cambies (?:mas )?de (?:ia|inteligencia artificial)|(?:quita|desactiva|apaga) (?:la |el )?(?:modo )?(?:ia |eleccion |seleccion )?automatic[oa] (?:de |de la )?(?:ia|inteligencia artificial)|"
                        r"(?:quita|desactiva|apaga) la (?:ia|inteligencia artificial) automatica|usa siempre la misma (?:ia|inteligencia artificial))\b")
_AU_QUE155 = re.compile(r"\b(?:que|cual) (?:ia|inteligencia artificial|modelo)s? (?:usas|usarias|usaras|vas a usar|escoges|escogerias|eliges|elegirias) para (?:cada|programar|codigo|conversar|un|una|hacer|crear|los|las)\b|"
                        r"\b(?:que|cuales) (?:ia|inteligencias artificiales) (?:tienen|tiene) cupo\b|\bcomo (?:eliges|escoges) (?:la )?(?:ia|inteligencia artificial)\b")


def au155_plan():
    """Qué IA haría cada cosa ahora mismo. → [(trabajo, nombre)]."""
    out = []
    old = getattr(J._tl, "trabajo155", "")
    try:
        for tr, txt in ((AU.CHARLA, "conversar"), (AU.CODIGO, "programar o hacer páginas web"), (AU.LARGO, "documentos largos")):
            J._tl.trabajo155 = tr
            c = J._ai_cfg()
            if not J._is_local_ai(c) and tr == AU.CODIGO:
                k = EN.code_choice(c["ai_provider"], J.c73_keys(), str(J.settings.get("ai_code_provider", "auto") or "auto"))
                if k and not J.c73_is_down(k[0]):
                    c = dict(J._ai_cfg({"ai_provider": k[0]}), **({"model": k[1]} if k[1] else {}))
            name = J.local_label(c.get("archivo") or c.get("model") or "") if J._is_local_ai(c) else c["label"]
            out.append((txt, name or c["label"]))
    finally:
        J._tl.trabajo155 = old
    return out


def au155_voice(text, t):
    if _AU_OFF155.search(t):
        J.apply_settings({"ai_auto": False})
        J.reply(f"Listo: uso siempre {J._ai_cfg()['label']}. Si se cae el internet sigo pasando a la IA de tu equipo. Para volver a lo automático di «elige tú la IA».", "IA")
        return True
    if _AU_ON155.search(t):
        J.reply(J.ai_pick("auto")["msg"], "IA")
        return True
    if _AU_QUE155.search(t):
        now = time.time()
        d = [J.PROVIDERS[p]["short"] for p, u in J.c73["down"].items() if u > now and p in J.PROVIDERS and p in J.c73_keys()]
        J.reply("Ahora mismo: " + "; ".join(f"para {a}, {b}" for a, b in au155_plan()) + "." +
                (f" Descansando, sin cupo o con fallas: {', '.join(d)}." if d else ""), "IA")
        return True
    return False


__all__ = ["au155", "au155_on", "au155_cfg", "au155_chat", "au155_rank", "au155_locales", "au155_local_cfg", "au155_nombres", "au155_falla", "au155_otra", "au155_volvio",
           "au155_ajustes", "au155_mide", "au155_plan", "au155_voice", "ollama_busca155", "abre155", "oll_client", "oll155_error", "oll155_opts", "oll155_junta",
           "oll155_mide", "motor155_prepara", "motor155_largo", "compacto155"]
