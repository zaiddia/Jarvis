"""Pruebas de la 12.78: afinar las habilidades. (Corre de último: recorre la guía entera y deja estado.) La cortesía («Jarvis, … por favor») no cambia la orden, y cada ejemplo de la
guía que Jarvis atiende directo lo sigue atendiendo así dicho."""
import threading

import cortesia
from test_1227 import _reset, _settle  # noqa


def test_cortesia_pura():
    assert cortesia.strip("jarvis baja el brillo por favor", "Jarvis, baja el brillo por favor.") == ("baja el brillo", "Baja el brillo.")
    assert cortesia.strip("por favor pon musica", "Por favor, pon música") == ("pon musica", "Pon música")
    assert cortesia.strip("jarvis que hora es", "¿Jarvis, qué hora es?") == ("que hora es", "¿qué hora es?")
    assert cortesia.strip("jarvis", "Jarvis") == ("jarvis", "Jarvis")                         # solo el nombre: igual
    assert cortesia.strip("gracias jarvis", "Gracias, Jarvis")[0] == "gracias"
    t = "dile a juan por favor que llego tarde"
    assert cortesia.strip(t, t) == (t, t)                                                  # en medio se respeta


def test_toda_la_guia_con_cortesia(jv, ask, monkeypatch):
    """Cada ejemplo de la guía que se atiende sin la IA, también dicho «Jarvis, … por favor»."""
    monkeypatch.setattr(jv.webbrowser, "open", lambda *a, **k: None)
    monkeypatch.setattr(jv, "start_job", lambda label, fn, name="", *a, **k: None)
    monkeypatch.setattr(jv, "request_approval", lambda *a, **k: jv._rec.other.append("aprobacion"))
    import nucleo.encargos128 as EN128
    monkeypatch.setattr(EN128, "_en_run128", lambda it: it.update(estado="lista"))      # sin trabajo de fondo: su consulta a la IA se le apuntaba a la frase siguiente
    t0 = threading.active_count()
    bad, n = [], 0
    for c in jv.guide():
        for g in c["grupos"]:
            for e in g["ejemplos"]:
                if not e["probar"]:
                    continue
                _reset()
                jv.dictation_on.clear()                       # (en Windows el dictado queda encendido entre frases)
                try:
                    w, _ = ask(e["t"])
                except Exception:                             # (lo que la prueba sustituye, como la copia de seguridad)
                    continue
                direct = not jv._rec.ai and w not in ("nada",)
                _settle(jv, t0)
                if not direct:
                    continue
                n += 1
                _reset()
                jv.dictation_on.clear()
                w2, _ = ask("Jarvis, " + e["t"].rstrip("?.!") + " por favor")
                if jv._rec.ai or w2 == "nada":
                    bad.append(e["t"])
                _settle(jv, t0)
    jv.dictation_on.clear()
    assert n > 350
    assert len(bad) <= 2, bad                                     # («ya compré leche» depende de lo que haya en tus listas)


def test_lo_que_se_afino(jv, ask, monkeypatch):
    for frase in ("¿qué ventanas hay?", "voz de mujer", "plan de energía alto rendimiento", "repasa inglés"):
        ask(frase)
        assert not jv._rec.ai, frase
    monkeypatch.setitem(jv.settings, "assistant_mode", "general")
    who, said = ask("¿cuándo es el próximo festivo?")
    assert "Próximos festivos" in said
