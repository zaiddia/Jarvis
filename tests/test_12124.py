"""Pruebas de la 12.124: botones de Windows, plan del día, parada de emergencia, silencios, archivos y explicación con imágenes."""
import datetime
import json
import os
import subprocess
import sys
import threading
import time

import pytest

import aprobaciones
import archivosid as AR
import calendario
import compromisos
import explica as EX
import horario
import manos as MN
import notas
import plandia as PD
import silencios as SI


@pytest.fixture(autouse=True)
def _limpio():
    """Lo de estas pruebas no se queda para las demás."""
    antes, d = list(aprobaciones.items), aprobaciones._dir
    yield
    aprobaciones.items[:], aprobaciones._dir = antes, d


# ============================================================================ MANOS (lógica)
def _b(nombre, x=0, y=0, tipo="botón", **k):
    return {"nombre": nombre, "tipo": tipo, "x": x, "y": y, "activo": True, "clave": False, **k}


@pytest.mark.parametrize("frase,sale", [
    ("pulsa Guardar", ("pulsar", "Guardar")), ("presiona el botón Aceptar", ("pulsar", "Aceptar")), ("haz clic en la pestaña Insertar en Word", ("pulsar", "Insertar en Word")),
    ("escribe Séptimo A en el campo Curso", ("escribir", "Séptimo A", "Curso")), ("¿qué botones hay en esta ventana?", ("listar",)),
    ("presiona enter", None), ("pulsa control c", None), ("presiona la tecla escape", None), ("escribe un cuento sobre el campo", None), ("¿qué opciones tengo para el viernes?", None)])
def test_orden_de_manos(jv, frase, sale):
    assert MN.orden(frase, jv.normalize(frase)) == sale


def test_escoger_boton():
    its = [_b("Guardar"), _b("Guardar como", 50), _b("Cancelar", 90)]
    assert MN.escoger(its, "guardar") == ("uno", its[0])
    assert MN.escoger(its, "guardar como")[1] is its[1]
    assert MN.escoger(its, "exportar")[0] == "nada"
    dos = [_b("Eliminar", 0, 50), _b("Eliminar", 0, 10)]
    assert MN.escoger(dos, "eliminar")[0] == "varios"
    assert MN.escoger(dos, "el segundo eliminar") == ("uno", dos[0])


@pytest.mark.parametrize("n,p", [("Guardar", "ok"), ("Enviar", "permiso"), ("No guardar", "permiso"), ("Eliminar todo", "permiso"), ("Instalar", "permiso"), ("Pagar ahora", "tuyo"),
                                 ("Siguiente", "ok"), ("Publicar", "permiso"), ("Comprar", "tuyo")])
def test_permiso_de_cada_boton(n, p):
    assert MN.permiso(_b(n)) == p


class Falso:
    def __init__(self):
        self.items, self.campos, self.hechos, self.cambia, self.prot = [_b("Guardar"), _b("Enviar", 60)], [_b("Curso", tipo="campo"), _b("Contraseña", 9, 9, "campo", clave=True)], [], True, ""

    def ventana(self, nombre=""):
        return (7, "Carta - Word") if not nombre or "word" in nombre.lower() else (0, "")

    def protegida(self, h):
        return self.prot

    def escanear(self, h, tipos, *a):
        return self.campos if "EditControl" in tipos else self.items

    def huella(self, h):
        return len(self.hechos) if self.cambia else 0

    def pulsar(self, h, it):
        self.hechos.append(it["nombre"])

    def escribir(self, h, it, texto):
        self.hechos.append((it["nombre"], texto))
        return texto


@pytest.fixture
def manos(jv, monkeypatch):
    f = Falso()
    monkeypatch.setitem(jv.mn124, "backend", f)
    f.pend = []
    monkeypatch.setattr(jv, "request_approval", lambda tipo, titulo, detalle="", on_ok=None, on_no=None, **k: f.pend.append((titulo, on_ok)))
    f.avisos = []
    monkeypatch.setattr(jv, "notify", lambda t, o="": f.avisos.append(t))
    return f


def test_pulsa_y_dice_la_verdad(jv, manos, ask):
    assert "Pulsé «Guardar» en Carta" in ask("pulsa guardar en word")[1] and manos.hechos == ["Guardar"]
    manos.cambia = False
    assert "no veo que haya cambiado nada" in ask("pulsa guardar")[1]
    assert "No veo «Imprimir»" in ask("pulsa Imprimir")[1]


