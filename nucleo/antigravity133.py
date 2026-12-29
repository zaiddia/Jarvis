"""12.133: «crea una página interactiva de fracciones con Antigravity»: Jarvis le pasa el trabajo al Antigravity de Google que tienes instalado.

Cada trabajo va en su carpeta (Documentos › Jarvis › Antigravity). «Antigravity, ponle más colores» sigue el último. «¿Está listo Antigravity?»,
«¿cuánto me queda de Antigravity?» y «para Antigravity» lo manejan. Si va algo tuyo (archivos o nombres de estudiantes), pregunta antes.
La lógica está en antigravity.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import json
import os
import shutil
import subprocess
import threading
import time

import adjuntos
import antigravity as GR
import bitacora
import ordenar as OR
from nucleo import J

gy133 = {"on": False, "stop": False, "proc": None, "pedido": "", "paso": "", "t": 0.0, "exe": None}
_gy_lock133 = threading.Lock()
FALTA133 = ("Antigravity no está instalado en este equipo. Abre PowerShell y escribe: winget install Google.AntigravityCLI. "
            "Después, en una ventana nueva, escribe agy y entra con tu cuenta de Google.")


def gy133_exe():
    return gy133["exe"] or GR.buscar_exe(shutil.which)


def gy133_corto(args, seg=25):
    """Una consulta rápida (versión, sesión, cupo). → (código, texto)"""
    try:
        r = subprocess.run(args, capture_output=True, timeout=seg, stdin=subprocess.DEVNULL, env=GR.entorno(os.environ), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return r.returncode, (r.stdout or r.stderr or b"").decode("utf-8", "replace")
    except (OSError, subprocess.TimeoutExpired) as e:
        return -1, str(e)


def gy133_jobs():
    return [{"t": f"Antigravity: {gy133['pedido'][:60]}", "s": int(time.time() - gy133["t"]), "parar": "Parar", "ev": "antigravity_parar", "paso": gy133["paso"]}] if gy133["on"] else []


def gy133_mata(p):
    try:
        import psutil
        hijos = psutil.Process(p.pid).children(recursive=True)
    except Exception:                                   # noqa: BLE001
        hijos = []
    for x in [p, *hijos]:
        try:
            x.kill()
        except Exception:                               # noqa: BLE001  (ya había terminado)
            pass


def gy133_stop():
    if not gy133["on"]:
        return False
    gy133["stop"] = True
    if gy133["proc"]:
        gy133_mata(gy133["proc"])
    return True


@J.socketio.on("antigravity_parar")
def handle_antigravity_parar(data=None):
    return {"ok": gy133_stop()}


def _gy_cfg133():
    return os.path.join(J.CONFIG_DIR, "antigravity.json")


def gy133_ultimo():
    """El último trabajo, para poder seguirlo aunque hayas reiniciado."""
    try:
        with open(_gy_cfg133(), encoding="utf-8") as f:
            d = json.load(f)
        return d if os.path.isdir(d["carpeta"]) and d.get("conv") else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def gy133_ve(m, paso):
    """Lo nuevo que dijo Antigravity, a la pantalla."""
    gy133["paso"] = m.paso
    paso(m.paso)
    J._emit_jobs()


def _gy_suelto133(exe, ver, carpeta, txt, conv, paso):
    """Un trabajo en su propio proceso. → (lo que dijo, código, errores, permisos abiertos)"""
    p = gy133["proc"] = subprocess.Popen(GR.comando(exe, txt, ver, conv), cwd=carpeta, env=GR.entorno(os.environ), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    m, err, abierto = GR.Marcha(), [], []

    def lee():
        for raw in p.stdout:
            if m.linea(raw.decode("utf-8", "replace")) and not abierto:
                if m.permiso in GR.ABIERTOS:            # algo en sus ajustes le quitó los permisos: así no trabaja con Jarvis
                    abierto.append(1)
                    gy133_mata(p)
                gy133_ve(m, paso)

    def lee_err():
        for raw in p.stderr:
            err.append(raw.decode("utf-8", "replace"))
            del err[:-40]
    hs = [threading.Thread(target=f, daemon=True) for f in (lee, lee_err)]
    [h.start() for h in hs]
    while p.poll() is None:
        if gy133["stop"] or J.alto124["on"] or time.time() - gy133["t"] > GR.MAX_SEG + 60:
            gy133_mata(p)
            break
        time.sleep(0.05)
    [h.join(5) for h in hs]
    return m, p.returncode, err, abierto


def gy133_run(pedido, adj=(), sigue=None, paso=lambda s: None, aparte=""):
    """Hace el trabajo. → {"dicho", "archivos", "carpeta", "negado"}. Lanza ValueError con lo que pasó.
    aparte: una carpeta ya hecha, para encargos de otra función (12.142: los documentales): no cuenta como «el último trabajo»."""
    exe = gy133_exe()
    if not exe:
        raise ValueError(FALTA133)
    if not _gy_lock133.acquire(blocking=False):
        raise ValueError("Antigravity ya está con otro trabajo")
    gy133.update(abrir=False)
    gy133.update(on=True, stop=False, proc=None, pedido=pedido, paso="Abriendo Antigravity", t=time.time())
    J._emit_jobs()
    try:
        ver = GR.version(gy133_corto([exe, "--version"])[1])
        if sigue or aparte:
            carpeta = aparte or sigue["carpeta"]
        else:
            base = os.path.join(J.settings["output_dir"], "Antigravity", datetime.datetime.now().strftime("%Y-%m-%d %H.%M ") + adjuntos.safe_name(pedido)[:45].strip(" ."))
            carpeta, n = base, 1
            while os.path.exists(carpeta):
                n += 1
                carpeta = f"{base} ({n})"
            os.makedirs(carpeta)
        for it in adj:
            shutil.copyfile(it["ruta"], OR.libre(carpeta, adjuntos.safe_name(it["nombre"])))
        antes = {p: os.path.getmtime(p) for p in GR.archivos(carpeta)}
        img = not adj and (GR.es_imagen(pedido) or bool(sigue) and sigue.get("imagen") is True)      # 12.141
        vid = not img and not aparte and (GR.es_video(pedido) or bool(sigue) and GR.es_video(sigue.get("video") or sigue.get("pedido", "")))      # 12.153
        t0 = time.time()
        txt = GR.prompt_imagen(pedido, bool(sigue)) if img else GR.prompt(pedido, [x["nombre"] for x in adj], bool(sigue), vid)
        m, code, err, abierto = J.gy134_turno(exe, ver, carpeta, txt, (sigue or {}).get("conv", ""), paso) or _gy_suelto133(exe, ver, carpeta, txt, (sigue or {}).get("conv", ""), paso)
        if abierto:
            raise ValueError("Tu Antigravity está configurado para hacer todo sin preguntar, y así no lo uso. Ábrelo, escribe /permissions y vuelve a los permisos normales")
        if gy133["stop"] or J.alto124["on"]:
            raise ValueError("Paré Antigravity. Lo que alcanzó a hacer quedó en su carpeta")
        if img:                                         # las deja en su carpeta interna y no puede copiarlas: las traigo yo
            for p, ext in GR.imagenes_de(os.path.expanduser("~"), m.conv, t0)[-6:]:
                shutil.copyfile(p, OR.libre(carpeta, (adjuntos.safe_name(pedido)[:60].strip(" .") or "imagen") + ext))
        elif vid:      # 12.152: también los videos que hizo con su herramienta
            for p, ext in GR.imagenes_de(os.path.expanduser("~"), m.conv, t0, video=True)[-3:]:
                shutil.copyfile(p, OR.libre(carpeta, (adjuntos.safe_name(pedido)[:60].strip(" .") or "video") + ext))
        fs = GR.archivos(carpeta)
        nuevos = [f for f in fs if f not in antes or os.path.getmtime(f) != antes[f]]
        if m.conv and not aparte:
            os.makedirs(J.CONFIG_DIR, exist_ok=True)
            with open(_gy_cfg133(), "w", encoding="utf-8") as f:
                json.dump({"carpeta": carpeta, "conv": m.conv, "pedido": pedido[:200], "imagen": img, "video": (sigue or {}).get("video") or (pedido[:200] if vid else "")}, f, ensure_ascii=False)
        why = GR.falla(m.res, code, " ".join(err))
        if why:
            if not fs:
                try:
                    os.rmdir(carpeta)
                except OSError:
                    pass
            raise ValueError(why[:1].upper() + why[1:])
        dicho = str(m.res.get("response") or "").strip()
        if m.res.get("finished_reason") == "print_timeout":
            dicho = "Se acabó el tiempo y quedó a medias. " + dicho
        if vid:                                         # 12.153: él no genera .mp4: filmo la animación y le pongo voz
            nuevos, dicho = J.fi153_de_antigravity(carpeta, nuevos, dicho, pedido, paso)
        J.generated_files.update(nuevos)
        bitacora.add(f"Antigravity: {pedido[:80]} ({len(nuevos)} archivos)", "archivo")
        if not aparte:
            J.gy134.update(cerca=4, t=time.time())      # lo que sigue puede ser «ahora ponle sonido»
        return {"dicho": dicho, "archivos": nuevos, "carpeta": carpeta, "negado": m.negado, "imagen": img, "pedido": pedido + " " + ((sigue or {}).get("video") or (sigue or {}).get("pedido", ""))}
    finally:
        gy133.update(on=False, proc=None, paso="")
        _gy_lock133.release()
        J._emit_jobs()


def _gy_cuenta_imagen141(r):
    fs = [f for f in r["archivos"] if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))]
    if not fs:
        return ("Antigravity terminó, pero no entregó ninguna imagen" + (f": {r['dicho'][:300].rstrip('.')}" if r["dicho"] else "") + ". Suele ser por el cupo de imágenes de tu cuenta. "
                "Si quieres, la hago con mi propio generador: pídeme lo mismo sin nombrar a Antigravity.")
    J.ar124.update(hits=[fs[-1]], t=time.time())
    abierta = J._open_doc(fs[-1])
    return (f"Listo, Antigravity creó {'la imagen' if len(fs) == 1 else f'{len(fs)} imágenes'}" + (" y te la abrí" if abierta else ". Di «ábrelo» para verla") +
            f". Quedó en Antigravity › {os.path.basename(r['carpeta'])}. Dime qué le cambio, por ejemplo: «ponle más luz».")


def gy133_cuenta(r):
    if r.get("imagen"):
        return _gy_cuenta_imagen141(r)
    vid = GR.es_video(r.get("pedido", ""))
    ab = GR.principal(r["archivos"], vid)
    nom = os.path.basename(r["carpeta"])
    out = r["dicho"][:900] or ("Listo." if r["archivos"] else "Antigravity terminó sin dejar archivos.")
    if r["archivos"]:
        J.show(f"Antigravity dejó {len(r['archivos'])} archivo(s) en:\n{r['carpeta']}\n" + "\n".join("- " + os.path.relpath(f, r["carpeta"]) for f in r["archivos"][:25]), "ANTIGRAVITY")
        out += f" Quedó en Antigravity › {nom}."
    if ab:
        J.ar124.update(hits=[ab], t=time.time())
        if (vid or gy133.get("abrir")) and J._open_doc(ab):      # 12.152: el video se enseña solo, como las imágenes; lo demás, si lo pediste mientras trabajaba
            out += f" Ya te abrí {os.path.basename(ab)}."
        else:
            J.generated_files.add(ab)
            out += f" Di «muéstramelo» para ver {os.path.basename(ab)}."
    if any("command" in x.lower() for x in r["negado"]):
        out += " Quiso ejecutar comandos en tu equipo y se lo negué; si algo no funciona, puede ser por eso."
    return out


def gy133_riesgos(pedido, adj):
    """Lo tuyo que iría a Google con este trabajo. → frase, o "" si nada."""
    x = []
    if adj:
        x.append("estos archivos: " + ", ".join(f"«{a['nombre']}»" for a in adj))
    if J.privacy_names_in(pedido) or any(J.privacy_names_in(adjuntos.text_of(a, 200000)) for a in adj):
        x.append("nombres de tus estudiantes")
    return " y ".join(x)


def antigravity133_voice(text, t, o=None):
    o = o or GR.orden(text)
    if not o or getattr(J._tl, "via", None) in ("enlace", "mcp", "tarea") or getattr(J._tl, "sa132", False):
        return False
    if o[0] == "para":
        J.reply("Paro Antigravity." if gy133_stop() else "Antigravity no está trabajando.", "ANTIGRAVITY")
        return True
    if o[0] == "abre":                                  # 12.135: lo que hizo, no la aplicación de Antigravity
        u = gy133_ultimo()
        ab = GR.principal(GR.archivos(u["carpeta"]), GR.es_video(u.get("pedido", ""))) if u else ""
        if not ab:
            J.reply("No encuentro un trabajo anterior de Antigravity para abrir.", "ANTIGRAVITY")
            return True
        J.gy134.update(cerca=4, t=time.time())
        try:
            os.startfile(ab)                            # noqa: S606 (solo páginas y documentos: GR.SE_ABRE)
        except (OSError, AttributeError):
            J.reply(f"No pude abrirlo. Está en {ab}.", "ANTIGRAVITY")
            return True
        J.reply(f"Te abro {os.path.basename(ab)}, el último trabajo: «{u['pedido'][:60]}».", "ANTIGRAVITY")
        return True
    if o[0] == "estado" and gy133["on"]:
        J.reply(f"Antigravity va así: {gy133['paso'].lower()}.", "ANTIGRAVITY")
        return True
    exe = gy133_exe()
    if not exe:
        J.reply(FALTA133, "ANTIGRAVITY")
        return True
    if o[0] in ("estado", "cupo"):
        def mira():
            if gy133_corto([exe, "login", "--status"])[0] != 0:
                J.notify("Antigravity está instalado, pero no has entrado con tu cuenta. En PowerShell escribe agy y entra con Google.", "ANTIGRAVITY")
                return
            q = GR.cupo(gy133_corto([exe, "usage", "--json"])[1])
            v = ".".join(map(str, GR.version(gy133_corto([exe, "--version"])[1])))
            J.notify((f"Te queda de Antigravity: {q}." if q else "No pude leer el cupo. Míralo en Antigravity con /usage.") if o[0] == "cupo" else f"Antigravity está listo (versión {v}){', con la conexión puesta' if J.gy134['fija'] else ''}." + (f" Te queda: {q}." if q else ""), "ANTIGRAVITY")
        J.reply("Lo reviso.", "ANTIGRAVITY")
        J.start_job("Revisando Antigravity", mira, "antigravity")
        return True
    if gy133["on"]:
        J.reply("Antigravity ya está con un trabajo. Te aviso al terminar; di «para Antigravity» si prefieres este.", "ANTIGRAVITY")
        return True
    pedido, sigue = o[1], None
    adj = adjuntos.recent(1800) if GR.con_archivos(pedido) else []
    if o[0] == "ajusta" and not adj:
        sigue = gy133_ultimo()
        if not sigue:
            J.reply("No tengo un trabajo anterior de Antigravity para cambiar. Dime qué quieres crear.", "ANTIGRAVITY")
            return True

    def work():
        try:
            J.notify(gy133_cuenta(gy133_run(pedido, adj, sigue)), "ANTIGRAVITY")
        except ValueError as e:
            J.notify(f"{str(e).rstrip('.')}.", "ANTIGRAVITY")
        except OSError as e:
            J.notify(f"No pude abrir Antigravity: {e.strerror or e}.", "ANTIGRAVITY")

    def go():
        J.reply("Se lo paso a Antigravity" + (", sobre el último trabajo" if sigue else "") + ". Puede tardar varios minutos; te aviso.", "ANTIGRAVITY")
        if getattr(J._tl, "encargo", None) is not None:
            J.start_job("Antigravity", work, "antigravity")
        else:
            threading.Thread(target=work, daemon=True, name="antigravity").start()
    r = gy133_riesgos(pedido, adj)
    if not r:
        go()
    elif getattr(J._tl, "encargo", None) is not None:
        J.reply(f"No lo hice: con ese trabajo irían a Google {r}, y eso lo apruebas tú. Pídemelo aparte.", "ANTIGRAVITY")
    else:
        J.request_approval("antigravity", f"Enviar a Google (Antigravity) {r}"[:200], pedido[:500], on_ok=go, on_no=lambda: J.reply("Vale, no lo envío.", "ANTIGRAVITY"), ttl=900,
                           say=f"Con este trabajo irían a Google {r}. ¿Lo envío? Di «sí» o «no».")
    return True


__all__ = ["gy133", "gy133_exe", "gy133_corto", "gy133_mata", "gy133_ve", "gy133_jobs", "gy133_stop", "handle_antigravity_parar", "gy133_ultimo", "gy133_run", "gy133_cuenta", "gy133_riesgos", "antigravity133_voice"]
