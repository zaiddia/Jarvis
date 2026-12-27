"""12.128: varias tareas a la vez, reuniones, historietas, trámites en Windows y grabaciones del celular."""
import array
import base64
import json
import math
import os
import re
import subprocess
import sys
import threading
import time

import pytest

import aprobaciones
import encargos as EN
import historieta as HI
import reunionpc as RP
import tramites as TR


def espera(f, seg=8):
    t = time.time()
    while time.time() - t < seg:
        if f():
            return True
        time.sleep(0.02)
    return False


@pytest.fixture(autouse=True)
def _limpio(jv, monkeypatch, tmp_path):
    antes, d = list(aprobaciones.items), aprobaciones._dir
    aprobaciones.items[:] = []
    monkeypatch.setitem(jv.en128, "items", [])
    monkeypatch.setitem(jv.en128, "n", 0)
    monkeypatch.setitem(jv.hi128, "h", None)
    monkeypatch.setitem(jv.settings, "output_dir", str(tmp_path / "docs"))
    monkeypatch.setattr(jv, "CONFIG_DIR", str(tmp_path / "conf"))
    yield
    jv.en128_stop()
    aprobaciones.items[:], aprobaciones._dir = antes, d


@pytest.fixture
def avisos(jv, monkeypatch):
    out = []
    real = jv.notify

    def nt(t, o="JARVIS"):
        if not jv.en128_take(t):
            out.append(t)
    monkeypatch.setattr(jv, "notify", nt)
    assert real
    return out


def si(jv):
    jv.resolve_approval(aprobaciones.pending()[-1]["id"], True)


# ============================================================================ VARIAS TAREAS
@pytest.mark.parametrize("s,n", [
    ("encárgate de preparar el quiz de 8B, buscar un video de células y resumir la circular", ["prepara el quiz de 8B", "busca un video de células", "resume la circular"]),
    ("haz estas tres cosas: 1) haz un quiz de sumas y restas 2) busca noticias 3) dime el dólar", ["haz un quiz de sumas y restas", "busca noticias", "dime el dólar"]),
    ("encárgate de la clase", []), ("encárgate de eso", []), ("haz un quiz de sumas y restas", [])])
def test_partir_encargos(s, n):
    assert EN.pedido(s) == n


@pytest.mark.parametrize("s,c", [
    ("¿cómo van las tareas?", ("estado", None)), ("cancela la segunda", ("cancela", 2)), ("cancela la tarea 1", ("cancela", 1)), ("cancela la alarma", None), ("para la música", None),
    ("la tarea 2 que sea para 9A", ("cambia", 2, "sea para 9A")), ("mejor para 9A", ("cambia", 2, "para 9A")), ("cancela", None), ("la tarea de matemáticas quedó para el viernes", None)])
def test_control_de_encargos(s, c):
    assert EN.control(s, [1, 2]) == c
    if c and c[0] != "estado":
        assert EN.control(s, []) is None


def test_varias_a_la_vez_y_se_cuentan(jv, ask, monkeypatch, avisos):
    puerta, vistas, a_la_vez, pico = threading.Event(), [], [0], [0]
    real = jv.process_command

    def pc(t):
        if t.startswith("encárgate"):
            return real(t)
        assert jv._tl.remote                            # nada peligroso se cuela
        a_la_vez[0] += 1
        pico[0] = max(pico[0], a_la_vez[0])
        vistas.append(t)
        puerta.wait(5)
        a_la_vez[0] -= 1
        jv._tl.capture.append("Hice " + t)
    monkeypatch.setattr(jv, "process_command", pc)
    assert "me encargo de 4 tareas" in ask("encárgate de buscar uno dos, buscar tres cuatro, buscar cinco seis y buscar siete ocho")[1]
    assert espera(lambda: len(vistas) == 3)
    time.sleep(0.1)
    filas = jv.jobs_list()
    assert len(vistas) == 3 and [f["n"] for f in filas] == [1, 2, 3, 4] and any(f["paso"] == "Esperando turno" for f in filas)
    puerta.set()
    assert espera(lambda: len(avisos) == 4)
    assert pico[0] == 3 and sum("Hice busca uno dos" in a for a in avisos) == 1
    assert all(f["estado"] == "lista" for f in jv.jobs_list())