def test_lo_grave_espera_el_si(jv, manos, ask):
    ask("pulsa enviar")
    assert manos.hechos == [] and "Enviar" in manos.pend[0][0]
    manos.pend[0][1]()
    assert manos.hechos == ["Enviar"] and "Pulsé" in manos.avisos[0]


def test_campos_y_claves(jv, manos, ask):
    assert "Escribí «Séptimo A»" in ask("escribe Séptimo A en el campo Curso")[1]
    assert "lo llenas tú" in ask("escribe hola123 en el campo Contraseña")[1] and len(manos.hechos) == 1
    manos.prot = "«KeePass» es un programa protegido: ahí pulsas tú"
    assert "protegido" in ask("pulsa guardar")[1] and len(manos.hechos) == 1


def test_manos_no_a_distancia(jv, manos, ask, monkeypatch):
    monkeypatch.setattr(jv._tl, "via", "enlace", raising=False)
    assert jv.manos124_voice("pulsa guardar", "pulsa guardar") and manos.hechos == []


# ============================================================================ PLAN DEL DÍA
L = datetime.datetime(2026, 11, 9, 8, 0)               # un lunes


def _t(i, texto, vence="", m=60):
    return {"id": i, "texto": texto, "vence": vence, "min": m, "orden": i}


def test_plan_respeta_clases_y_vencimientos():
    clases = [(L.replace(hour=9), L.replace(hour=12))]
    p = PD.planear(L, [_t("a", "sin fecha"), _t("b", "calificar 7A", "2026-11-09", 60)], lambda d: clases if d == L.date() else [])
    b = [x for x in p["bloques"] if x["id"] == "b"]
    assert p["bloques"][0]["id"] == "b" and b[0]["a"] == L and not p["tarde"]
    assert all(x["b"] <= clases[0][0] or x["a"] >= clases[0][1] for x in p["bloques"])
    assert round(sum((x["b"] - x["a"]).total_seconds() for x in b) / 60) == 69


def test_plan_avisa_lo_que_no_cabe_y_el_aplazo():
    lleno = lambda d: [(datetime.datetime.combine(d, datetime.time(8)), datetime.datetime.combine(d, datetime.time(16)))]      # noqa: E731
    ts = [_t("a", "informe", "2026-11-10", 160), _t("b", "guía", "2026-11-10", 90)]
    antes = PD.planear(L, ts, lleno)
    assert not antes["tarde"]
    luego = PD.planear(L, ts, lleno, no_antes={"a": datetime.date(2026, 11, 10)})
    assert [x["id"] for x in PD.comparar(antes, luego)]
    mucho = PD.planear(L, [_t("a", "informe", "2026-11-09", 600)], lleno)
    assert mucho["tarde"] and "Ojo" in PD.hablar(mucho, L.date())


@pytest.fixture
def agenda(jv, monkeypatch, tmp_path):
    PD.configure(str(tmp_path / "plandia.json"))
    monkeypatch.setattr(notas, "notes", [{"id": "n1", "texto": "calificar los talleres de 7A", "fecha": "", "hora": "", "hecho": False, "creado": 1},
                                         {"id": "n2", "texto": "enviar el informe a coordinación", "fecha": "", "hora": "", "hecho": False, "creado": 2}])
    monkeypatch.setattr(notas, "pending", lambda: [x for x in notas.notes if not x["hecho"]])
    monkeypatch.setattr(notas, "set_done", lambda i, *a: [x.update(hecho=True) for x in notas.notes if x["id"] == i])
    monkeypatch.setattr(compromisos, "pending", lambda *a: [])
    monkeypatch.setattr(calendario, "upcoming", lambda *a, **k: [])
    monkeypatch.setattr(horario, "items", [])
    yield
    PD._path, PD.data = None, {"est": {}, "hist": [], "cur": None}


