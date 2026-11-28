"""Pruebas de la 12.75: diagramas de flujo desde el código y el modo ligero para la IA de tu PC."""
import json
import os

import diagrama as DG
import ligero as LG

PROG = '''def promedio(notas):
    total = 0
    for n in notas:
        total += n
    return total / len(notas)

notas = []
for i in range(3):
    notas.append(float(input("Nota: ")))
nombre = input("Nombre: ")
p = promedio(notas)
if p >= 3.0:
    print("Aprobó", nombre)
else:
    print("Reprobó")
'''


# ============================================================================ DIAGRAMAS DE FLUJO
def test_python_sin_ia():
    g = DG.from_python(PROG)
    assert [t for t, _ in g] == ["Programa principal", "Función promedio(notas)"]
    main = g[0][1]
    kinds = [s["t"] for s in main]
    assert kinds == ["proc", "mientras", "in", "proc", "si"]
    assert main[1]["x"] == "Para i en range(3)" and main[2]["x"] == "Leer nombre"
    assert main[4]["a"][0] == {"t": "out", "x": "Mostrar 'Aprobó', nombre"} and main[4]["b"][0]["t"] == "out"
    assert g[1][1][-1]["x"].startswith("Devolver")
    try:
        DG.from_python("if x\n  print(1)")
        assert False
    except SyntaxError:
        pass


def test_lo_que_dice_la_ia_se_revisa():
    d = {"diagramas": [{"titulo": "Programa", "pasos": [
        {"t": "entrada", "x": "Leer n"}, {"t": "rm -rf", "x": "nada"},
        {"t": "si", "x": "¿n > 0?", "a": [{"t": "out", "x": "Positivo"}], "b": [{"tipo": "salida", "texto": "No positivo"}]},
        {"t": "mientras", "x": "¿i < n?", "a": [{"t": "proc", "x": "i = i + 1"}]}]}]}
    g = DG.validate(d)
    assert len(g) == 1 and [s["t"] for s in g[0][1]] == ["in", "si", "mientras"]
    assert g[0][1][1]["b"][0] == {"t": "out", "x": "No positivo"}
    assert DG.validate({"diagramas": "x"}) == [] and DG.validate(None) == []
    many = {"diagramas": [{"titulo": "x", "pasos": [{"t": "proc", "x": str(i)} for i in range(500)]}]}
    assert DG.count(DG.validate(many)[0][1]) == DG.MAX_STEPS


def test_dibujo(tmp_path):
    from PIL import Image
    out = tmp_path / "f.png"
    w, h = DG.render(DG.from_python(PROG), str(out), "Promedio")
    img = Image.open(out)
    assert img.size == (w, h) and w > 500 and h > 600
    assert len(img.convert("RGB").getcolors(100000) or []) > 5    # tiene figuras de colores, no una hoja vacía


def test_hacer_el_diagrama_python_y_otro_lenguaje(jv, monkeypatch, tmp_path):
    monkeypatch.setitem(jv.settings, "output_dir", str(tmp_path))
    calls = []
    monkeypatch.setattr(jv, "ai_chat", lambda *a, **k: calls.append(1) or "{}")
    r = jv.flow_make(PROG, "promedio.py")
    assert r["via"] == "analizador" and r["partes"] == 2 and os.path.exists(r["ruta"]) and not calls
    assert "exacto" in jv.flow_text(r) and r["ruta"] in jv.generated_files
    js = "let n = prompt('n');\nif (n > 0) { alert('positivo'); }"
    monkeypatch.setattr(jv, "ai_chat", lambda *a, **k: json.dumps({"diagramas": [{"titulo": "Programa principal", "pasos": [
        {"t": "in", "x": "Leer n"}, {"t": "si", "x": "¿n > 0?", "a": [{"t": "out", "x": "Mostrar positivo"}], "b": []}]}]}))
    r = jv.flow_make(js, "num.js")
    assert r["via"] == "ia" and r["lenguaje"] == "JavaScript" and "revísalo" in jv.flow_text(r)