def test_la_tarea_espera_lo_que_dejo_andando(jv, monkeypatch, avisos):
    puerta = threading.Event()

    def pc(t):
        jv._tl.capture.append("Creo la imagen…")
        jv.start_job("Creando la imagen", lambda: (puerta.wait(5), jv.notify("Lista la imagen del gato.")), "imagen")
    monkeypatch.setattr(jv, "process_command", pc)
    it = jv.en128_add("dibuja un gato")
    assert espera(lambda: it["hijos"] == 1)
    assert it["estado"] == "haciendo" and it["paso"] == "Creando la imagen" and len(jv.jobs_list()) == 1 and not avisos
    puerta.set()
    assert espera(lambda: avisos)
    assert "Tarea 1 lista: dibuja un gato. Lista la imagen del gato." in avisos[0] and "Creo la imagen" not in avisos[0]


def test_cancelar_corta_en_la_siguiente_consulta(jv, monkeypatch, avisos):
    puerta, sigue = threading.Event(), []

    def pc(t):
        puerta.wait(5)
        jv.en128_check()
        sigue.append(1)
    monkeypatch.setattr(jv, "process_command", pc)
    it = jv.en128_add("busca algo largo")
    assert espera(lambda: it["estado"] == "haciendo")
    assert jv.en128_cancel(1)
    puerta.set()
    time.sleep(0.4)
    assert not sigue and not avisos and it["estado"] == "cancelada"


def test_cambiar_una_tarea(jv, ask, monkeypatch, avisos):
    puerta, vistas, real = threading.Event(), [], jv.process_command
    monkeypatch.setattr(jv, "process_command", lambda t: real(t) if t.startswith("cambia") else (vistas.append(t), puerta.wait(3)))
    monkeypatch.setitem(jv.state, "ai", "ok")
    monkeypatch.setattr(jv, "ai_chat", lambda m, **k: "prepara el quiz de fracciones para 9A")
    jv.en128_add("prepara el quiz de fracciones para 8B")
    assert espera(lambda: vistas)
    assert "la tarea 1: prepara el quiz de fracciones para 9A" in ask("cambia la tarea 1: que sea para 9A")[1]
    assert espera(lambda: len(vistas) == 2)
    assert vistas[1].endswith("9A") and [i["n"] for i in jv.en128_vivos()] == [1]
    puerta.set()


def test_desde_la_voz_en_vivo(jv, monkeypatch):
    dadas = []
    monkeypatch.setattr(jv, "en128_encargar", lambda o: dadas.append(o) or "Listo")
    assert any(f["name"] == "encargar_tareas" for f in jv.LIVE_FUNCS)
    import nucleo.encargos128 as M
    monkeypatch.setattr(M, "en128_encargar", lambda o: dadas.append(o) or "Listo")
    r = jv._live_tools([{"id": "1", "name": "encargar_tareas", "args": {"tareas": "prepara un quiz de sumas; busca un video de células"}}])
    assert dadas == [["prepara un quiz de sumas", "busca un video de células"]] and r[0]["response"] == {"result": "Listo"}


# ============================================================================ REUNIONES
@pytest.mark.parametrize("s,o", [("graba la reunión", "graba"), ("graba la reunión solo en mi PC", "graba"), ("termina la grabación", "para"), ("borra la grabación", "descarta"),
                                 ("graba un podcast de repaso sobre células", None), ("graba la planilla", None), ("toma nota de comprar pan", None)])
def test_frases_de_grabar(jv, s, o):
    r = RP.orden(jv.normalize(s))
    assert (r and r[0]) == o
    if "solo en mi" in s:
        assert r[1]["local"]


