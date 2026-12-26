"""12.131: «ordena mis descargas»: propone carpetas por curso, materia y tipo, y mueve los archivos solo con tu «sí».

No borra nada: los repetidos exactos van a una carpeta aparte. «Deshaz» o «devuelve los archivos» los regresa, aunque hayas reiniciado.
La lógica está en ordenar.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import hashlib
import os
import shutil
import threading
import time

import aula
import bitacora
import datos
import ordenar as OR
from nucleo import J

or131 = {"base": None}
_or_lock131 = threading.Lock()


def or131_folder(cual):
    """Descargas o Escritorio, donde los tenga Windows (a veces están en OneDrive o en otro disco)."""
    if or131["base"]:
        return or131["base"]
    if J.IS_WIN:
        try:
            import winreg
            k = "{374DE290-123F-4565-9164-39C4925E467B}" if cual == "descargas" else "Desktop"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as h:
                p = os.path.expandvars(winreg.QueryValueEx(h, k)[0])
            if os.path.isdir(p):
                return p
        except OSError:
            pass
    home = os.path.expanduser("~")
    for n in (("Downloads", "Descargas") if cual == "descargas" else ("Desktop", "Escritorio")):
        if os.path.isdir(os.path.join(home, n)):
            return os.path.join(home, n)
    return ""


def _huella131(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def or131_plan(base):
    """Solo los archivos sueltos de esa carpeta (las carpetas que ya tengas no se tocan)."""
    fs = []
    with os.scandir(base) as it:
        for e in it:
            try:
                if not e.is_file(follow_symlinks=False):
                    continue
                s = e.stat()
                attrs = getattr(s, "st_file_attributes", 0)
                if attrs & (0x2 | 0x4 | 0x1000 | 0x400000) or time.time() - s.st_mtime < 120:
                    continue                            # ocultos, de sistema, solo en la nube, o que se están descargando
                fs.append({"nombre": e.name, "bytes": s.st_size, "t": s.st_mtime, "huella": ""})
            except OSError:
                continue
    fs.sort(key=lambda f: f["t"])
    tam = {}
    for f in fs:
        tam.setdefault(f["bytes"], []).append(f)
    for g in tam.values():
        if len(g) > 1 and 0 < g[0]["bytes"] < 500_000_000:      # solo se comparan los que pesan exactamente igual
            for f in g:
                try:
                    f["huella"] = _huella131(os.path.join(base, f["nombre"]))
                except OSError:
                    pass
    return OR.planear(fs, list(aula.data["cursos"]), J.subject_choices())


def _or_path131():
    return os.path.join(J.CONFIG_DIR, "ordenado.json")


def or131_go(base, plan):
    """Mueve. → (movidos, fallas)"""
    hechos, fallas = [], []
    with _or_lock131:
        for p in plan:
            if J.alto124["on"]:
                break
            de = os.path.join(base, p["nombre"])
            d = os.path.join(base, *p["a"].split("/"))
            try:
                if not os.path.isfile(de):
                    continue
                os.makedirs(d, exist_ok=True)
                a = OR.libre(d, p["nombre"])
                shutil.move(de, a)
                hechos.append([de, a])
            except OSError as e:
                fallas.append(f"{p['nombre']} ({'está abierto' if isinstance(e, PermissionError) else e.strerror or e})")
        if hechos:
            datos.write_json(_or_path131(), {"base": base, "t": time.time(), "mov": hechos})
    if hechos:
        bitacora.add(f"Ordené {len(hechos)} archivos de {os.path.basename(base)}", "archivo", undo=lambda: or131_back())
    return len(hechos), fallas


def or131_back():
    """Devuelve lo último que se ordenó. → (devueltos, no se pudo). No pisa nada: si ya hay otro con ese nombre, lo numera."""
    with _or_lock131:
        try:
            d = datos.read_json(_or_path131())
        except Exception:                               # noqa: BLE001
            d = None
        if not isinstance(d, dict) or not d.get("mov"):
            return 0, 0
        n, queda = 0, []
        for de, a in reversed(d["mov"]):
            if not os.path.isfile(a):
                continue                                # ya lo moviste o lo borraste tú
            try:
                shutil.move(a, OR.libre(os.path.dirname(de), os.path.basename(de)))
                n += 1
            except OSError:
                queda.append([de, a])
        for c in sorted({os.path.dirname(a) for _, a in d["mov"]}, key=len, reverse=True):
            for x in (c, os.path.dirname(c)):
                if os.path.normcase(x) != os.path.normcase(d["base"]) and os.path.normcase(x).startswith(os.path.normcase(d["base"])):
                    try:
                        os.rmdir(x)                     # solo si quedó vacía
                    except OSError:
                        pass
        datos.write_json(_or_path131(), dict(d, mov=queda[::-1]))
        return n, len(queda)


def ordenar131_voice(text, t):
    cual = OR.pide(t)
    if not cual and not OR.vuelve(t):
        return False
    if getattr(J._tl, "via", None) in ("enlace", "mcp", "tarea"):
        return False
    if not cual:
        n, q = or131_back()
        J.reply((f"Devolví {n} archivo{'s' if n != 1 else ''} a donde estaba{'n' if n != 1 else ''}." if n else "No tengo nada que devolver.") + (f" {q} no se pudieron, quizá están abiertos." if q else ""), "ARCHIVOS")
        return True
    base = or131_folder(cual)
    if not base:
        J.reply(f"No encuentro tu carpeta de {cual.capitalize()}.", "ARCHIVOS")
        return True
    J.reply(f"Miro qué hay en {cual.capitalize()} y te propongo cómo ordenarlo…", "ARCHIVOS")

    def work():
        plan = or131_plan(base)
        if len(plan) < 2:
            J.notify(f"{cual.capitalize()} ya está en orden: no hay archivos sueltos que mover.", "ARCHIVOS")
            return
        rep = sum(p["a"] == "Repetidos" for p in plan)
        det = "\n".join(f"{p['nombre']} → {p['a']}" for p in plan[:60]) + (f"\n… y {len(plan) - 60} más" if len(plan) > 60 else "")

        def ok():
            n, fallas = or131_go(base, plan)
            J.notify(f"Ordené {n} archivos en carpetas dentro de {cual.capitalize()}." + (f" No pude mover {len(fallas)}: {'; '.join(fallas[:3])}." if fallas else "") + " Si no te gustó, di «devuelve los archivos».", "ARCHIVOS")
        J.show(f"Así quedaría {cual.capitalize()}:\n{det}", "ARCHIVOS")
        J.request_approval("ordenar", f"Ordenar {len(plan)} archivos de {cual.capitalize()}", det, on_ok=ok, on_no=lambda: J.reply("Vale, no muevo nada.", "ARCHIVOS"), ttl=900,
                           say=f"Movería {len(plan)} archivos sueltos a carpetas dentro de {cual.capitalize()}: {OR.contar(plan)}." + (f" {rep} son copias exactas; las aparto, no las borro." if rep else "") +
                               " La lista completa está en el chat. ¿Los muevo? Di «sí» o «no».")
    J.start_job(f"Mirando {cual.capitalize()}", work, "ordenar")
    return True


__all__ = ["or131", "or131_folder", "or131_plan", "or131_go", "or131_back", "ordenar131_voice"]