def test_voz_y_tarjeta(jv, ask, monkeypatch):
    got = []
    monkeypatch.setattr(jv, "flow_job", lambda code, name="": got.append((code, name)))
    who, said = ask("haz el diagrama de flujo de este código:\n```python\nx = 1\nprint(x)\n```")
    assert got and "print(x)" in got[-1][0] and "sin ejecutarlo" in said
    import nucleo.adjuntar as AD
    assert AD.ACTIONS["codigo_flujo"] == "Diagrama de flujo"


def test_estudio_diagrama(jv, monkeypatch, tmp_path):
    monkeypatch.setitem(jv.settings, "output_dir", str(tmp_path))
    monkeypatch.setattr(jv, "start_job", lambda label, fn, name="": fn())
    c = jv.app.test_client()
    r = c.post("/estudio/api/codigo", json={"accion": "diagrama", "codigo": PROG, "nombre": "p.py"}).get_json()
    res = jv.e73["jobs"][r["job"]]["res"]
    assert res["accion"] == "diagrama" and "sin IA" in res["ia"]
    png = c.get(res["imagen"])
    assert png.status_code == 200 and png.data[:4] == b"\x89PNG"


# ============================================================================ MODO LIGERO
def test_modelo_pequeno():
    assert LG.params_b("qwen3:4b") == 4 and LG.params_b("gemma-4-e2b") == 2 and LG.params_b("llama3.2:3b") == 3
    assert LG.params_b("Qwen3.6-35B-A3B") == 35 and LG.params_b("gemma3:12b") == 12 and LG.params_b("mistral") is None
    assert LG.is_small("qwen3.5-0.8b") and not LG.is_small("gemma3:12b") and LG.is_small("mi-modelo", gb=2.5)
    assert LG.wants_lite("auto", True, "qwen3:4b") and not LG.wants_lite("auto", False, "qwen3:4b")
    assert not LG.wants_lite("off", True, "qwen3:4b") and LG.wants_lite("on", True, "gemma3:27b")
    cat = "- brillo(nivel): Ajusta el brillo de la pantalla\n- volumen(accion): Sube o baja el volumen\n- alarma(hora): Pone una alarma"
    assert LG.pick_actions(cat, "sube el brillo de la pantalla").startswith("- brillo") and "alarma" not in LG.pick_actions(cat, "sube el brillo")


def test_instrucciones_cortas_en_el_pc(jv, monkeypatch):
    import nucleo.ia as IA
    monkeypatch.setattr(jv, "ask_ai", IA.ask_ai)
    sent = []
    monkeypatch.setattr(jv, "_is_local_ai", lambda cfg=None: True)
    monkeypatch.setattr(jv, "_ai_cfg", lambda o=None: {"kind": "openai", "model": "qwen3.5-4b", "spec": {"local": True}, "ai_provider": "motor"})
    monkeypatch.setattr(jv, "ai_chat", lambda msgs, json_mode=False, max_tokens=None: sent.append(msgs) or '{"accion": "chat", "respuesta": "hola"}')
    monkeypatch.setitem(jv.settings, "ai_lite", "auto")
    jv.ask_ai("sube el brillo", route=True)
    lite = sent[-1][0]["content"]
    monkeypatch.setitem(jv.settings, "ai_lite", "off")
    jv.ask_ai("sube el brillo", route=True)
    full = sent[-1][0]["content"]
    assert len(lite) < len(full) / 2 and "brillo" in lite and LG.LITE_RULES[:30] in lite
    assert "escribir(texto)" in full and "escribir(texto)" not in lite


def test_voz_modo_ligero(jv, ask, monkeypatch):
    applied = []
    monkeypatch.setattr(jv, "apply_settings", lambda d: applied.append(d))
    ask("activa el modo ligero")
    ask("desactiva el modo ligero")
    assert applied == [{"ai_lite": "on"}, {"ai_lite": "off"}]
    who, said = ask("¿está activo el modo ligero?")
    assert "modo ligero" in said
