"""12.127: más rápido al contestar (órdenes fijas, primera frase, salida de audio, guía en memoria)."""
import queue
import time

import pytest

import guia
import jarvis as jv
from nucleo import escucha as E
from nucleo import voz as V

LARGA = ("La fotosíntesis es el proceso con el que las plantas fabrican su alimento. Usan la luz del sol, el agua y el dióxido "
         "de carbono del aire. Como resultado producen glucosa y liberan el oxígeno que respiramos.")


@pytest.mark.parametrize("t", ["sube el volumen", "Súbele el volumen", "¿Qué hora es?", "siguiente canción", "pausa la música"])
def test_orden_fija_si(t):
    assert E.orden_fija(t)


@pytest.mark.parametrize("t", ["pon el volumen al 30", "escríbele a Juan", "apaga el pc", "sube el volumen y abre Word", "abre Word",
                               "borra la nota", ""])
def test_orden_fija_no(t):
    assert not E.orden_fija(t)


def _oir(monkeypatch, texto, **ajustes):
    vistos, hechas = [], []
    monkeypatch.setattr(jv, "refine_speech", lambda raw, fb: vistos.append(fb) or fb)
    monkeypatch.setattr(jv, "submit_command", lambda t, src="": hechas.append(t))
    monkeypatch.setattr(jv, "live_mode", lambda: "clasico")
    for k, v in ajustes.items():
        monkeypatch.setitem(jv.settings, k, v)
    monkeypatch.setattr(jv, "convo", dict(jv.convo))
    monkeypatch.setattr(jv, "wake_until", 0.0)
    jv.handle_voice(texto, b"\0" * 32000)
    return vistos, hechas


def test_la_fija_no_se_transcribe_dos_veces(monkeypatch):
    vistos, hechas = _oir(monkeypatch, "jarvis sube el volumen")
    assert vistos == [] and hechas == ["sube el volumen"]


def test_las_demas_si_se_revisan(monkeypatch):
    assert _oir(monkeypatch, "jarvis abre word")[0]
    assert _oir(monkeypatch, "jarvis sube el volumen", fast_fixed=False)[0]


def test_primera_frase():
    a, b = V._primera_frase(LARGA)
    assert a.endswith("alimento.") and b.startswith("Usan") and f"{a} {b}" == LARGA
    assert V._primera_frase("Hecho.") == ["Hecho."]
    assert V._primera_frase("x" * 300) == ["x" * 300]
    t = "Hoy en la reunión del colegio habló el Dr. Pérez sobre la convivencia escolar y los acuerdos del manual. " + "Después hubo preguntas de los padres."
    assert V._primera_frase(t)[0].endswith("manual.")


@pytest.mark.parametrize("motor,n", [("edge", 2), ("piper", 2), ("gemini", 1), ("fish", 1)])
def test_speak_parte_solo_lo_que_conviene(monkeypatch, motor, n):
    hablar = V.speak                                       # el de verdad (conftest cambia jv.speak)
    q = queue.Queue()
    dichos = []
    monkeypatch.setattr(jv, "tts_queue", q)
    monkeypatch.setattr(jv, "audio_ready", True)
    monkeypatch.setattr(jv, "ob110_synth", lambda it: dichos.append(it["text"]) or (None, False))
    monkeypatch.setitem(jv.settings, "tts_enabled", True)
    monkeypatch.setitem(jv.settings, "tts_backend", motor)
    hablar(LARGA)
    items = [q.get_nowait() for _ in range(q.qsize())]
    [i["future"].result(5) for i in items]
    assert len(items) == n and " ".join(i["text"] for i in items) == LARGA


def test_salida_de_audio_una_sola_vez(monkeypatch):
    abiertas = []

    class Mixer:
        quit = staticmethod(lambda: None)

        @staticmethod
        def init():
            time.sleep(0.1)
            abiertas.append(1)
    monkeypatch.setattr(jv, "pygame", type("P", (), {"mixer": Mixer}))
    monkeypatch.setattr(jv, "audio_ready", True)
    monkeypatch.setattr(jv, "_mix", {"last": 0.0})
    assert V.mixer_ready()
    time.sleep(0.3)
    V._mixer_fresh()                                       # al contestar ya está abierta
    assert abiertas == [1] and not V.mixer_ready()


def test_salida_de_audio_si_contesta_a_la_vez(monkeypatch):
    abiertas = []
    mx = type("M", (), {"quit": staticmethod(lambda: None), "init": staticmethod(lambda: (time.sleep(0.2), abiertas.append(1)))})
    monkeypatch.setattr(jv, "pygame", type("P", (), {"mixer": mx}))
    monkeypatch.setattr(jv, "audio_ready", True)
    monkeypatch.setattr(jv, "_mix", {"last": 0.0})
    V.mixer_ready()
    time.sleep(0.05)
    V._mixer_fresh()                                       # espera a la que ya se está abriendo; no la cierra
    time.sleep(0.3)
    assert abiertas == [1]


def test_guia_en_memoria_da_lo_mismo():
    g = jv.guide()
    ej = guia.best_example(g, "hazme la versión de lectura fácil porfa")
    assert ej and ej == guia.best_example(jv.guide(), "hazme la versión de lectura fácil porfa")
    assert isinstance(guia._words("hola mundo grande"), frozenset)