def test_plan_por_voz(jv, agenda, ask, monkeypatch):
    monkeypatch.setitem(jv.settings, "plan_start", "00:00")
    monkeypatch.setitem(jv.settings, "plan_end", "23:59")
    who, said = ask("planea mi día")
    assert who == "PLAN" and "aproximados" in said
    assert "40 minutos" in ask("calificar los talleres me toma 40 minutos")[1] and PD.data["est"]["n1"] == 40
    assert "Sí te alcanza" in ask("¿me alcanza el tiempo hoy?")[1]
    assert "todo lo demás sigue a tiempo" in ask("¿qué pasa si aplazo calificar los talleres para mañana?")[1]
    ask("empiezo a calificar los talleres")
    PD.data["cur"]["t"] -= 50 * 60
    assert "50 minutos" in ask("terminé")[1] and notas.notes[0]["hecho"]
    assert PD.estimar("otro", "calificar los talleres de 8B")[1] == "lo que te tomó antes"
    monkeypatch.setattr(jv, "apply_settings", lambda d: jv.settings.update(d))
    ask("mi jornada es de 6 a 3 pm")
    assert (jv.settings["plan_start"], jv.settings["plan_end"]) == ("06:00", "15:00")


def test_plan_usa_el_calendario_y_las_clases(jv, agenda, monkeypatch):
    monkeypatch.setattr(horario, "items", [{"dia": 0, "inicio": "07:00", "fin": "12:00", "curso": "7A", "materia": "x"}])
    monkeypatch.setattr(calendario, "upcoming", lambda *a, **k: [{"inicio": "2026-11-09T12:00", "fin": "2026-11-09T14:00", "titulo": "Comité"}])
    monkeypatch.setattr(horario, "off_until", None)
    p, _ts = jv.pd124_plan(L)
    assert p["bloques"][0]["a"] == L.replace(hour=14)


# ============================================================================ PARADA DE EMERGENCIA
def test_parada_de_emergencia(jv, ask, monkeypatch, tmp_path):
    aprobaciones.configure(str(tmp_path))
    corrio = []
    it = aprobaciones.add("manos", "Pulsar «Enviar»")
    ctl = {"cancel": False}
    monkeypatch.setitem(jv.project_runs, "p", ctl)
    try:
        assert "Paré todo" in ask("parada de emergencia")[1]
        assert jv.alto124["on"] and ctl["cancel"] and aprobaciones.get(it["id"])["estado"] == "rechazada"
        assert "reanuda" in ask("abre la calculadora")[1]
        otra = aprobaciones.add("manos", "Otra")
        assert jv.resolve_approval(otra["id"], True) is None and aprobaciones.get(otra["id"])["estado"] == "pendiente" and corrio == []
        monkeypatch.setattr(jv._tl, "via", "tarea", raising=False)
        assert "reanuda" in ask("reanuda")[1] and jv.alto124["on"]
        monkeypatch.setattr(jv._tl, "via", None, raising=False)
        assert "sigo" in ask("reanuda")[1] and not jv.alto124["on"]
    finally:
        jv.alto124["on"] = False


def test_registro_sellado(tmp_path):
    aprobaciones.configure(str(tmp_path))
    f = tmp_path / "registro" / (datetime.date.today().strftime("%Y-%m") + ".jsonl")
    f.parent.mkdir()
    f.write_text('{"ts": "2026-01-01", "evento": "hecha", "texto": "de antes"}\n', encoding="utf-8")
    for i in range(4):
        aprobaciones.log("hecha", texto=f"acción {i}")
    assert aprobaciones.revisar_registro() == (4, [])
    rows = f.read_text(encoding="utf-8").splitlines()
    f.write_text("\n".join(rows[:2] + rows[3:]) + "\n", encoding="utf-8")
    assert aprobaciones.revisar_registro()[1][0][1] == 3
    f.write_text("\n".join(rows).replace("acción 1", "acción 9") + "\n", encoding="utf-8")
    assert aprobaciones.revisar_registro()[1]


# ============================================================================ SILENCIOS
def _ff():
    imageio = pytest.importorskip("imageio_ffmpeg")
    return imageio.get_ffmpeg_exe()


