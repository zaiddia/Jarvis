"""Arnés de las pruebas de comprensión de Jarvis.

Importa jarvis.py de verdad, pero sustituye lo que tendría efectos (hablar, ejecutar acciones del PC,
llamar a la IA, internet, abrir ventanas) por grabadoras. Así cada prueba sabe QUIÉN atendió una frase
(una acción del PC, una rutina, un módulo o la IA) sin que el equipo haga nada.
"""
import os
import sys
import tempfile

# Ajustes, notas y memoria de prueba en una carpeta temporal (nunca los del usuario).
_TMP = tempfile.mkdtemp(prefix="jarvis-pruebas-")
os.environ["APPDATA"] = _TMP
os.environ["JARVIS_PRUEBAS"] = "1"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402

_real_stdout = sys.__stdout__


class Recorder:
    def __init__(self):
        self.clear()

    def clear(self):
        self.replies, self.skills, self.routines, self.ai, self.other = [], [], [], [], []

    def who(self):
        if self.skills:
            return "skill:" + self.skills[0][0]
        if self.routines:
            return "rutina:" + self.routines[0]
        if self.ai:
            return "IA:orden" if any(route for _, route in self.ai) else "IA"
        if self.other:
            return self.other[0]
        if self.replies:
            return self.replies[0][1]
        return "nada"

    def said(self):
        return " ".join(t for t, _ in self.replies)


@pytest.fixture(scope="session")
def jv():
    import jarvis
    import perezoso
    perezoso.resolve_all()                          # 12.93: en las pruebas, todo cargado (como antes de la carga diferida)
    sys.stdout = sys.stderr = _real_stdout          # jarvis manda la salida a su registro: la devolvemos
    rec = Recorder()
    jarvis._rec = rec
    jarvis.reply = lambda text, origin="JARVIS": rec.replies.append((str(text), origin))
    jarvis.speak = lambda *a, **k: None
    jarvis.push_chat = lambda *a, **k: None
    jarvis.socketio.emit = lambda *a, **k: None
    if hasattr(os, "startfile"):                    # en Windows nunca se abre un archivo de verdad (colgaba el CI con el .ics)
        os.startfile = lambda *a, **k: None

    def run_skill(name, args, confirmed=False):
        sk = jarvis.skills.REGISTRY.get(name)
        if sk is None:
            return False
        if getattr(jarvis._tl, "remote", False) and jarvis.remote_blocked(name, args):
            rec.other.append("bloqueado")              # igual que el real: desde el celular, no
            return True
        if sk.dangerous and not confirmed:          # igual que el real: pide confirmación
            jarvis.pending.update(skill=name, args=args, expires=jarvis.time.time() + 25)
            rec.replies.append((sk.confirm_text(args), "CONFIRMAR"))
            rec.other.append("confirmar:" + name)
            return True
        rec.skills.append((name, dict(args or {})))
        return True
    jarvis.run_skill = run_skill
    jarvis.run_routine = lambda r: rec.routines.append(r["nombre"])
    jarvis.ask_ai = lambda prompt, route=False: (rec.ai.append((prompt, route)), ("chat", "(respuesta de la IA)"))[1]
    jarvis.answer_question_streaming = lambda prompt: rec.ai.append((prompt, False))
    jarvis.run_system_check = lambda speak_it=True: (rec.other.append("prueba completa"), [])[1]
    for name in ("describe_screen", "screen_assist", "read_selection_aloud", "morning_report", "generate_steam_doc",
                 "open_settings_window", "hud_show", "hud_hide", "set_copilot", "start_review", "web_search",
                 "make_backup", "install_update", "show_system_check"):
        if hasattr(jarvis, name):
            setattr(jarvis, name, (lambda n: lambda *a, **k: rec.other.append(n))(name))
    jarvis.add_timer = lambda seconds, label="": rec.other.append("temporizador")
    jarvis.trigger_alarm = lambda seconds, label="Recordatorio": rec.other.append("recordatorio")

    jarvis.webbrowser.open = lambda *a, **k: rec.other.append("abrir")
    jarvis.ai_chat = lambda *a, **k: (_ for _ in ()).throw(jarvis.AIError("sin IA en las pruebas", kind="config"))

    def no_net(*a, **k):
        raise OSError("sin internet en las pruebas")
    jarvis._get_text = no_net
    jarvis.check_updates = lambda: {"newer": False, "version": jarvis.VERSION, "notes": ""}
    jarvis.telegram_send = lambda *a, **k: True
    return jarvis


