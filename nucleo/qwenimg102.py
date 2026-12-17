"""12.102: Qwen Image, el generador de imágenes bueno (lógica pura en qwenimg.py).

«Instala el generador bueno» (o «instala Qwen»): Jarvis revisa la tarjeta gráfica, la RAM y el disco; si alcanza, baja la
versión más nueva del motor stable-diffusion.cpp y Qwen-Image-2.1-Turbo (~16 GB), prueba una imagen y desde ahí lo usa
antes que el generador sencillo. Si el equipo no alcanza, lo dice y ofrece el mismo modelo por internet (OpenRouter).
"""
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import zipfile

import imagenlocal as IL
import motorlocal
import qwenimg as QI
from nucleo import J

qi102 = {"job": False, "msg": "", "lock": threading.Lock()}


def _qi_dir(*parts):
    return os.path.join(J.CONFIG_DIR, "imagenes_pc", "qwen", *parts)


def qi102_files():
    """{"exe", "diff", "llm", "vae", "mmproj"} si está todo, o {}."""
    exe = IL.find_cli(_qi_dir("bin"), J.IS_WIN) if os.path.isdir(_qi_dir("bin")) else ""
    diff = J.settings.get("qwen_img_file", "")
    f = {"exe": exe, "diff": _qi_dir("modelo", diff) if diff else "", "llm": _qi_dir("modelo", QI.LLM_FILE),
         "vae": _qi_dir("modelo", os.path.basename(QI.VAE_FILE)), "mmproj": _qi_dir("modelo", QI.MMPROJ_FILE)}
    return f if all(f[k] and os.path.exists(f[k]) for k in ("exe", "diff", "llm", "vae")) else {}


def qi102_ready():
    return bool(J.qi102_files())


def qi102_can_edit():
    f = J.qi102_files()
    return bool(f) and os.path.exists(f["mmproj"])


# ──────────────────────────────────────────────── el equipo
def qi102_hw():
    """→ (nombre de la tarjeta, GB de video, GB de RAM, GB libres en disco)."""
    name, vram = "", 0.0
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"], capture_output=True,
                           timeout=15, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        name, vram = QI.parse_nvidia_smi(r.stdout.decode("utf-8", "replace"))
    except (OSError, subprocess.SubprocessError):
        pass
    if not vram and J.IS_WIN:                                   # AMD o Intel: lo que Windows anota de cada tarjeta
        try:
            import winreg
            base = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base) as k:
                for i in range(32):
                    try:
                        sub = winreg.EnumKey(k, i)
                    except OSError:
                        break
                    try:
                        with winreg.OpenKey(k, sub) as s:
                            mem = winreg.QueryValueEx(s, "HardwareInformation.qwMemorySize")[0]
                            desc = winreg.QueryValueEx(s, "DriverDesc")[0]
                            if isinstance(mem, int) and mem / 2 ** 30 > vram:
                                vram, name = round(mem / 2 ** 30, 1), str(desc)
                    except OSError:
                        continue
        except OSError:
            pass
    import psutil
    ram = psutil.virtual_memory().total / 2 ** 30
    os.makedirs(_qi_dir(), exist_ok=True)
    disk = shutil.disk_usage(_qi_dir()).free / 1e9
    return name, vram, round(ram, 1), round(disk, 1)


# ──────────────────────────────────────────────── instalar
def _qi_engine(progress):
    dest = _qi_dir("bin")
    releases = J._motor_get_json(IL.RELEASES_API)
    rel = IL.pick_release(releases, J.IS_WIN, gpu=True)
    if not rel:
        raise ValueError("no encontré el motor stable-diffusion.cpp para este sistema")
    url, name, tag = rel
    ver = os.path.join(dest, "version.txt")
    if IL.find_cli(dest, J.IS_WIN) and os.path.exists(ver) and open(ver, encoding="utf-8").read().strip() == tag:
        return
    shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(dest, exist_ok=True)
    arc = J._motor_fetch(url, _qi_dir(name), progress, "el motor")
    J.verify_download(arc, motorlocal.asset_sha256(releases, name), "el motor de imágenes")
    with zipfile.ZipFile(arc) as z:
        z.extractall(dest)
    os.remove(arc)
    exe = IL.find_cli(dest, J.IS_WIN)
    if not exe:
        raise ValueError("el motor no trae sd-cli")
    if not J.IS_WIN:
        os.chmod(exe, 0o755)
    with open(ver, "w", encoding="utf-8") as f:
        f.write(tag)


def _qi_file(repo, name, label, progress):
    dst = _qi_dir("modelo", os.path.basename(name))
    if os.path.exists(dst):
        return dst
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    info = J._motor_get_json(motorlocal.hf_api(repo))
    sha = motorlocal.hf_sha256(info.get("siblings"), name)
    J._motor_fetch(motorlocal.hf_file(repo, name), dst, progress, label)    # se reanuda si se corta
    J.verify_download(dst, sha, label)                                       # si no coincide la huella, lo borra
    return dst


