"""Pruebas de la 12.85: «Humaniza este texto» (criterios de la skill «Humaniza tu IA», licencia MIT)."""
import estilo
import humanizar as HZ

RAW = """TEXTO:
Papás: la salida pedagógica es el viernes 12 a las 7:00 a. m. Los niños deben llevar almuerzo y la autorización firmada.
CAMBIOS:
- Quité «por medio de la presente nos permitimos informarles».
- Puse primero la fecha y la hora.
VERIFICAR:
- La hora de salida (7:00 a. m.).
"""


def test_puro():
    def ok(s):
        from jarvis import normalize
        return HZ.is_cmd(normalize(s), s)
    for s in ["humaniza este texto: hola", "Hazlo más natural: Estimados padres", "quítale el relleno: En la actualidad…",
              "que no suene a IA: Es crucial potenciar", "mejora este texto: hola papás", "reescríbelo: la reunión es el lunes",
              "mejora este correo: buenas", "ponlo con mis palabras: …", "hazme este comunicado más cercano: …"]:
        assert ok(s), s
    for s in ["mejora la conexión: wifi", "hazlo en Word: el taller", "humaniza", "mejora mi horario", "reescribe la fecha"]:
        assert not ok(s), s
    p = HZ.prompt("Estimados padres…", voz="Saluda con «Buenos días, familias». Trato de usted.")
    assert "Buenos días, familias" in p and "NO inventes cifras" in p and "TEXTO:" in p
    assert "español claro, cercano y directo" in HZ.prompt("x")
    body, ch, ver = HZ.parse(RAW)
    assert body.startswith("Papás: la salida") and len(ch) == 2 and ver == ["La hora de salida (7:00 a. m.)."]
    assert HZ.parse("TEXTO:\nHola.\nCAMBIOS:\n- uno\nVERIFICAR:\n- nada") == ("Hola.", ["uno"], [])
    assert HZ.parse("solo texto sin formato")[0] == "solo texto sin formato"


def test_humaniza_por_voz(jv, ask, monkeypatch):
    monkeypatch.setitem(jv.state, "ai", "ok")
    monkeypatch.setitem(jv.settings, "style_learn", True)
    monkeypatch.setitem(estilo.data, "perfil", "Saluda con «Buenos días, familias».")
    seen, shown = {}, []
    monkeypatch.setattr(jv, "ai_chat", lambda msgs, **k: seen.update(p=msgs[-1]["content"]) or RAW)
    monkeypatch.setattr(jv, "show", lambda m, o="": shown.append(m))
    monkeypatch.setattr(jv, "speak", lambda *a, **k: None)
    import threading
    monkeypatch.setattr(threading, "Thread", lambda target, daemon=True: type("T", (), {"start": lambda self: target()})())
    who, said = ask("mejora este texto: hola papas mañana no hay clase porque es festivo")   # antes: lo contestaba el calendario
    assert who == "ESTILO" and "con tu voz" in said
    assert "Buenos días, familias" in seen["p"] and "hola papas mañana no hay clase" in seen["p"]
    assert shown and "Papás: la salida pedagógica" in shown[-1] and "Antes de enviarlo, confirma" in shown[-1]
    who, said = ask("humaniza este texto:")
    assert "Pégame el texto" in said


def test_corrige_este_texto_tampoco_lo_toma_el_calendario(jv, ask, monkeypatch):
    seen = []
    monkeypatch.setattr(jv, "text_fix", lambda texto: seen.append(texto))
    monkeypatch.setattr(jv, "current_mode", lambda: "general")
    ask("corrige este texto: mañana no hay clase por el festivo")
    assert seen == ["mañana no hay clase por el festivo"]


def test_los_comunicados_van_sin_relleno(jv, monkeypatch):
    monkeypatch.setitem(jv.settings, "style_learn", False)
    assert "por medio de la presente" in jv.style_ctx()


def test_traduce_y_resume_no_los_toma_el_calendario(jv, ask):
    for p in ["traduce esto al inglés: mañana no hay clase", "resume este texto: mañana no hay clase porque es festivo y la reunión pasa al lunes",
              "resúmelo: hay clase el lunes"]:
        assert ask(p)[0] == "IA", p
    assert ask("¿mañana hay clase?")[0] == "CALENDARIO"