@pytest.fixture(autouse=True)
def _modo_docente(request, monkeypatch):
    """12.36: las pruebas corren en modo docente salvo que digan otra cosa (antes dependía del día y la hora: los fines
    de semana, sin horario, era modo general). Las de modo general lo ponen ellas mismas."""
    if "jv" in request.fixturenames:
        import jarvis
        monkeypatch.setitem(jarvis.settings, "assistant_mode", "docente")
        # 12.114: en las pruebas (también en Windows) el orbe flotante no crea ventanas de verdad
        monkeypatch.setitem(jarvis.settings, "orb_native", False)
        # 12.150: si las pruebas corren a la hora de una clase del horario de ejemplo (lunes a las 7), los avisos se callaban
        # y fallaban pruebas ajenas. Las del «no molestar» sí lo dejan encendido.
        import inspect
        if "dnd" not in inspect.getsource(request.module):
            monkeypatch.setitem(jarvis.settings, "dnd_auto", False)
        # 12.40: una práctica de idioma o una lección abierta en una prueba no se cuela en la siguiente
        monkeypatch.setitem(jarvis._st, "convo", "")
        # 12.126: lo aprendido de los avisos y las IA en descanso tampoco pasan de una prueba a otra
        import interrumpir
        interrumpir.data.update(temas={}, cola=[], dichos=[])
        jarvis._heavy_off126.clear()
        jarvis.en128_stop()                            # 12.128: una tarea encargada en una prueba no sigue en la siguiente
        monkeypatch.setitem(jarvis.en128, "items", [])
        monkeypatch.setitem(jarvis._st, "session", None)
        monkeypatch.setitem(jarvis._cm, "busy", False)
        monkeypatch.setitem(jarvis._cm, "last", None)
        # 12.52: un «modo privado» o un «modo breve» de una prueba no se cuela en la siguiente
        if jarvis.priv["on"]:
            jarvis.private_set(False)
        monkeypatch.setitem(jarvis.settings, "assistant_style", "normal")
        # 12.55: las frases que una prueba «enseñó» no se cuelan en la siguiente
        monkeypatch.setitem(jarvis.r55_memo, "data", {})
        monkeypatch.setattr(jarvis, "_r55_memo_save", lambda: None)
        # 12.74: un generador de imágenes o una IA que «descansa» en una prueba no se cuela en la siguiente
        monkeypatch.setitem(jarvis.im73, "cool", {})
        monkeypatch.setitem(jarvis.c73, "down", {})
        jarvis.rc76.clear()                            # 12.76: las respuestas guardadas no pasan de una prueba a otra
        monkeypatch.setitem(jarvis.bib76, "docs", [])  # 12.76: la biblioteca empieza vacía
        monkeypatch.setitem(jarvis.ex77, "uso", [])    # 12.77: lo que «ya usas» no pasa de una prueba a otra


@pytest.fixture
def ask(jv):
    """ask(frase) -> (quién la atendió, lo que dijo)."""
    def _ask(text, phone=False):
        rec = jv._rec
        rec.clear()
        if phone:                                  # como un mensaje de Telegram: por el telegram_run real
            out = jv.telegram_run(text)
            if not (rec.replies or rec.skills or rec.ai or rec.other or rec.routines):
                rec.other.append("bloqueado" if out.startswith("Por seguridad") else "nada")
                rec.replies.append((out, "TELEGRAM"))
        else:
            jv.process_command(text)
        return rec.who(), rec.said()
    return _ask


# En GitHub, los fallos salen como anotaciones (se ven en la página de la compilación), de diez en diez.
_failures = []


def pytest_runtest_logreport(report):
    if report.failed and report.when == "call":
        msg = str(report.longrepr).strip().splitlines()
        last = next((l for l in reversed(msg) if "AssertionError" in l or l.startswith("E ")), msg[-1] if msg else "")
        _failures.append(f"{report.nodeid.split('::')[-1]}: {last.strip()[:300]}")


def pytest_sessionfinish(session, exitstatus):
    if os.environ.get("GITHUB_ACTIONS") != "true" or not _failures:
        return
    for k in range(0, min(len(_failures), 100), 10):
        chunk = "\n".join(_failures[k:k + 10]).replace("%", "%25").replace("\r", "").replace("\n", "%0A")
        _real_stdout.write(f"::error title=Pruebas de Jarvis ({k + 1}-{min(k + 10, len(_failures))} de {len(_failures)})::{chunk}\n")
    _real_stdout.flush()