@pytest.mark.parametrize("ext", ["mp4", "mp3"])
def test_quitar_silencios_de_verdad(tmp_path, ext):
    ff, src = _ff(), str(tmp_path / f"clase.{ext}")
    snd = "aevalsrc='if(lt(t,2)+between(t,5,7)+gt(t,10),0.4*sin(2*PI*440*t),0)':d=12:s=44100"
    vid = ["-f", "lavfi", "-i", "testsrc=s=320x180:r=30:d=12"] if ext == "mp4" else []
    subprocess.run([ff, "-y", *vid, "-f", "lavfi", "-i", snd, *(["-pix_fmt", "yuv420p"] if vid else []), src], check=True, capture_output=True)
    antes = open(src, "rb").read()
    r = SI.cortar(ff, src)
    assert r["ok"], r
    assert r["cortes"] == 3 and 6 <= r["despues"] <= 7.6 and open(src, "rb").read() == antes
    assert os.path.basename(r["out"]) == f"clase (sin silencios).{ext}"
    if ext == "mp4":                                    # imagen y sonido duran lo mismo
        d = [float(SI.info(ff, _solo(ff, r["out"], m, tmp_path))["secs"]) for m in ("v", "a")]
        assert abs(d[0] - d[1]) < 0.12, d
    assert not SI.cortar(ff, r["out"])["ok"]            # ya no hay qué quitar


def _solo(ff, path, m, tmp):
    out = str(tmp / f"solo_{m}.mkv")
    subprocess.run([ff, "-y", "-i", path, "-map", f"0:{m}", "-c", "copy", out], check=True, capture_output=True)
    return out


def test_conservar_deja_aire():
    log = "silence_start: 2\nsilence_end: 5 | silence_duration: 3\nsilence_start: 8\n"
    assert SI.conservar(log, 10) == [(0.0, 2.18), (4.82, 8.18)]


# ============================================================================ ARCHIVOS POR LO QUE DICEN
def test_encuentra_por_el_contenido(jv, tmp_path, ask, monkeypatch):
    docx = pytest.importorskip("docx")
    d = docx.Document()
    d.add_paragraph("Institución Educativa. Evaluación de fracciones heterogéneas, grado séptimo")
    d.save(str(tmp_path / "Documento1.docx"))
    (tmp_path / "circular paseo.txt").write_text("Salida al zoológico", encoding="utf-8")
    monkeypatch.setattr(jv, "ar124_folders", lambda: [str(tmp_path)])
    import nucleo.medios124 as M
    monkeypatch.setattr(M, "ar124_folders", lambda: [str(tmp_path)])
    r = AR.buscar("la evaluación de fracciones", [str(tmp_path)])
    assert r[0]["path"].endswith("Documento1.docx") and r[0]["dentro"]
    _w, said = ask("encuéntrame el examen de fracciones heterogéneas")
    assert "Documento1.docx" in said or "No encontré" in said
    assert "Documento1.docx" in ask("¿dónde guardé la evaluación de fracciones?")[1]
    assert "circular paseo" in ask("encuentra la circular del paseo")[1]
    assert "No encontré" in ask("encuentra el contrato de arrendamiento")[1]


# ============================================================================ EXPLICACIÓN CON IMÁGENES
EXTRACTO = ("La fotosíntesis es un proceso químico que ocurre en las plantas, las algas y algunas bacterias. Usa la energía de la luz del sol. Produce oxígeno.\n"
            "== Cloroplastos ==\nLos cloroplastos son los orgánulos donde ocurre la fotosíntesis en las células de las plantas verdes.\n"
            "=== Tilacoides ===\nLos tilacoides son sacos aplanados que contienen la clorofila y capturan la energía de la luz solar.\n"
            "== Véase también ==\nRespiración celular, quimiosíntesis y muchas otras cosas que no deben salir en la explicación.\n")


def _foto(t, lic="CC BY-SA 4.0", w=900, h=600, desc="", mime="image/jpeg"):
    return {"title": f"Archivo:{t}", "imageinfo": [{"thumburl": "https://upload.wikimedia.org/x.jpg", "descriptionurl": "https://commons.wikimedia.org/wiki/x", "mime": mime, "width": w, "height": h,
                                                    "extmetadata": {"LicenseShortName": {"value": lic}, "Artist": {"value": "<a href='x'>Ana</a>"}, "ImageDescription": {"value": desc}}}]}


def test_explica_arma_y_elige_fotos():
    g = EX.armar({"query": {"pages": [{"title": "Fotosíntesis", "fullurl": "https://es.wikipedia.org/wiki/F", "extract": EXTRACTO}]}})
    assert [p["nombre"] for p in g["partes"]] == ["Lo principal", "Cloroplastos"]
    assert g["partes"][1]["tarjetas"][1]["titulo"] == "Tilacoides"
    fs = EX.fotos([_foto("Commons-logo.svg", mime="image/svg+xml"), _foto("Fotosintesis hoja.jpg", desc="Fotosíntesis en una hoja"), _foto("Cloroplastos.jpg", desc="Cloroplastos de células vegetales"),
                   _foto("Fotosintesis privada.jpg", lic="Uso legítimo")], g["partes"], g["titulo"])
    assert [f["pie"] for f in fs] == ["Fotosíntesis en una hoja", "Cloroplastos de células vegetales"] and fs[1]["parte"] == 1 and fs[0]["autor"] == "Ana"
    assert EX.armar({"query": {}}) is None and EX.armar({}) is None