class Tono:
    """Una entrada de sonido de mentira: un tono distinto para el PC y para el micrófono."""
    falla = set()

    def __init__(self, cual):
        if cual in self.falla:
            raise OSError("no hay dispositivo")
        self.f, self.n = (440 if cual == "pc" else 880), 0

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass

    def read(self):
        time.sleep(0.02)
        k = RP.RATE // 4
        b = array.array("h", (int(9000 * math.sin(2 * math.pi * self.f * (self.n + i) / RP.RATE)) for i in range(k)))
        self.n += k
        return b.tobytes()


@pytest.fixture
def graba(jv, monkeypatch):
    if not jv._ffmpeg():
        pytest.skip("sin ffmpeg")
    monkeypatch.setitem(jv.gr128, "abrir", Tono)
    monkeypatch.setitem(jv.gr128, "on", False)
    Tono.falla = set()
    yield
    jv.gr128_stop(acta=False, tira=True)


def _energia(path, f, ff):
    raw = subprocess.run([ff, "-loglevel", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"], capture_output=True).stdout
    a = array.array("h", raw)[8000:24000]
    s = sum(v * math.sin(2 * math.pi * f * i / 16000) for i, v in enumerate(a))
    c = sum(v * math.cos(2 * math.pi * f * i / 16000) for i, v in enumerate(a))
    return math.hypot(s, c) / len(a)


def test_graba_pide_permiso_mezcla_y_borra_el_audio(jv, ask, graba, monkeypatch, avisos):
    visto = {}

    def run(it, with_minutes=True):
        ff = jv._ffmpeg()
        visto.update(acta=with_minutes, pc=_energia(it["ruta"], 440, ff), mic=_energia(it["ruta"], 880, ff), nada=_energia(it["ruta"], 600, ff), ruta=it["ruta"])
        return "acta.docx"
    monkeypatch.setattr(jv, "media_run", run)
    who, said = ask("graba la reunión")
    assert "avísales a los presentes" in said and not jv.gr128["on"]     # sin tu «sí» no se graba nada
    si(jv)
    assert espera(lambda: jv.gr128["on"])
    assert any(j["t"] == "Grabando la reunión" and j["parar"] for j in jv.jobs_list())
    time.sleep(0.8)
    assert "Hago el acta" in ask("termina la grabación")[1]
    assert espera(lambda: visto.get("ruta") and not os.path.exists(visto["ruta"]))
    assert visto["acta"] and visto["pc"] > 20 * visto["nada"] and visto["mic"] > 20 * visto["nada"]      # se oyen los dos lados
    assert os.listdir(jv.gr128_dir()) == []


def test_si_falla_el_acta_el_audio_se_queda_y_se_reintenta(jv, ask, graba, monkeypatch, avisos):
    monkeypatch.setattr(jv, "media_run", lambda it, with_minutes=True: (_ for _ in ()).throw(ValueError("sin internet")))
    jv.gr128_start()
    time.sleep(0.5)
    jv.gr128_stop()
    assert espera(lambda: any("Guardé el audio" in a for a in avisos))
    assert [f[-4:] for f in os.listdir(jv.gr128_dir())] == [".mp3"]
    hechas = []
    monkeypatch.setattr(jv, "media_run", lambda it, with_minutes=True: hechas.append(it["nombre"]) or "x.docx")
    ask("reintenta la grabación")
    assert espera(lambda: hechas and not os.listdir(jv.gr128_dir()))


def test_parada_de_emergencia_guarda_y_no_envia(jv, graba, monkeypatch):
    monkeypatch.setattr(jv, "media_run", lambda *a, **k: pytest.fail("no debía transcribir"))
    jv.gr128_start()
    time.sleep(0.4)
    jv.gr128_stop(acta=False)
    assert espera(lambda: len(os.listdir(jv.gr128_dir())) == 2) and not jv.gr128["on"]


def test_sin_sonido_del_pc_avisa(jv, graba, monkeypatch, avisos):
    Tono.falla = {"pc"}
    monkeypatch.setattr(threading.Event, "wait", lambda self, t=None, _w=threading.Event.wait: _w(self, min(t, 0.05) if t else t))
    jv.gr128_start()
    assert espera(lambda: any("solo se oye tu micrófono" in a for a in avisos))
    assert jv.gr128["on"]


def test_solo_en_mi_pc_no_usa_la_nube(jv, graba, monkeypatch, tmp_path, avisos):
    p = str(tmp_path / "a.mp3")
    open(p, "wb").write(b"x" * 5000)
    monkeypatch.setattr(jv, "media_chunks", lambda src, tmp: [p])
    monkeypatch.setattr(jv, "_gemini_for_stt", lambda: {"key": "x", "model": "m"})
    monkeypatch.setattr(jv, "_tr_gemini", lambda *a, **k: pytest.fail("salió a internet"))
    monkeypatch.setattr(jv, "_tr_whisper", lambda x: "hola a todos")
    monkeypatch.setattr(jv, "media_minutes", lambda t: pytest.fail("salió a internet"))
    monkeypatch.setattr(jv, "_is_local_ai", lambda c: False)
    q = str(tmp_path / "b.mp3")
    open(q, "wb").write(b"x" * 5000)
    assert jv.gr128_acta(q, True, True)
    assert "Whisper" in avisos[0] and not os.path.exists(q)


def test_grabar_no_se_pide_desde_lejos(jv, graba, ask):
    assert "frente al computador" in ask("graba la reunión", phone=True)[1] and not aprobaciones.pending()


# ============================================================================ HISTORIETAS
GUION = {"titulo": "La pizza", "personajes": [{"nombre": "Luna", "aspecto": "saco verde"}, {"nombre": "Beto", "aspecto": "gorra azul"}],
         "vinetas": [{"escena": f"Luna parte la pizza {i}", "cartela": "", "globos": [{"quien": "Luna", "texto": f"Texto {i}", "piensa": False}]} for i in range(1, 7)],
         "idea": "1/2 = 2/4", "pregunta": "¿Cuántos octavos hay en 3/4?", "respuesta": "6"}


@pytest.mark.parametrize("s,q", [
    ("haz una historieta de 6 viñetas sobre fracciones para 7A", {"tema": "fracciones", "n": 6, "curso": "7A", "blanco": False}),
    ("crea un cómic sobre el ciclo del agua para que lo dibujen los estudiantes", {"tema": "el ciclo del agua", "n": 6, "curso": "", "blanco": True}),
    ("cuéntame una historieta", None), ("busca una historieta de Mafalda", None)])
def test_pedido_de_historieta(s, q):
    assert HI.pedido(s) == q


@pytest.fixture
def dibuja(jv, monkeypatch):
    from PIL import Image
    import io
    pedidos = []

    def una(prov, cfg, prompt, aspect="", src=None):
        pedidos.append(prompt)
        if len(pedidos) > una.tope:
            raise jv.AIError("x", kind="quota", why="sin cupo")
        b = io.BytesIO()
        Image.new("RGB", (64, 64), "#9fd3ff").save(b, "PNG")
        return b.getvalue(), ".png"
    una.tope = 99
    monkeypatch.setattr(jv, "_one_image", una)
    monkeypatch.setattr(jv, "image_backends", lambda allow_cn=True, tema="": ([("gemini", {})], ""))
    monkeypatch.setattr(jv, "ai_chat", lambda m, **k: json.dumps(GUION))
    return pedidos, una


def test_historieta_completa_y_correcciones(jv, ask, dibuja, avisos):
    pedidos, _ = dibuja
    ask("haz una historieta de 6 viñetas sobre fracciones para 7A")
    assert espera(lambda: avisos, 30)
    h = jv.hi128["h"]
    assert len(pedidos) == 6 and all("saco verde" in p and "SIN NINGÚN texto" in p for p in pedidos) and not any("gorra azul" in p for p in pedidos)
    assert "«La pizza», de 6 viñetas" in avisos[0] and "se responde así: 6" in avisos[0] and os.path.exists(jv.hi128["pdf"])
    from pypdf import PdfReader
    assert len(PdfReader(jv.hi128["pdf"]).pages) == 1
    ask("cambia el texto de la viñeta 3: ¿Y si partimos en ocho?")
    assert h["vinetas"][2]["globos"][0]["texto"] == "¿Y si partimos en ocho?" and len(pedidos) == 6      # corregir un texto no gasta otra imagen
    ask("cambia el dibujo de la viñeta 2")
    assert espera(lambda: len(pedidos) == 7 and len(avisos) == 3)
    assert len([f for f in os.listdir(os.path.dirname(jv.hi128["pdf"])) if f.endswith(".pdf")]) == 1


def test_historieta_sin_cupo_queda_para_dibujar(jv, dibuja, avisos):
    dibuja[1].tope = 2
    jv.hi128_make("fracciones", 6)
    assert "Alcancé a dibujar 2" in avisos[0] and os.path.exists(jv.hi128["pdf"])
    dibuja[0].clear()
    jv.hi128_make("fracciones", 6, blanco=True)
    assert not dibuja[0] and "en blanco" in avisos[1]


def test_ocho_vinetas_dos_hojas_y_textos_largos():
    d = json.loads(json.dumps(GUION))
    d["vinetas"] += d["vinetas"][:2]
    for v in d["vinetas"]:
        v["globos"] = [{"quien": "Luna", "texto": "palabra " * 30}, {"quien": "Beto", "texto": "supercalifragilisticoespialidoso" * 3, "piensa": True}]
    h = HI.limpiar(d, 8)
    assert len(HI.paginas(h)) == 2 and len(h["vinetas"][0]["globos"][0]["texto"]) <= 130


# ============================================================================ TRÁMITES
PLAN = {"pasos": ["Copiar la columna"], "programas": ["Excel", "Bloc de notas"], "falta": ""}


@pytest.mark.parametrize("s,ok", [("abre el Excel de notas, copia la columna final y pégala en la planilla", 1), ("trámite en Windows: abre el Bloc de notas y escribe hola", 1),
                                  ("haz el trámite subir la asistencia con curso 8B", 0), ("pasa las notas de 7A a Zeti", 0), ("pasa la columna de sillas a la derecha", 0), ("copia este texto", 0)])
def test_pedido_de_tramite(s, ok):
    assert bool(TR.pedido(s)) == bool(ok)


def test_programas_permitidos():
    assert TR.permitido("EXCEL", "notas.xlsx - Excel", ["Excel"]) and TR.permitido("WINWORD", "Carta", ["Microsoft Word"]) and TR.permitido("notepad", "x", ["Bloc de notas"])
    assert not TR.permitido("chrome", "Excel gratis - Chrome", ["Excel"]) and not TR.permitido("powershell", "Excel", ["Excel", "powershell"]) and not TR.permitido("OUTLOOK", "x", ["Excel"])
    assert TR.plan_limpio({"pasos": ["x"], "programas": ["PowerShell"]}) is None


def _pan(**k):
    els = [{"id": "e1", "nombre": "Guardar", "tipo": "botón", "activo": True, "clave": False}, {"id": "e2", "nombre": "Enviar", "tipo": "botón", "activo": True, "clave": False},
           {"id": "e3", "nombre": "Curso", "tipo": "campo", "activo": True, "clave": False}, {"id": "e4", "nombre": "Contraseña", "tipo": "campo", "activo": True, "clave": True},
           {"id": "e5", "nombre": "Pagar", "tipo": "botón", "activo": True, "clave": False}]
    return {"permitida": True, "elementos": els, "titulo": "x", "otras": [], "copiado": False, **k}


@pytest.mark.parametrize("d,sale", [
    ({"accion": "pulsar", "id": "e1"}, "ok"), ({"accion": "pulsar", "id": "e2"}, "aprobar"), ({"accion": "pulsar", "id": "e5"}, "tuyo"), ({"accion": "pulsar", "id": "e9"}, "no"),
    ({"accion": "escribir", "id": "e3", "valor": "8B"}, "ok"), ({"accion": "escribir", "id": "e3", "valor": "http://malo.com"}, "aprobar"), ({"accion": "escribir", "id": "e4", "valor": "8B"}, "tuyo"),
    ({"accion": "tecla", "valor": "alt+f4"}, "no"), ({"accion": "tecla", "valor": "ctrl+c"}, "ok"), ({"accion": "tecla", "valor": "ctrl+v"}, "no"), ({"accion": "tecla", "valor": "enter"}, "aprobar"),
    ({"accion": "abrir", "valor": "Excel"}, "ok"), ({"accion": "abrir", "valor": "cmd"}, "aprobar"), ({"accion": "excel_escribir", "celda": "B5", "valor": "8B"}, "ok"),
    ({"accion": "excel_escribir", "celda": "B5", "valor": "=HYPERLINK(1)"}, "aprobar"), ({"accion": "excel_copiar", "de": {"columna": "A"}}, "no"), ({"accion": "borrar"}, "no"), ({}, "no")])
def test_reglas_del_tramite(d, sale):
    assert TR.revisar(d, _pan(), "escribe el curso 8B", PLAN)[0] == sale


def test_ventana_ajena_no_se_toca():
    for d in ({"accion": "pulsar", "id": "e1"}, {"accion": "tecla", "valor": "abajo"}):
        assert TR.revisar(d, _pan(permitida=False), "x", PLAN)[0] == "no"


NOTAS = [["Colegio X", None, None], ["Nombre", "Código", "Final"], ["Juan Pérez", 1.0, 4.5], ["Ana Ruiz", 2.0, 3.2], ["Luis Gil", 3.0, 2.0], ["Eva Paz", 4.0, 5.0], ["Leo Sol", 5.0, 3.0], ["Leo Sol", 6.0, 1.0]]
PLANILLA = [["No.", "Estudiante", "Definitiva"], [1, "Ruiz Ana", None], [2, "Pérez Juan", 1.0], [3, "Luis Gil", None], [4, "Leo Sol", None]]


def test_cruzar_por_nombre_y_no_por_orden():
    r = TR.cruzar(NOTAS, PLANILLA, "final", "definitiva", "nombre", "estudiante")
    assert sorted(r["celdas"]) == [(1, 2, 3.2), (2, 2, 4.5), (3, 2, 2.0)] and r["pisa"] == 1 and r["faltan"] == ["Eva Paz"] and r["repetidas"] == ["Leo Sol"]
    with pytest.raises(ValueError):
        TR.cruzar(NOTAS, PLANILLA, "no existe", "definitiva")


def test_la_ia_no_ve_nombres_ni_notas():
    s = TR.describir(NOTAS)
    assert "«Nombre» (6 textos)" in s and "«Final» (6 números)" in s and "Juan" not in s and "4.5" not in s


class XL:
    def __init__(self):
        self.h, self.hecho = {"notas.xlsx": [list(f) for f in NOTAS], "planilla.xlsx": [list(f) for f in PLANILLA]}, []

    def libros(self):
        return list(self.h)

    def leer(self, libro="", hoja=""):
        k = next((x for x in self.h if TR.norm(libro) in TR.norm(x)), "notas.xlsx")
        return {"libro": k, "hoja": "Hoja1", "hojas": ["Hoja1"], "filas": self.h[k]}

    def escribir(self, libro, hoja, celdas):
        self.hecho.append((libro, celdas))
        return ""


class Vent:
    """Un Windows de mentira."""
    def __init__(self):
        self.exe_, self.t, self.hechos = "EXCEL", "notas.xlsx - Excel", []

    def ventana(self, nombre=""):
        return 7, self.t

    def titulo(self, h):
        return self.t

    def abiertas(self):
        return [self.t, "Banco - contraseñas"]

    def exe(self, h):
        return self.exe_

    def protegida(self, h):
        return ""

    def escanear(self, h, tipos, *a):
        return [{"nombre": "Enviar", "tipo": "botón", "x": 1, "y": 1, "activo": True, "clave": False}]

    def huella(self, h):
        return len(self.hechos)

    def pulsar(self, h, e):
        self.hechos.append(e["nombre"])


@pytest.fixture
def tramite(jv, monkeypatch):
    v, x, guion, vistos = Vent(), XL(), [], []
    monkeypatch.setitem(jv.mn124, "backend", v)
    monkeypatch.setitem(jv.tw128, "excel", x)
    monkeypatch.setitem(jv.tw128, "abrir", lambda n, p: f"abrí {n}")
    monkeypatch.setitem(jv.tw128, "on", False)

    def ia(m, **k):
        vistos.append(m[0]["content"])
        return json.dumps(PLAN if "Haz un plan corto" in vistos[-1] else guion.pop(0))
    monkeypatch.setattr(jv, "ai_chat", ia)
    v.xl, v.guion, v.vistos = x, guion, vistos
    return v


COPIA = {"accion": "excel_copiar", "de": {"libro": "notas", "columna": "Final", "clave": "Nombre"}, "a": {"libro": "planilla", "columna": "Definitiva", "clave": "Estudiante"}}


def test_tramite_completo(jv, ask, tramite, avisos):
    tramite.guion += [{"accion": "excel_ver", "libro": "notas"}, COPIA, {"accion": "final", "respuesta": "Copié las definitivas."}]
    ask("abre el Excel de notas, copia la columna final y pégala en la planilla")
    assert espera(lambda: aprobaciones.pending())
    time.sleep(0.1)
    p = aprobaciones.pending()[0]
    assert "Copiar la columna" in p["detalle"] and "Excel, Bloc de notas" in p["detalle"] and not tramite.xl.hecho      # nada antes del «sí»
    si(jv)
    assert espera(lambda: any("cambiar 1 datos" in x["titulo"] for x in aprobaciones.pending()))      # iba a pisar una nota: pregunta otra vez
    si(jv)
    assert espera(lambda: avisos)
    assert tramite.xl.hecho[0][0] == "planilla.xlsx" and len(tramite.xl.hecho[0][1]) == 3
    assert "No guardé los libros" in avisos[0] and "Eva Paz" in avisos[0] and "Leo Sol" in avisos[0]
    todo = "\n".join(tramite.vistos)
    assert "Juan" not in todo and "Eva" not in todo and "Banco" not in todo and not jv.tw128["on"]      # la IA no vio nombres ni ventanas privadas


def test_tramite_sin_permiso_para(jv, tramite, avisos):
    tramite.guion += [{"accion": "pulsar", "id": "e1"}]
    th = threading.Thread(target=jv.tw128_run, args=("manda el correo", PLAN))
    th.start()
    assert espera(lambda: aprobaciones.pending())
    jv.resolve_approval(aprobaciones.pending()[0]["id"], False)
    th.join(5)
    assert not tramite.hechos and "No tuve tu permiso para pulsar «Enviar»" in avisos[0]


def test_tramite_en_otra_ventana_no_lee(jv, tramite, monkeypatch):
    tramite.exe_, tramite.t = "chrome", "Notas de Juan Pérez - Chrome"
    monkeypatch.setitem(jv.tw128, "plan", PLAN)
    monkeypatch.setitem(jv.tw128, "h", 0)
    p = jv.tw128_pantalla()
    assert not p["permitida"] and p["elementos"] == [] and "Juan" not in p["titulo"]


def test_parar_el_tramite(jv, ask, tramite, avisos):
    tramite.guion += [{"accion": "pulsar", "id": "e1"}] * 3
    th = threading.Thread(target=jv.tw128_run, args=("manda el correo", PLAN))
    th.start()
    assert espera(lambda: aprobaciones.pending())
    ask("para el trámite")
    th.join(5)
    assert not th.is_alive() and not tramite.hechos and not jv.tw128["on"]


def test_tramite_no_desde_lejos(jv, ask, tramite):
    assert "frente al computador" in ask("trámite en Windows: abre el Bloc de notas y escribe hola", phone=True)[1]


@pytest.mark.skipif(sys.platform != "win32", reason="solo Windows")
def test_excel_de_verdad(jv, tmp_path, monkeypatch):
    wc = pytest.importorskip("win32com.client")
    try:
        app = wc.DispatchEx("Excel.Application")
    except Exception:
        pytest.skip("sin Excel")
    try:
        app.Visible = True
        wb = app.Workbooks.Add()
        for i, f in enumerate(PLANILLA):
            for j, v in enumerate(f):
                wb.ActiveSheet.Cells(i + 1, j + 1).Value = v
        x = jv.Excel128()
        monkeypatch.setattr(x, "_app", lambda: app)
        assert x.leer()["filas"][2][1] == "Pérez Juan"
        x.escribir("", "", [(1, 2, 4.5)])
        assert x.leer()["filas"][1][2] == 4.5
    finally:
        app.DisplayAlerts = False
        app.Quit()


@pytest.mark.skipif(sys.platform != "win32", reason="solo Windows")
def test_soundcard_carga(jv):
    """La librería que graba el sonido del PC está y ve los dispositivos (en el servidor puede no haber ninguno)."""
    import soundcard as sc
    assert isinstance(sc.all_microphones(include_loopback=True), list)


# ============================================================================ GRABACIONES DEL CELULAR
def test_grabacion_del_celular_por_partes(jv, monkeypatch, avisos):
    import nucleo.grabacel128 as G
    monkeypatch.setitem(jv.gc128, "items", None)
    raw, visto = os.urandom(5000), {}

    def run(it, with_minutes=True):
        with open(it["ruta"], "rb") as f:
            visto.update(datos=f.read(), nombre=it["nombre"], acta=with_minutes)
        jv.tr_last.update(notes="RESUMEN\nTodo bien", text="hola")
        return "/x/acta.docx"
    monkeypatch.setattr(jv, "media_run", run)

    def pasa(ruta, b):                                  # por el sobre cifrado de verdad
        s = jv.sobre_cerrar({"ruta": ruta, "cuerpo": b, "id": os.urandom(8).hex(), "t": time.time()})
        r = jv.mobile_app.test_client().post("/api/sobre", json=s)
        assert r.status_code == 200, r.status_code
        return jv.sobre_abrir(r.get_json())
    monkeypatch.setitem(jv.settings, "mobile_token", "token-de-prueba")

    def parte(desde, hasta):
        return pasa("/api/grabacion", {"id": "g1", "nombre": "Clase 7A: ondas", "modo": "acta", "total": 5000, "desde": desde, "datos": base64.b64encode(raw[desde:hasta]).decode()})
    assert pasa("/api/grabacion", {"id": "g1", "accion": "estado"}) == {"ok": True, "estado": "nueva", "bytes": 0}
    assert parte(0, 2000)["bytes"] == 2000
    assert parte(0, 2000)["bytes"] == 2000               # repetida: no se duplica
    assert parte(3000, 5000)["bytes"] == 2000             # salteada: dice por dónde va
    assert parte(2000, 5000)["estado"] == "procesando"
    assert espera(lambda: pasa("/api/grabacion", {"id": "g1", "accion": "estado"})["estado"] == "lista")
    e = pasa("/api/grabacion", {"id": "g1", "accion": "estado"})
    assert visto["datos"] == raw and visto["acta"] and ":" not in visto["nombre"] and e["texto"].startswith("RESUMEN") and e["archivo"] == "acta.docx"
    assert espera(lambda: not os.path.exists(G._gc_file128("g1")))
    monkeypatch.setattr(os.path, "exists", lambda p, real=os.path.exists: True if str(p).endswith("celular-g1.m4a") else real(p))     # la borran justo mientras el celular pregunta
    assert pasa("/api/grabacion", {"id": "g1", "accion": "estado"})["estado"] == "lista"
    assert not pasa("/api/grabacion", {"id": "../../x", "total": 10**10, "desde": 0})["ok"]


def test_todo_lo_nuevo_esta_en_la_guia(jv):
    assert sum("(12.128)" in n for n, _ in jv.CAPABILITIES) == 4
    assert re.search(r"soundcard", open(os.path.join(os.path.dirname(jv.__file__), "requirements.txt"), encoding="utf-8").read())
