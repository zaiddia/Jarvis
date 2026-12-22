"""12.104: Jarvis más inteligente (lógica pura en calcexacto.py y agentico.py).

  · Cuentas exactas con código: en una pregunta con cuentas que Jarvis no sabe hacer de fábrica, la IA escribe un
    programa corto, Jarvis lo revisa y lo corre en un proceso aparte, y la respuesta usa el resultado exacto.
    «¿Cómo lo calculaste?» muestra el programa.
  · Agente de pasos: «busca a cuánto está el dólar, calcula cuánto son 300 dólares y anótalo en mis gastos».
  · Consejo de IA: «consulta con todas las IA: ¿…?»; «activa el consejo para lo difícil».
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

import agentico as AG
import calcexacto as CX
import humano
import razonar as RZ
from nucleo import J

cx104 = {"last": None}


# ============================================================================ CUENTAS EXACTAS
cxw = {"proc": None, "conn": None, "runs": 0, "lock": threading.Lock(), "fails": 0}
CXW_MAX_RUNS = 40                                       # después de tantas cuentas se cambia por uno nuevo (memoria limpia)
CXW_CONNECT = 25                                        # segundos para que el proceso nuevo se conecte


def _cxw_cmd(port, key_hex):
    if getattr(sys, "frozen", False):
        return [sys.executable, "--calc104serve", str(port), key_hex]
    return [sys.executable, "-I", os.path.join(J.APP_DIR, "calcexacto.py"), "--serve", str(port), key_hex]


def cxw_stop():
    p, c = cxw["proc"], cxw["conn"]
    cxw.update(proc=None, conn=None, runs=0)
    try:
        if c:
            c.close()
    except OSError:
        pass
    try:
        if p and p.poll() is None:
            p.kill()
    except OSError:
        pass


def cxw_start():
    """Abre el proceso de cálculo y espera a que se conecte (con SymPy ya cargado). → True si quedó listo."""
    from multiprocessing.connection import Listener
    cxw_stop()
    key = os.urandom(16)
    lis = Listener(("127.0.0.1", 0), authkey=key)
    got = {}

    def accept():
        try:
            got["conn"] = lis.accept()
        except Exception as e:                          # noqa: BLE001
            got["err"] = e
    th = threading.Thread(target=accept, daemon=True)
    th.start()
    try:
        proc = subprocess.Popen(_cxw_cmd(lis.address[1], key.hex()), cwd=tempfile.gettempdir(), stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except OSError as e:
        lis.close()
        J.log_terminal(f"Calculadora: no pude abrir el proceso ({e}).", "AVISO")
        return False
    th.join(CXW_CONNECT)
    if "conn" not in got:
        try:
            proc.kill()
        except OSError:
            pass
        lis.close()
        cxw["fails"] += 1
        J.log_terminal("Calculadora: el proceso no se conectó; uso uno nuevo por cuenta.", "AVISO")
        return False
    lis.close()
    cxw.update(proc=proc, conn=got["conn"], runs=0, fails=0)
    return True


def cxw_run(code):
    """La cuenta en el proceso que ya está abierto. → (salida, error), o None si el proceso no está disponible."""
    with cxw["lock"]:
        if cxw["fails"] >= 3:
            return None                                 # no logra abrirse en este equipo: sigue con uno por cuenta
        if cxw["proc"] is None or cxw["proc"].poll() is not None or cxw["runs"] >= CXW_MAX_RUNS:
            if not cxw_start():
                return None
        conn = cxw["conn"]
        try:
            conn.send_bytes(json.dumps({"codigo": code}).encode("utf-8"))
            if not conn.poll(CX.TIMEOUT):
                cxw_stop()                              # se pasó de tiempo: se cierra (la próxima abre otro)
                return "", "el programa tardó demasiado (lo detuve)"
            d = json.loads(conn.recv_bytes().decode("utf-8"))
        except (EOFError, OSError, ValueError):
            cxw_stop()
            return None
        cxw["runs"] += 1
        return str(d.get("salida") or ""), str(d.get("error") or "")


def cxw_warm():
    """Al rato de arrancar: deja la calculadora abierta y cargada, para que la primera cuenta no espere."""
    if J.settings.get("calc_code", True):
        with cxw["lock"]:
            if cxw["proc"] is None:
                cxw_start()


def cx104_run(code):
    """Corre el programa (ya revisado) aparte: en el proceso que ya está abierto y cargado, o en uno nuevo si ese no
    está disponible. → (salida, error)."""
    CX.check(code)
    if J.settings.get("calc_warm", True):
        r = J.cxw_run(code)
        if r is not None:
            return r
    return _cx104_run_once(code)


def _cx104_run_once(code):
    tmp = tempfile.mkdtemp(prefix="jarvis-calc-")
    path = os.path.join(tmp, "programa.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"codigo": code}, f)
    if getattr(sys, "frozen", False):
        cmd = [sys.executable, "--calc104", path]       # el .exe sabe correr solo esto (ver el comienzo de jarvis.py)
    else:
        cmd = [sys.executable, "-I", os.path.join(J.APP_DIR, "calcexacto.py"), "--run", path]
    try:
        r = subprocess.run(cmd, cwd=tmp, capture_output=True, timeout=CX.TIMEOUT, stdin=subprocess.DEVNULL,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if os.path.exists(path + ".salida"):
            with open(path + ".salida", encoding="utf-8") as f:
                d = json.load(f)
        else:
            lines = [ln for ln in r.stdout.decode("utf-8", "replace").strip().splitlines() if ln.startswith("{")]
            if not lines:
                return "", (r.stderr.decode("utf-8", "replace").strip().splitlines() or ["el programa no respondió"])[-1][:300]
            d = json.loads(lines[-1])
        return str(d.get("salida") or ""), str(d.get("error") or "")
    except subprocess.TimeoutExpired:
        return "", "el programa tardó demasiado (lo detuve)"
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def cx104_compute(question):
    """Pregunta → (salida, código, qué calcula). Un intento de corrección si el programa falla. Lanza ValueError."""
    raw = J.ai_chat([{"role": "user", "content": CX.code_prompt(question)}], json_mode=True, max_tokens=1500)
    code, what = CX.parse_code(J._extract_json(raw))
    err = "la IA no escribió el programa"
    for attempt in range(2):
        if code:
            try:
                out, err = J.cx104_run(code)
            except ValueError as e:
                out, err = "", str(e)
            if out.strip() and not err:
                cx104["last"] = {"pregunta": question, "codigo": code, "salida": out.strip(), "t": time.time()}
                J.log_terminal(f"Calculé con un programa: {out.strip()[:150]}", "RAZONAR")
                return out.strip(), code, what
        if attempt == 0:
            J.log_terminal(f"El programa de la cuenta falló ({err[:80]}); le pido que lo corrija.", "RAZONAR")
            raw = J.ai_chat([{"role": "user", "content": CX.fix_prompt(question, code, err)}], json_mode=True, max_tokens=1500)
            code, what = CX.parse_code(J._extract_json(raw))
    raise ValueError(err or "no salió el resultado")


def cx104_facts(prompt):
    """Para la respuesta: el bloque de «datos exactos» con lo que calculó el programa ("" si no aplica o falla)."""
    if not J.settings.get("calc_code", True) or not CX.calc_needed(prompt) or getattr(J._tl, "cx104_busy", False):
        return ""
    J._tl.cx104_busy = True                             # la IA que escribe el programa no vuelve a pedir otro programa
    try:
        out, _code, what = J.cx104_compute(prompt)
    except Exception as e:                              # noqa: BLE001
        J.log_terminal(f"Cuenta con código: {str(e)[:100]}", "AVISO")
        return ""
    finally:
        J._tl.cx104_busy = False
    J.src105_add("calculado con un programa")           # 12.105: fuentes a la vista
    return RZ.facts_block([CX.fact_line(what, out)])


# ============================================================================ AGENTE DE PASOS
def _ag104_order(orden):
    prev = (getattr(J._tl, "capture", None), getattr(J._tl, "remote", False))
    J._tl.capture, J._tl.remote = [], True              # como desde el celular: nada peligroso se cuela
    try:
        J.process_command(orden)
        return " ".join(J._tl.capture) or "Hecho."
    finally:
        J._tl.capture, J._tl.remote = prev


def ag104_tool(step, t):
    """Hace un paso. → (resultado, parar: texto para el usuario o "")."""
    tool, entrada = step["herramienta"], step["entrada"]
    if tool == "buscar":
        try:
            txt = humano.facts_text(J._web_results(entrada))
        except Exception as e:                          # noqa: BLE001
            return f"la búsqueda falló: {str(e)[:120]}", ""
        return txt or "no encontré resultados", ""
    if tool == "calcular":
        try:
            out, _c, _w = J.cx104_compute(entrada)
            return out, ""
        except Exception as e:                          # noqa: BLE001
            return f"no pude calcularlo: {str(e)[:120]}", ""
    if tool == "orden":
        if J.nl_risky(entrada, t):
            return "", f"Para eso necesito su permiso: «{entrada}». Si quiere que lo haga, dígamelo con esas palabras."
        return _ag104_order(entrada)[:1500], ""
    return "", entrada


def ag104_run(goal, t):
    history = []
    J._tl.ag104 = True
    try:
        for i in range(AG.MAX_STEPS):
            try:
                raw = J.ai_chat(AG.agent_messages(goal, history), json_mode=True, max_tokens=700)
                step = AG.parse_step(J._extract_json(raw))
            except Exception as e:                      # noqa: BLE001
                J.log_terminal(f"Agente: {str(e)[:100]}", "AVISO")
                step = None
            if not step:
                break
            J.log_terminal(f"Paso {i + 1}: {step['paso'] or step['herramienta']} → {step['entrada'][:100]}", "AGENTE")
            if step["herramienta"] == "final":
                J.reply(step["entrada"])
                return
            result, stop = J.ag104_tool(step, t)
            if stop:
                J.reply(stop)
                return
            history.append((step, result))
        if not history:
            J.reply("No supe cómo hacerlo por pasos. ¿Me lo dice de otra forma?")
            return
        try:
            J.reply(J.ai_chat([{"role": "user", "content": AG.wrap_up_prompt(goal, history)}], max_tokens=500).strip())
        except Exception:                               # noqa: BLE001
            J.reply("Hice estos pasos: " + "; ".join(f"{s['paso'] or s['herramienta']}: {str(r)[:80]}" for s, r in history))
    finally:
        J._tl.ag104 = False


def _cb_run(fn):
    if getattr(J._tl, "capture", None) is not None:
        fn()
    else:
        J.start_job("Trabajando por pasos", fn, "agente")


def ag104_voice(text, t):
    if getattr(J._tl, "ag104", False) or not J.settings.get("agent_enabled", True) or not AG.agent_wanted(text):
        return False
    if J.state.get("ai") != "ok":
        return False
    goal = AG.agent_goal(text)
    J.reply("Lo hago por pasos…")
    _cb_run(lambda: J.ag104_run(goal, t))
    return True


# ============================================================================ CONSEJO DE IA
def cj104_answer(question):
    if J.privacy_names_in(question):
        J.reply("Con nombres de estudiantes no paso la pregunta por varias IA. Hágamela sin nombres.")
        return
    main = str(J.settings.get("ai_provider") or "")
    if main in AG.LOCAL:
        J.reply("El consejo de IA necesita una IA de internet como principal (Ajustes › Inteligencia artificial).")
        return
    provs, mode = AG.pick_council(main, {p for p in J.c73_keys() if not J.PROVIDERS[p].get("manual")}, False, str(J.settings.get("consejo_modo", "varias")))
    cfgs = []
    for p in provs:
        try:
            c = J._ai_cfg({"ai_provider": p})
        except Exception:                               # noqa: BLE001
            continue
        if c.get("key") or J.PROVIDERS.get(p, {}).get("no_key"):
            cfgs.append(c)
    if not cfgs:
        J.reply("No tengo IA disponibles para el consejo.")
        return
    ctx = J.c71_facts(question) + J.facts_ctx(question)  # cuentas exactas y lo de internet, una sola vez para todas
    msgs = [{"role": "system", "content": J.settings["system_prompt"] + " Responde completo y preciso, en español." + ctx},
            {"role": "user", "content": question}]
    answers = []
    with ThreadPoolExecutor(max_workers=len(cfgs)) as ex:
        futs = {ex.submit(J._cloud_chat, c, msgs, False, None, 1500): c for c in cfgs}
        for f in as_completed(futs, timeout=150):
            c = futs[f]
            try:
                a = str(f.result() or "").strip()
            except Exception as e:                      # noqa: BLE001
                J.log_terminal(f"Consejo: {c['label']} no respondió ({str(e)[:60]})", "AVISO")
                continue
            if a:
                answers.append((c["label"], a))
    if not answers:
        J.reply("Ninguna IA respondió ahora. Pruebe en un momento.")
        return
    names = sorted({n for n, _ in answers})
    who = (f"Consulté con {', '.join(names[:-1]) + ' y ' + names[-1] if len(names) > 1 else names[0]}." if mode == "varias"
           else f"Le pregunté {len(answers)} veces a {names[0]} y comparé.")
    if len(answers) == 1:
        final = answers[0][1]
        who = f"Solo respondió {answers[0][0]}."
    else:
        try:
            final = J.ai_chat([{"role": "user", "content": AG.council_aggregate_prompt(question, answers)}], max_tokens=1800).strip()
        except Exception:                               # noqa: BLE001
            final = answers[0][1]
    J.log_terminal(who, "CONSEJO")
    keep = J.settings["history_turns"] * 2
    J.chat_history.extend([{"role": "user", "content": question}, {"role": "assistant", "content": final}])
    del J.chat_history[:-max(keep, 2)]
    J.reply(f"{who} {final}")


def cj104_voice(text, t):
    req = AG.council_request(text)
    if not req:
        return False
    kind, q = req
    if kind in ("misma", "varias"):
        J.settings["consejo_modo"] = kind
        J.save_settings_file()
        J.reply("Listo: el consejo le preguntará varias veces a su IA principal y comparará." if kind == "misma" else
                "Listo: el consejo le preguntará a varias IA distintas (las que tienen clave).")
        return True
    if kind in ("auto_on", "auto_off"):
        J.settings["consejo_auto"] = kind == "auto_on"
        J.save_settings_file()
        J.reply("Listo: las preguntas difíciles las respondo consultando varias IA (tarda un poco más)." if kind == "auto_on" else
                "Listo: ya no uso el consejo en automático. Para usarlo, dígame «consulta con todas las IA: …».")
        return True
    if kind == "vacio":
        J.reply("¿Qué les pregunto? Dígame la pregunta completa, por ejemplo: «consulta con todas las IA: ¿conviene pagar "
                "la tarjeta o el crédito primero?».")
        return True
    J.reply("Le pregunto a varias IA y comparo…")
    _cb_run(lambda: J.cj104_answer(q))
    return True


def cx104_show_voice(text, t):
    if not CX.SHOW_RX.search(t):
        return False
    last = cx104["last"]
    if not last or time.time() - last["t"] > 3600:
        J.reply("No he calculado nada con un programa en la última hora.")
        return True
    J.reply(f"Así lo calculé (un programa en Python, revisado y corrido aparte):\n```python\n{last['codigo']}\n```\n"
            f"Resultado: {last['salida']}")
    return True


def RZ104_hard(prompt):
    return RZ.difficulty(prompt) == "dificil"


def cerebro104_voice(text, t):
    return J.cx104_show_voice(text, t) or J.cj104_voice(text, t) or J.ag104_voice(text, t)


__all__ = ["cxw", "cxw_start", "cxw_stop", "cxw_run", "cxw_warm", "cx104", "cx104_run", "cx104_compute", "cx104_facts", "ag104_tool", "ag104_run", "ag104_voice", "cj104_answer",
           "cj104_voice", "cx104_show_voice", "cerebro104_voice", "RZ104_hard"]