def qi102_install_job(vram):
    if qi102["job"]:
        return False
    qi102["job"] = True

    def prog(label, frac):
        qi102["msg"] = f"Descargando {label}: {int(frac * 100)} %"
        try:
            J.socketio.emit("estudio73", {"tipo": "progreso", "msg": qi102["msg"]})
        except Exception:                                        # noqa: BLE001
            pass

    def work():
        try:
            _qi_engine(prog)
            info = J._motor_get_json(motorlocal.hf_api(QI.DIFF_REPO))
            diff = QI.pick_diffusion(info.get("siblings"), vram)
            if not diff:
                raise ValueError("no encontré el archivo del modelo Qwen-Image-2.1-Turbo")
            _qi_file(QI.DIFF_REPO, diff, "el modelo Qwen Image", prog)
            _qi_file(QI.LLM_REPO, QI.LLM_FILE, "el lector de instrucciones", prog)
            _qi_file(QI.VAE_REPO, QI.VAE_FILE, "el pintor final (VAE)", prog)
            try:
                _qi_file(QI.LLM_REPO, QI.MMPROJ_FILE, "la vista para editar fotos", prog)
            except Exception as e:                               # noqa: BLE001
                J.log_terminal(f"Qwen Image: sin la parte para editar fotos ({e}).", "IMAGEN")
            J.settings["qwen_img_file"] = os.path.basename(diff)
            qi102["msg"] = "Probando la primera imagen…"
            t0 = time.time()
            try:
                J.qi102_local("a red apple on a wooden table, illustration", "1:1", timeout=1800)
            except Exception:
                J.settings["qwen_img_file"] = ""              # no quedó funcionando: no se usa
                raise
            secs = time.time() - t0
            J.settings["qwen_img_secs"] = round(secs)
            if J.settings.get("image_provider", "auto") in ("local", "auto"):
                J.settings["image_provider"] = "auto"
            try:
                J.save_settings_file()
            except OSError:
                pass
            msg = (f"Listo Qwen Image en su PC: la primera imagen tardó unos {secs:.0f} segundos. Desde ahora lo uso antes que "
                   f"el generador sencillo, también sin internet. {QI.LICENSE}.")
        except Exception as e:                                   # noqa: BLE001
            msg = f"No pude instalar Qwen Image: {str(e)[:180]}"
        finally:
            qi102["job"] = False
            qi102["msg"] = ""
        J.notify(msg, "IMAGEN")
    J.start_job("Instalando Qwen Image", work, "qwen-img")
    return True


# ──────────────────────────────────────────────── crear
def qi102_local(prompt, aspect="", src=None, timeout=1200):
    f = J.qi102_files()
    if not f:
        raise J.AIError("Qwen Image no está instalado.", kind="config", why="Qwen Image no está instalado (di «instala el generador bueno»)")
    tmp = tempfile.mkdtemp(prefix="jarvis-qwen-")
    out = os.path.join(tmp, "salida.png")
    ref = ""
    if src:
        if not os.path.exists(f["mmproj"]):
            raise J.AIError("Qwen Image no tiene la parte para editar fotos", kind="model", why="Qwen Image de tu PC no edita fotos")
        from PIL import Image
        ref = os.path.join(tmp, "entrada.png")
        Image.open(src).convert("RGB").save(ref)
    args = QI.cli_args(f["exe"], f, prompt, out, aspect, seed=int(time.time()) % 100000,
                       offload=bool(J.settings.get("qwen_img_offload")), src=ref, threads=J._phys())
    try:
        with J.im73["lock"]:                                     # una imagen a la vez (comparte el PC con el sencillo)
            r = subprocess.run(args, cwd=tmp, capture_output=True, timeout=timeout,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if r.returncode != 0 or not os.path.exists(out):
            tail = (r.stderr or r.stdout or b"").decode("utf-8", "replace").strip().splitlines()[-1:] or [""]
            raise J.AIError(f"Qwen Image falló: {tail[0][:200]}", kind="server", why="Qwen Image de tu PC no pudo con esa imagen")
        with open(out, "rb") as fh:
            return fh.read(), ".png"
    except subprocess.TimeoutExpired:
        raise J.AIError("Qwen Image tardó demasiado", kind="server", why="Qwen Image de tu PC tardó demasiado")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def qi102_openrouter(cfg, prompt, aspect="", src=None):
    png = J._png_bytes(src) if src else b""
    data = J._http("POST", QI.OR_URL, {"Authorization": f"Bearer {cfg['key']}"}, QI.or_payload(prompt, aspect, png), timeout=240)
    return QI.or_extract(data)


# ──────────────────────────────────────────────── voz
def qwenimg102_voice(text, t):
    if not QI.INSTALL_RX.search(t):
        return False
    if J.qi102_ready():
        J.reply("Qwen Image ya está instalado en su PC. Pídame una imagen y lo uso.", "IMAGEN")
        return True
    if qi102["job"]:
        J.reply("Ya lo estoy instalando; le aviso cuando termine.", "IMAGEN")
        return True
    try:
        name, vram, ram, disk = J.qi102_hw()
    except Exception as e:                                       # noqa: BLE001
        J.reply(f"No pude revisar el equipo: {e}.", "IMAGEN")
        return True
    p = QI.plan(vram, ram, disk)
    has_or = bool(J._ai_cfg({"ai_provider": "openrouter"}).get("key"))
    if not p["ok"]:
        extra = (" Ya tiene clave de OpenRouter: lo usaré por ahí en automático." if has_or else
                 " Si quiere, ponga una clave de OpenRouter en Ajustes › Inteligencia artificial (cada imagen cuesta unos 80 pesos).")
        J.reply(f"No lo instalo: {p['msg']}.{extra}", "IMAGEN")
        return True
    J.settings["qwen_img_offload"] = p["offload"]
    J.qi102_install_job(vram)
    who = f" ({name})" if name else ""
    J.reply(f"Instalo Qwen Image en su PC{who}: {p['msg']}. Son unos 16 GB de descarga (puede tardar); le aviso al terminar. "
            f"{QI.LICENSE}.", "IMAGEN")
    return True


__all__ = ["qi102", "qi102_files", "qi102_ready", "qi102_can_edit", "qi102_hw", "qi102_install_job", "qi102_local", "qi102_openrouter",
           "qwenimg102_voice"]
