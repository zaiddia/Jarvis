"""12.132: programas a la medida: «une estos 20 Excel en uno y dime quién bajó de nota».

La IA escribe un programa corto, Jarvis lo revisa y lo corre sobre copias, en un proceso sin internet ni acceso a otras carpetas.
Los resultados quedan en Documentos › Jarvis › Programas; tus originales no cambian. «Muéstrame el programa que hiciste» lo enseña.
La lógica está en programas.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

import adjuntos
import archivosid as AR
import bitacora
import ordenar as OR
import programas as PR
import tramites as TR
from nucleo import J

pr132 = {"ultimo": None, "proc": None, "stop": False}


# ============================================================================ QUÉ ARCHIVOS
def pr132_dir(nombre):
    """La carpeta que nombraste, entre las tuyas (sin recorrer todo el disco)."""
    q, best = PR.norm(nombre), []
    for root in J.ar124_folders():
        base = root.rstrip("\\/").count(os.sep)
        if PR.norm(os.path.basename(root)) == q:
            return root
        t0 = time.time()
        for d, subs, _f in os.walk(root):
            if time.time() - t0 > 3:
                break
            subs[:] = [x for x in subs if x.lower() not in AR.SALTA and not x.startswith(".") and d.count(os.sep) - base < 3]
            best += [(d.count(os.sep), os.path.join(d, x)) for x in subs if PR.norm(x) == q]
    return min(best)[1] if best else ""


def pr132_files(pedido):
    """→ ([rutas con su nombre], de dónde salieron). Lo que subiste al chat, o los archivos sueltos de la carpeta que dijiste."""
    exts, c = PR.extensiones(pedido), PR.carpeta(pedido)
    if c:
        d = (J.or131_folder(c[1]) if c[1] != "documentos" else next((f for f in J.ar124_folders() if PR.norm(os.path.basename(f)) in ("documents", "documentos")), "")) if c[0] == "conocida" else pr132_dir(c[1])
        if not d:
            return [], f"no encuentro la carpeta «{c[1]}»"
        fs = []
        for f in sorted(os.listdir(d), key=lambda x: PR.norm(x)):
            p = os.path.join(d, f)
            if f.lower().endswith(exts) and not f.startswith(("~$", ".")) and os.path.isfile(p):
                fs.append((p, f))
        return fs, f"la carpeta {os.path.basename(d)}"
    its = [x for x in adjuntos.recent(3600, 12) if x["nombre"].lower().endswith(exts)]
    return [(x["ruta"], x["nombre"]) for x in its], "lo que subiste al chat"


def _forma_tabla132(p):
    """Los títulos y la clase de datos de cada hoja (nunca los datos)."""
    if p.lower().endswith(".csv"):
        return TR.describir(PR.leer_csv(p))
    from openpyxl import load_workbook
    wb = load_workbook(p, read_only=True, data_only=True)
    try:
        return "; ".join(f"hoja «{ws.title}»: {TR.describir([list(r) for r in ws.iter_rows(values_only=True, max_row=2000, max_col=60)])}" for ws in wb.worksheets[:6])
    finally:
        wb.close()


def pr132_describe(carpeta):
    """Lo que la IA sabe de los archivos. Los que tienen la misma forma van juntos (20 Excel iguales = una sola línea)."""
    grupos = {}
    for f in sorted(os.listdir(carpeta)):
        p, ext = os.path.join(carpeta, f), os.path.splitext(f)[1].lower()
        try:
            forma = _forma_tabla132(p) if ext in (".xlsx", ".csv") else {".pdf": "PDF", ".docx": "Word", ".pptx": "PowerPoint"}.get(ext, "imagen" if ext in PR.IMG else "texto")
        except Exception:                               # noqa: BLE001  (dañado o con clave)
            forma = "no se pudo abrir (¿dañado o con clave?)"
        grupos.setdefault((ext, forma), []).append(f)
    return "\n".join(f"- {', '.join(fs[:12])}{f' … y {len(fs) - 12} más' if len(fs) > 12 else ''} ({len(fs)}): {k[1]}" for k, fs in grupos.items())


# ============================================================================ CORRERLO APARTE
def pr132_stop():
    pr132["stop"] = True
    p = pr132["proc"]
    if p is not None and p.poll() is None:
        try:
            p.kill()
        except OSError:
            pass
        return True
    return False


def pr132_exec(code, entrada, salida, tmp):
    """→ (lo que imprimió, error)"""
    try:
        PR.revisar(code)
    except ValueError as e:
        return "", f"revisión: {e}"
    job, fin = os.path.join(tmp, "trabajo.json"), os.path.join(tmp, "fin.json")
    if os.path.exists(fin):
        os.remove(fin)
    with open(job, "w", encoding="utf-8") as f:
        json.dump({"codigo": code, "entrada": entrada, "salida": salida, "tmp": tmp}, f)
    cmd = [sys.executable, "--prog132", job] if getattr(sys, "frozen", False) else [sys.executable, "-I", os.path.join(J.APP_DIR, "programas.py"), "--run", job]
    env = {k: v for k, v in os.environ.items() if k.upper() in ("SYSTEMROOT", "WINDIR", "PATH", "HOME", "USERPROFILE", "LANG", "SYSTEMDRIVE")}      # sin claves ni ajustes
    env.update(TMP=tmp, TEMP=tmp, TMPDIR=tmp)
    try:
        import psutil
    except ImportError:
        psutil = None
    p = pr132["proc"] = subprocess.Popen(cmd, cwd=tmp, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    t0, err = time.time(), ""
    while p.poll() is None:
        if pr132["stop"] or J.alto124["on"]:
            err = "lo paraste"
        elif time.time() - t0 > PR.TIMEOUT:
            err = f"tardó más de {PR.TIMEOUT} segundos"
        elif psutil:
            try:
                if psutil.Process(p.pid).memory_info().rss > 1_600_000_000:
                    err = "gastó demasiada memoria"
            except psutil.Error:
                pass
        if err:
            p.kill()
            p.wait()
            break
        time.sleep(0.05)
    pr132["proc"] = None
    if err:
        return "", err
    try:
        with open(fin, encoding="utf-8") as f:
            d = json.load(f)
        return str(d.get("salida") or ""), str(d.get("error") or "")
    except (OSError, ValueError):
        return "", "el programa se cerró sin terminar"


def pr132_job(pedido, archivos, paso=lambda s: None):
    """Escribe el programa, lo corre y guarda lo que salga. → {"salida", "archivos", "codigo", "que"}. Lanza ValueError."""
    archivos = list(archivos)[:PR.MAX_FILES]
    if sum(os.path.getsize(p) for p, _n in archivos) > PR.MAX_IN:
        raise ValueError("son demasiados datos a la vez (máximo 400 MB); házmelo por partes")
    pr132["stop"] = False
    raiz = tempfile.mkdtemp(prefix="jarvis-prog-")
    ent, sal, tmp = (os.path.join(raiz, x) for x in ("entrada", "salida", "tmp"))
    try:
        for d in (ent, sal, tmp):
            os.mkdir(d)
        for p, n in archivos:
            dst = OR.libre(ent, adjuntos.safe_name(n))
            shutil.copy2(p, dst)
        paso("Escribiendo el programa")
        base = PR.prompt(pedido, pr132_describe(ent), J.fm132_ctx(pedido, "archivos"))
        code, que, err = "", "", "no escribió el programa"
        msg = base
        for i in range(3):                              # dos oportunidades de corregirlo
            d = J.ai_chat([{"role": "user", "content": msg}], json_mode=True, max_tokens=3500)
            try:
                code, que = PR.leer_respuesta(J._extract_json(d))
            except Exception:                           # noqa: BLE001
                code = ""
            if code:
                for f in os.listdir(sal):               # lo que dejó el intento anterior no se mezcla
                    os.remove(os.path.join(sal, f))
                paso("Trabajando con tus archivos")
                out, err = pr132_exec(code, ent, sal, tmp)
                if not err and (out.strip() or os.listdir(sal)):
                    break
                err = err or "no imprimió ni guardó nada"
            if pr132["stop"] or J.alto124["on"]:
                raise ValueError("lo paraste")
            J.log_terminal(f"Programa, intento {i + 1}: {err[:120]}", "PROGRAMAS")
            msg = PR.prompt_arreglar(base, code, PR.error_limpio(err))
            paso("Corrigiendo el programa")
        else:
            raise ValueError(f"el programa no salió bien ({err[:160]})")
        rutas = []
        if os.listdir(sal):
            dest = os.path.join(J.settings["output_dir"], "Programas", datetime.datetime.now().strftime("%Y-%m-%d %H.%M ") + adjuntos.safe_name(que or pedido)[:50].strip(" ."))
            n, final = 1, dest
            while os.path.exists(final):
                n += 1
                final = f"{dest} ({n})"
            os.makedirs(final)
            for f in sorted(os.listdir(sal)):
                shutil.move(os.path.join(sal, f), os.path.join(final, f))
                rutas.append(os.path.join(final, f))
            J.generated_files.update(rutas[:200])
            bitacora.add(f"Programa: {que or pedido[:60]} ({len(rutas)} archivos nuevos)", "archivo")
        pr132["ultimo"] = {"codigo": code, "que": que, "t": time.time()}
        return {"salida": out.strip(), "archivos": rutas, "codigo": code, "que": que}
    finally:
        shutil.rmtree(raiz, ignore_errors=True)


def pr132_cuenta(r):
    fs = r["archivos"]
    donde = ""
    if fs:
        carpeta = os.path.basename(os.path.dirname(fs[0]))
        donde = (f" Guardé «{os.path.basename(fs[0])}»" if len(fs) == 1 else f" Guardé {len(fs)} archivos") + f" en Programas › {carpeta}. Tus originales no cambiaron."
    return (r["salida"][:1500] or "Listo.") + donde


def programas132_voice(text, t):
    if PR.quiere_ver(t):
        u = pr132["ultimo"]
        if u:
            J.show(f"{u['que']}:\n```python\n{u['codigo']}\n```", "PROGRAMAS")
        J.reply("Te lo dejé en el chat." if u else "Todavía no he escrito ningún programa para tus archivos.", "PROGRAMAS")
        return True
    if not PR.pide(t) or getattr(J._tl, "via", None) in ("enlace", "mcp", "tarea"):
        return False
    fs, de = pr132_files(text)
    if not fs:
        if not PR.carpeta(text) and not PR._EXPL.match(PR.norm(t)):
            return False                                # sin archivos a la mano puede ser otra cosa: que lo vean las demás funciones
        J.reply(f"No tengo con qué: {de if de.startswith('no encuentro') else 'no hay archivos de ese tipo en ' + de}. Súbelos con el clip o dime en qué carpeta están.", "PROGRAMAS")
        return True
    if J.state.get("ai") != "ok":
        J.reply("Para eso necesito la IA conectada: ella escribe el programa.", "PROGRAMAS")
        return True
    if len(fs) > PR.MAX_FILES:
        J.reply(f"Son {len(fs)} archivos y trabajo hasta con {PR.MAX_FILES} a la vez. Pásalos a una carpeta por partes.", "PROGRAMAS")
        return True
    J.reply(f"Voy con {len(fs)} archivo{'s' if len(fs) != 1 else ''} de {de}. Trabajo sobre copias.", "PROGRAMAS")

    def work():
        try:
            J.notify(pr132_cuenta(pr132_job(text, fs)), "PROGRAMAS")
        except ValueError as e:
            J.notify(f"No pude: {e}.", "PROGRAMAS")
        except J.AIError as e:
            J.notify(J.ai_error_reply(e), "PROGRAMAS")
    J.start_job("Programa para tus archivos", work, "programa")
    return True


__all__ = ["pr132", "pr132_dir", "pr132_files", "pr132_describe", "pr132_stop", "pr132_exec", "pr132_job", "pr132_cuenta", "programas132_voice"]
