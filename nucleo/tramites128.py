"""12.128: trámites completos en Windows: «abre el Excel de notas, copia la columna final y pégala en la planilla».

Jarvis muestra el plan y los programas que va a tocar; con tu «sí» lo hace paso a paso y se ve en el HUD. El permiso es solo para ese
trámite. Lo que envía, borra o no se deshace vuelve a pedir tu «sí»; pagos y claves son tuyos. En Excel junta cada nota con su nombre
y no guarda: revisas y guardas tú. Las reglas están en tramites.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import os
import threading
import time

import archivosid as AR
import confianza
import manos as MN
import skills
import tramites as TR
from nucleo import J
from nucleo import manos124 as MA

tw128 = {"on": False, "pedido": "", "plan": None, "hist": [], "paso": "", "stop": False, "h": 0, "excel": None, "abrir": None, "espera": None, "t": 0.0, "copiado": False, "respaldo": [], "avisos": [], "escribio": False}
MAX_FILAS128, MAX_COLS128 = 3000, 60


class Excel128:
    """Excel de verdad, por su propia puerta (COM). Nunca guarda el libro."""
    def _app(self):
        import pythoncom
        import win32com.client
        pythoncom.CoInitialize()
        try:
            return win32com.client.GetActiveObject("Excel.Application")
        except Exception:                               # noqa: BLE001
            raise RuntimeError("Excel no está abierto")

    def libros(self):
        try:
            return [w.Name for w in self._app().Workbooks]
        except Exception:                               # noqa: BLE001
            return []

    def _hoja(self, libro, hoja):
        app = self._app()
        ws = list(app.Workbooks)
        if not ws:
            raise RuntimeError("no hay ningún libro de Excel abierto")
        if libro:
            c = [w for w in ws if TR.norm(os.path.splitext(w.Name)[0]) == TR.norm(os.path.splitext(libro)[0])] or [w for w in ws if TR.norm(os.path.splitext(libro)[0]) in TR.norm(w.Name)]
            if len(c) != 1:
                raise RuntimeError(f"no veo un solo libro abierto que se llame «{libro}»; abiertos: {', '.join(w.Name for w in ws)}")
            wb = c[0]
        else:
            wb = app.ActiveWorkbook
        if not hoja:
            return wb, wb.ActiveSheet
        c = [s for s in wb.Worksheets if TR.norm(s.Name) == TR.norm(hoja)] or [s for s in wb.Worksheets if TR.norm(hoja) in TR.norm(s.Name)]
        if len(c) != 1:
            raise RuntimeError(f"no veo la hoja «{hoja}»; hay: {', '.join(s.Name for s in wb.Worksheets)}")
        return wb, c[0]

    def leer(self, libro="", hoja=""):
        """→ {"libro", "hoja", "hojas", "filas"}"""
        wb, ws = self._hoja(libro, hoja)
        u = ws.UsedRange
        nf, nc = u.Row + u.Rows.Count - 1, u.Column + u.Columns.Count - 1
        if nf > MAX_FILAS128:
            raise RuntimeError(f"la hoja «{ws.Name}» tiene más de {MAX_FILAS128} filas")
        v = ws.Range(ws.Cells(1, 1), ws.Cells(nf, min(nc, MAX_COLS128))).Value
        filas = [list(f) for f in v] if isinstance(v, tuple) else [[v]]
        return {"libro": wb.Name, "hoja": ws.Name, "hojas": [s.Name for s in wb.Worksheets], "filas": filas}

    def escribir(self, libro, hoja, celdas):
        """celdas: [(fila, columna, valor)] desde 0. → la copia de respaldo, si el libro se guarda solo en la nube."""
        wb, ws = self._hoja(libro, hoja)
        if wb.ReadOnly or ws.ProtectContents:
            raise RuntimeError(f"«{ws.Name}» está protegida o abierta solo para leer")
        copia = ""
        try:
            solo = bool(wb.AutoSaveOn)
        except Exception:                               # noqa: BLE001  (Excel anteriores no lo tienen)
            solo = False
        if solo:                                        # autoguardado: lo escrito quedaría sin vuelta atrás
            d = os.path.join(J.settings["output_dir"], "Respaldos de trámites")
            os.makedirs(d, exist_ok=True)
            copia = os.path.join(d, time.strftime("%Y-%m-%d %H.%M.%S ") + wb.Name)
            wb.SaveCopyAs(copia)
        for f, c, v in celdas:
            ws.Cells(f + 1, c + 1).Value = v
        return copia


def _xl128():
    if tw128["excel"] is None:
        tw128["excel"] = Excel128()
    return tw128["excel"]


def tw128_jobs():
    return [{"t": f"Trámite: {tw128['pedido'][:50]}", "s": int(time.time() - tw128["t"]), "paso": tw128["paso"]}] if tw128["on"] else []


def _paso128(txt):
    tw128["paso"] = txt[:80]
    J._emit_jobs()


def tw128_stop():
    if not tw128["on"]:
        return False
    tw128["stop"] = True
    e = tw128["espera"]
    if e:
        e[1].set()
    return True


def _ask128(motivo):
    """Pide permiso en medio del trámite y espera la respuesta. → True/False"""
    r = [False, threading.Event()]
    tw128["espera"] = r

    def di(v):
        r[0] = v
        r[1].set()
    _paso128("Espera tu permiso")
    J.request_approval("tramite", f"En el trámite: {motivo}"[:180], "Puede llegar a otras personas, no poderse deshacer o usar un dato que no diste.", on_ok=lambda: di(True), on_no=lambda: di(False), ttl=300)
    r[1].wait(300)
    tw128["espera"] = None
    return r[0] and not tw128["stop"]


def tw128_pantalla():
    """La ventana en la que va el trámite, con sus botones y campos. De una ventana que no aprobaste no se lee nada."""
    b = MA._back124()

    def go():
        h, title = (tw128["h"], "") if tw128["h"] else b.ventana()
        if tw128["h"]:
            title = b.titulo(h)
            if not title:
                tw128["h"] = 0
                h, title = b.ventana()
        otras = [w for w in b.abiertas() if w != title]
        ok = bool(h) and TR.permitido(b.exe(h), title, tw128["plan"]["programas"]) and not J.SENSITIVE_TITLES.search(title) and not b.protegida(h)
        els = b.escanear(h, MA.Uia124.BOTONES + MA.Uia124.CAMPOS, 700, 3.0) if ok else []
        for i, e in enumerate(els):
            e["id"] = f"e{i + 1}"
        return {"h": h, "titulo": title if ok else ("(otra ventana, que no está en el plan)" if h else ""), "permitida": ok, "elementos": els, "otras": [w[:80] for w in otras if not J.SENSITIVE_TITLES.search(w)][:12],
                "copiado": tw128["copiado"], "ver": tw128.get("ver", "")}
    return MA._run124(go)


def _abrir128(v):
    prog = any(TR.norm(v) == TR.norm(p) or TR.norm(p) == TR.norm(v).replace("microsoft ", "") for p in tw128["plan"]["programas"])
    if tw128["abrir"]:
        r = tw128["abrir"](v, prog)
    elif prog:
        r = skills.open_app(v)
    else:
        hits = AR.buscar(v, J.ar124_folders())
        if not hits:
            raise RuntimeError(f"no encontré ningún archivo que se llame «{v}»")
        p = hits[0]["path"]
        if os.path.splitext(p)[1].lower() not in (".xlsx", ".xls", ".xlsm", ".csv", ".docx", ".doc", ".pptx", ".ppt", ".pdf", ".txt", ".odt", ".ods", ".png", ".jpg", ".jpeg"):
            raise RuntimeError(f"«{os.path.basename(p)}» no es un documento")
        os.startfile(p)
        r = f"abrí «{os.path.basename(p)}»" + (f" (también había: {', '.join(os.path.basename(x['path']) for x in hits[1:3])})" if len(hits) > 1 else "")
    tw128["h"] = 0
    time.sleep(0 if tw128["abrir"] else 4)
    return str(r)


def _copiar128(d):
    x, de, a = _xl128(), d["de"], d["a"]
    o, q = x.leer(str(de.get("libro") or ""), str(de.get("hoja") or "")), x.leer(str(a.get("libro") or ""), str(a.get("hoja") or ""))
    r = TR.cruzar(o["filas"], q["filas"], de["columna"], a["columna"], de.get("clave"), a.get("clave"))
    donde = f"la hoja «{q['hoja']}» de «{q['libro']}»"
    if not r["celdas"]:
        return f"no había nada nuevo que copiar en {donde}" + (f"; {len(r['faltan'])} no aparecen allá" if r["faltan"] else "")
    if r["pisa"] and not _ask128(f"cambiar {r['pisa']} datos que ya estaban en {donde}"):
        raise PermissionError(f"no cambié los {r['pisa']} datos que ya estaban en {donde}")
    copia = x.escribir(q["libro"], q["hoja"], r["celdas"])
    if copia:
        tw128["respaldo"].append(copia)
    msg = f"copié {len(r['celdas'])} datos a {donde}"
    if de.get("clave") and a.get("clave"):
        msg += ", cada uno en la fila de su nombre"
        aviso = ([f"no encontré en el destino a {', '.join(r['faltan'][:6])}" + (f" y {len(r['faltan']) - 6} más" if len(r["faltan"]) > 6 else "")] if r["faltan"] else []) + \
                ([f"salté por estar repetidos a {', '.join(sorted(set(r['repetidas']))[:6])}"] if r["repetidas"] else [])
        tw128["avisos"] += aviso
        msg += f"; {len(r['faltan'])} no aparecen en el destino" if r["faltan"] else ""
    else:
        tw128["avisos"].append("copié la columna en el mismo orden, sin comparar nombres: revisa que las dos listas estén iguales")
    tw128["escribio"] = True
    return msg


def tw128_act(d, e, pan):
    """Hace la acción ya revisada. → lo que pasó."""
    a, b, v = d["accion"], MA._back124(), str(d.get("valor") or "")
    if a == "abrir":
        return _abrir128(v)
    if a == "ventana":
        h, title = MA._run124(lambda: b.ventana(v))
        if not h:
            return f"no hay una ventana abierta que se llame «{v}»"
        tw128["h"] = h
        return f"pasé a «{title}»" if TR.permitido(MA._run124(lambda: b.exe(h)), title, tw128["plan"]["programas"]) else "esa ventana no es de los programas aprobados"
    if a == "excel_ver":
        r = _xl128().leer(str(d.get("libro") or ""), str(d.get("hoja") or ""))
        return f"«{r['libro']}», hoja «{r['hoja']}» (hojas: {', '.join(r['hojas'][:12])}): {TR.describir(r['filas'])}. Libros abiertos: {', '.join(_xl128().libros())}"
    if a == "excel_copiar":
        return _copiar128(d)
    if a == "excel_escribir":
        r = _xl128().leer(str(d.get("libro") or ""), str(d.get("hoja") or ""))
        cel = str(d["celda"]).replace("$", "").upper()
        col = "".join(c for c in cel if c.isalpha())
        f, c = int(cel[len(col):]) - 1, TR.numero(col) - 1
        old = r["filas"][f][c] if f < len(r["filas"]) and c < len(r["filas"][f]) else None
        if not TR.vacio(old) and not _ask128(f"cambiar lo que había en la celda {cel} de «{r['libro']}»"):
            raise PermissionError(f"no cambié la celda {cel}")
        n = v.replace(",", ".")
        copia = _xl128().escribir(r["libro"], r["hoja"], [(f, c, float(n) if n.replace(".", "", 1).lstrip("-").isdigit() else ("'" + v if v[:1] in "=+-@" else v))])
        tw128["respaldo"] += [copia] if copia else []
        tw128["escribio"] = True
        return f"escribí «{v[:60]}» en la celda {cel}"
    h = pan["h"]
    if a == "tecla":
        k = v.lower().replace(" ", "")
        MA._run124(lambda: b.tecla(h, TR.TECLAS[k]))
        tw128["copiado"] = tw128["copiado"] or k == "ctrl+c"
        return f"pulsé {v}"
    if a == "escribir":
        now = MA._run124(lambda: b.escribir(h, e, v))
        return f"escribí «{v[:60]}» en «{e['nombre']}»" + ("" if MN.norm(v) in MN.norm(now) else ", pero no pude comprobar cómo quedó")
    antes = MA._run124(lambda: b.huella(h))
    MA._run124(lambda: b.pulsar(h, e))
    time.sleep(0.6)
    return f"pulsé «{e['nombre']}»" + ("" if MA._run124(lambda: b.huella(h)) != antes else ", pero no veo que haya cambiado nada")


def _fin128(msg):
    av = list(dict.fromkeys(tw128["avisos"]))
    if tw128["escribio"]:
        msg = msg.rstrip(". ") + ". No guardé los libros: revísalos y guarda tú."
        if tw128["respaldo"]:
            msg += " Ese libro se guarda solo, así que dejé una copia de como estaba en «Respaldos de trámites»."
    if av:
        msg += " Ojo: " + "; ".join(av) + "."
    tw128.update(on=False, paso="", h=0)
    J._emit_jobs()
    J.notify(msg, "TRÁMITE")


def _receta129(pasos, pan):
    """12.129: el próximo paso ya aprendido, con el botón de esta ventana. → acción o None si no cuadra."""
    d = pasos[0]
    if d["accion"] in ("pulsar", "escribir"):
        c = [e for e in pan["elementos"] if e["nombre"] == d.get("_nombre") and e["tipo"] == d.get("_tipo")]
        return dict(d, id=c[0]["id"]) if len(c) == 1 else None
    return dict(d)


def tw128_run(pedido, plan, receta=None):
    tw128.update(on=True, pedido=pedido, plan=plan, hist=[], stop=False, h=0, t=time.time(), copiado=False, respaldo=[], avisos=[], escribio=False)
    malas, hechas, receta, cola = 0, [], list(receta or []), []
    tw128["ver"] = ""
    aprendido = bool(receta)
    try:
        for _ in range(TR.MAX_PASOS):
            if tw128["stop"] or J.alto124["on"]:
                return _fin128("Paré el trámite. Alcancé a: " + ("; ".join(tw128["hist"][-4:]) or "nada"))
            if time.time() - tw128["t"] > TR.MAX_SEG:
                return _fin128("Paré el trámite porque ya llevaba diez minutos. Alcancé a: " + "; ".join(tw128["hist"][-4:]))
            pan = tw128_pantalla()
            r129 = None
            if receta:                                  # 12.129: un trámite aprendido: sin preguntarle a la IA
                r129 = _receta129(receta, pan)
                if r129 is None:
                    J.log_terminal("La ventana cambió desde la última vez; sigo con la IA.", "TRÁMITE")
                    receta, aprendido = [], False
            elif aprendido:
                return _fin128("Listo, repetí el trámite igual que la última vez.")
            seguida = False
            if r129 is None and cola:                   # 12.132: la siguiente de las que la IA pidió juntas, si la ventana sigue siendo la misma
                x = cola.pop(0)
                if x["_titulo"].strip("* ") == pan["titulo"].strip("* ") or str(x.get("accion", "")).startswith("excel") or x.get("accion") in ("final", "preguntar"):
                    r129 = _receta129([x], pan) if x.get("accion") else None
                seguida = r129 is not None
                cola = cola if seguida else []
            try:
                d = r129 if r129 is not None else J._extract_json(J.ai_chat([{"role": "user", "content": TR.paso_prompt(pedido, plan, tw128["hist"], pan, confianza.wrap)}], json_mode=True, max_tokens=900))
            except J.AIError:
                raise
            except Exception:                           # noqa: BLE001  (no era JSON)
                d = {}
            if r129 is None:
                d, *cola = TR.varias(d, pan)
            if tw128["stop"]:
                continue
            ver, e, why = TR.revisar(d if isinstance(d, dict) else {}, pan, pedido, plan)
            if ver == "fin":
                if not malas:
                    J.ap129_save(pedido, plan, hechas)
                return _fin128(why or "Trámite terminado.")
            if ver == "preguntar":
                return _fin128((why or "Me falta un dato.") + " Pídemelo otra vez con ese dato.")
            if ver == "tuyo":
                return _fin128(f"Hasta aquí llego yo: {why}")
            if ver not in ("no", "aprobar") and str(d.get("accion")) not in ("ver", "ventana", "abrir", "excel_ver") and MA._run124(
                    lambda pan=pan, d=d: J.pa158_de("excel") == "pregunta" if str(d.get("accion")).startswith("excel") else bool(pan["h"]) and J.pa158_pregunta(pan["h"], pan["titulo"])):
                ver, why = "aprobar", str(d.get("por") or d.get("accion"))[:120]      # 12.158: programa en el que pediste aprobar cada clic
            if ver == "aprobar" and not _ask128(why):
                return _fin128(f"No tuve tu permiso para {why}, así que paré ahí")
            if ver == "no":
                r, malas, cola = f"no se pudo: {why}", malas + 1, []
            elif d["accion"] == "ver":
                tw128["ver"], r = str(d["valor"])[:60], f"busqué «{str(d['valor'])[:60]}» entre los botones: míralo en ELEMENTOS"
            else:
                _paso128(str(d.get("por") or d["accion"]))
                try:
                    r = tw128_act(d, e, pan)
                except PermissionError as x:
                    return _fin128(str(x)[:1].upper() + str(x)[1:])
                except Exception as x:                  # noqa: BLE001
                    r, malas, cola = f"falló: {str(x)[:160]}", malas + 1, []
                else:
                    hechas.append({**{k: d[k] for k in ("accion", "valor", "de", "a", "libro", "hoja", "celda", "por") if d.get(k)}, **({"_nombre": e["nombre"], "_tipo": e["tipo"]} if e else {})})
            if r129 is not None and not seguida:
                receta.pop(0)
                if ver == "no" or r.startswith("falló"):
                    receta, aprendido = [], False       # algo cambió: de aquí en adelante, con la IA
            tw128["hist"].append(r[:900])
            J.log_terminal(r[:200], "TRÁMITE")
            if malas >= 4:
                return _fin128(f"No pude terminar el trámite: {r}. Alcancé a: " + ("; ".join(h[:100] for h in tw128["hist"][:-1] if not h.startswith(("no se pudo", "falló")))[-300:] or "nada"))
        _fin128("Paré el trámite porque iba en 30 pasos. Alcancé a: " + "; ".join(h[:100] for h in tw128["hist"][-4:]))
    except Exception as e:                              # noqa: BLE001
        J.note_error("TRÁMITE", e)
        _fin128(f"El trámite se detuvo: {getattr(e, 'why', '') or e}")
    finally:
        tw128.update(on=False, h=0)
        J._emit_jobs()


def tw128_plan(pedido):
    b = MA._back124()
    try:
        ab = MA._run124(lambda: [w[:80] for w in b.abiertas() if not J.SENSITIVE_TITLES.search(w)][:12])
        raw = J.ai_chat([{"role": "user", "content": TR.plan_prompt(pedido, ab, _xl128().libros())}], json_mode=True, max_tokens=700)
        p = TR.plan_limpio(J._extract_json(raw))
    except J.AIError as e:
        J.notify(f"No pude preparar el trámite: {e.why or e}.", "TRÁMITE")
        return
    except Exception:                                   # noqa: BLE001
        p = None
    if not p:
        J.notify("No supe cómo hacer ese trámite con tus programas. Dímelo con los pasos: «abre…, copia…, pega…».", "TRÁMITE")
        return
    if p["falta"]:
        J.notify(f"Para el trámite me falta un dato: {p['falta'].rstrip('.')}. Pídemelo otra vez con eso.", "TRÁMITE")
        return
    pasos = "; ".join(f"{i + 1}, {x.rstrip('.')}" for i, x in enumerate(p["pasos"]))

    def ok():
        if tw128["on"]:
            J.reply("Ya estoy haciendo otro trámite. Espera a que termine.", "TRÁMITE")
            return
        J.reply("Voy. Mientras tanto no muevas esas ventanas; para detenerme di «para el trámite».", "TRÁMITE")
        threading.Thread(target=tw128_run, args=(pedido, p), daemon=True, name="tramite").start()
    J.request_approval("tramite", f"Trámite: {pedido[:120]}", f"Pasos: {pasos}. Programas que voy a usar: {', '.join(p['programas'])}. El permiso es solo para este trámite.", on_ok=ok,
                       on_no=lambda: J.reply("Vale, no lo hago.", "TRÁMITE"), ttl=600, say=f"Este es el plan: {pasos}. Voy a usar {', '.join(p['programas'])}. ¿Lo hago? Di «sí» o «no».")


def tramites128_voice(text, t):
    if TR.es_para(t) and tw128["on"]:
        tw128_stop()
        J.reply("Paro el trámite.", "TRÁMITE")
        return True
    p = TR.pedido(text)
    if not p:
        return False
    if getattr(J._tl, "remote", False) or getattr(J._tl, "via", None) or getattr(J._tl, "encargo", None) is not None:
        J.reply("Los trámites en Windows solo los hago si estás frente al computador.", "TRÁMITE")
        return True
    if tw128["on"]:
        J.reply("Ya estoy haciendo un trámite. Di «para el trámite» si quieres otro.", "TRÁMITE")
        return True
    if MA.mn124["backend"] is None:
        if not J.IS_WIN:
            J.reply("Manejar otros programas solo funciona en Windows.", "TRÁMITE")
            return True
        try:
            __import__("uiautomation")
        except Exception:                               # noqa: BLE001
            J.reply("Falta un componente (uiautomation): ejecuta instalar.bat o reinstala la última versión.", "TRÁMITE")
            return True
    J.reply("Preparo el plan y te lo muestro antes de tocar nada.", "TRÁMITE")
    J.start_job("Planeando el trámite", lambda: tw128_plan(p), "tramite")
    return True


__all__ = ["tw128", "Excel128", "tw128_jobs", "tw128_stop", "tw128_pantalla", "tw128_act", "tw128_run", "tw128_plan", "tramites128_voice"]