def test_recorrido_por_voz(jv, ask, monkeypatch):
    dos = [json.dumps({"query": {"pages": [{"title": "Fotosíntesis", "fullurl": "https://es.wikipedia.org/wiki/F", "extract": EXTRACTO}]}}),
           json.dumps({"query": {"pages": [_foto("Fotosintesis.jpg")]}})]
    monkeypatch.setattr(jv, "_get_text", lambda u, timeout=12: dos[1 if "generator=images" in u else 0])
    abre, dicho = [], []
    monkeypatch.setattr(jv, "open_window", lambda p, t: abre.append(p))
    monkeypatch.setattr(jv, "speak", lambda t, *a, **k: dicho.append(t))
    monkeypatch.setattr(jv, "start_job", lambda n, fn, k="": fn())
    import nucleo.medios124 as M
    monkeypatch.setattr(M, "_wait124", lambda t, n: jv.ex124["tour"] and jv.ex124["n"] == n)
    monkeypatch.setattr(M.time, "sleep", lambda s: None)
    ask("explícame con imágenes la fotosíntesis")
    for th in threading.enumerate():
        if th.name == "recorrido":
            th.join(5)
    assert abre == ["/explica"] and len(dicho) == 3 and dicho[1].startswith("Cloroplastos. ") and not jv.ex124["tour"]
    st = jv.ex124_state()
    assert st["g"]["fotos"]
    jv.ex124.update(g=None, tour=False)


def test_paginas_solo_en_este_equipo(jv):
    c = jv.app.test_client()
    assert c.get("/explica").status_code == 200
    assert c.get("/explica", environ_overrides={"REMOTE_ADDR": "192.168.1.9"}).status_code in (403, 404)


# ============================================================================ DE VERDAD EN WINDOWS
FORMA = r'''
Add-Type -AssemblyName System.Windows.Forms
$f = New-Object Windows.Forms.Form; $f.Text = "Prueba Manos 124"; $f.TopMost = $true
$b = New-Object Windows.Forms.Button; $b.Text = "Saludar"; $b.Top = 10; $b.Add_Click({ $f.Text = "Prueba Manos 124 listo" })
$l = New-Object Windows.Forms.TextBox; $l.AccessibleName = "Curso"; $l.Top = 50
$p = New-Object Windows.Forms.TextBox; $p.AccessibleName = "Clave"; $p.UseSystemPasswordChar = $true; $p.Top = 90
$f.Controls.AddRange(@($b, $l, $p)); [void]$f.ShowDialog()
'''


@pytest.mark.skipif(sys.platform != "win32", reason="solo Windows")
def test_manos_en_una_ventana_de_verdad(jv, ask, tmp_path, monkeypatch):
    pytest.importorskip("uiautomation")
    ps = tmp_path / "f.ps1"
    ps.write_text(FORMA, encoding="utf-8")
    monkeypatch.setitem(jv.mn124, "backend", None)
    pr = subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps)])
    try:
        import skills
        end = time.time() + 40
        while time.time() < end and not any("Prueba Manos" in (w.get("title") or skills._title_of(w["hwnd"])) for w in skills.list_windows()):
            time.sleep(0.5)
        else:
            if time.time() >= end:
                pytest.skip("este Windows no muestra ventanas")
        time.sleep(1)
        said = ask("escribe Séptimo A en el campo Curso en Prueba Manos")[1]
        assert "Escribí «Séptimo A»" in said, said
        said = ask("escribe hola en el campo Clave en Prueba Manos")[1]
        assert "lo llenas tú" in said, said
        said = ask("pulsa Saludar en Prueba Manos")[1]
        assert "Pulsé «Saludar»" in said and "no veo" not in said, said
        assert any("listo" in skills._title_of(w["hwnd"]) for w in skills.list_windows())
    finally:
        pr.kill()
