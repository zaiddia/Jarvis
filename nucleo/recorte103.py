"""12.103: stickers y recortables sin fondo, «quítale el fondo» y GIF animados cortos (lógica pura en recorte.py).

Funciona con cualquier generador de imágenes que tenga Jarvis: se dibuja sobre fondo blanco liso y el fondo se borra aquí,
en el PC. Si el fondo no sale liso (una foto, por ejemplo), primero se le pide al generador que lo cambie por blanco.
"""
import io
import os
import re
import time

from PIL import Image

import imagenes
import recorte as RC
from nucleo import J


def _rc_folder(name):
    base = os.path.join(J.settings["output_dir"], "Imágenes")
    sub = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', " ", name).strip()[:50] or "Recortables"
    path = os.path.join(base, sub)
    k = 2
    while os.path.exists(path):
        path = os.path.join(base, f"{sub} ({k})")
        k += 1
    os.makedirs(path, exist_ok=True)
    return path


def rc103_cut(path):
    """Ruta de una imagen → PIL RGBA sin fondo. Si el fondo no es liso, se lo cambia el generador por blanco y se
    intenta otra vez. Lanza RuntimeError con un mensaje claro."""
    with Image.open(path) as im:
        im.load()
        out = RC.remove_background(im)
    if out is not None:
        return out
    J.log_terminal("El fondo no es liso: le pido al generador que lo deje blanco.", "IMAGEN")
    paths = J.studio_generate("", "", "", 1, src=path, instruccion=RC.CUTOUT_EDIT)
    with Image.open(paths[0]) as im:
        im.load()
        out = RC.remove_background(im)
    if out is None:
        raise RuntimeError("el fondo quedó con muchos detalles y no lo pude separar de la figura")
    return out


def _crop_alpha(rgba, pad=10):
    box = rgba.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
    if not box:
        return rgba
    x0, y0, x1, y1 = box
    return rgba.crop((max(0, x0 - pad), max(0, y0 - pad), min(rgba.width, x1 + pad), min(rgba.height, y1 + pad)))


def rc103_stickers(subject, sheet=True, estilo="", formato=""):
    """→ (carpeta, [stickers .png], hoja .pdf o "")."""
    folder = _rc_folder(("Stickers de " if sheet else "") + subject)
    src = J.studio_generate(RC.sticker_tema(subject, sheet), estilo, formato or ("3:4" if sheet else "1:1"), 1, folder=folder)[0]
    rgba = J.rc103_cut(src)
    pieces = RC.split_pieces(rgba) if sheet else [_crop_alpha(rgba)]
    if not pieces:
        raise RuntimeError("no encontré figuras en la imagen")
    files = []
    for i, p in enumerate(pieces, 1):
        fp = os.path.join(folder, f"sticker {i}.png" if len(pieces) > 1 else f"{subject[:50] or 'figura'} (sin fondo).png")
        p.save(fp)
        files.append(fp)
    pdf = ""
    if sheet:
        hoja = RC.cut_sheet(pieces)
        hoja.save(os.path.join(folder, "hoja para recortar.png"))
        pdf = os.path.join(folder, "hoja para recortar.pdf")
        hoja.save(pdf, "PDF", resolution=300)
    return folder, files, pdf


def rc103_gif(tema, n=4, estilo="", formato=""):
    """→ (ruta del .gif, cuadros hechos, cuadros que salieron sueltos)."""
    plan = None
    try:
        raw = J.ai_chat([{"role": "user", "content": RC.gif_plan_prompt(tema, n)}], json_mode=True, max_tokens=900)
        plan = RC.gif_plan_parse(J._extract_json(raw), n)
    except Exception as e:                               # noqa: BLE001
        J.log_terminal(f"GIF: sin plan de la IA ({e}); hago los pasos directos.", "IMAGEN")
    escena, cuadros = plan or (f"{tema}, ilustración clara para clase", [f"paso {i + 1} de {n}: {tema}" for i in range(n)])
    folder = _rc_folder(f"Animación de {tema}")
    frames, loose = [], 0
    prev = J.studio_generate(f"{escena}. Este cuadro: {cuadros[0]}", estilo, formato or "1:1", 1, folder=folder)[0]
    frames.append(prev)
    for c in cuadros[1:]:
        try:
            prev = J.studio_generate("", "", "", 1, folder=folder, src=prev,
                                     instruccion=f"El mismo dibujo, con el mismo estilo, los mismos personajes y el mismo encuadre; "
                                                 f"cambia solo esto: {c}")[0]
        except RuntimeError:                             # el generador que queda no edita: un cuadro suelto, del mismo tema
            prev = J.studio_generate(f"{escena}. Este cuadro: {c}", estilo, formato or "1:1", 1, folder=folder)[0]
            loose += 1
        frames.append(prev)
    imgs = []
    for f in frames:
        with Image.open(f) as im:
            imgs.append(im.convert("RGB"))
    data = RC.make_gif(imgs)
    path = imagenes.save(data, ".gif", os.path.join(J.settings["output_dir"], "Imágenes"), f"{tema[:50]} (animado)")
    return path, len(frames), loose


def _rc_run(work):
    if getattr(J._tl, "capture", None) is not None:
        work()
    else:
        J.start_job("Creando la imagen", work, "imagen")


def recorte103_voice(text, t):
    gif = RC.gif_request(t)
    if gif:
        tema, n = gif
        prov, msg = J.image_backend()
        if not prov:
            J.reply(f"No puedo: {msg}.", "IMAGEN")
            return True
        estilo, formato = imagenes.detect_style(text), imagenes.detect_aspect(text)
        J.reply(f"Hago una animación de {tema} en {n} cuadros (son {n} imágenes, así que tarda un poco)…", "IMAGEN")

        def work_gif():
            try:
                path, k, loose = J.rc103_gif(tema, n, estilo, formato)
            except (RuntimeError, ValueError, OSError) as e:
                J.notify(f"No pude hacer la animación: {e}.", "IMAGEN")
                return
            J.generated_files.add(path)
            opened = J._open_doc(path)
            J.notify(f"Lista la animación de {k} cuadros, en Documentos, carpeta Jarvis, Imágenes" + (" (la abrí)" if opened else "") +
                     "." + (f" Ojo: {loose} cuadro{'s' if loose > 1 else ''} salió suelto (el generador no podía editar el anterior), "
                            "así que puede cambiar un poco de un cuadro al otro." if loose else ""), "IMAGEN")
        _rc_run(work_gif)
        return True

    if RC.CUTOUT_RX.search(t):
        src = J._studio_source()
        if not src or time.time() - src["t"] > 1800:
            J.reply("¿A cuál imagen? Súbame la foto o créela primero y después dígame «quítale el fondo».", "IMAGEN")
            return True
        J.reply("Le quito el fondo…", "IMAGEN")

        def work_cut():
            try:
                rgba = _crop_alpha(J.rc103_cut(src["path"]))
            except (RuntimeError, OSError, ValueError) as e:
                J.notify(f"No pude quitarle el fondo: {e}.", "IMAGEN")
                return
            buf = io.BytesIO()
            rgba.save(buf, "PNG")
            name = os.path.splitext(os.path.basename(src["path"]))[0][:40]
            path = imagenes.save(buf.getvalue(), ".png", os.path.join(J.settings["output_dir"], "Imágenes"), f"{name} (sin fondo)")
            J.generated_files.add(path)
            opened = J._open_doc(path)
            J.notify("Listo, la imagen sin fondo (PNG transparente) en Documentos, carpeta Jarvis, Imágenes" +
                     (" (la abrí)." if opened else ".") + " Sirve para pegarla en diapositivas, guías o Canva.", "IMAGEN")
        _rc_run(work_cut)
        return True

    ok, sheet = RC.sticker_request(t)
    if not ok:
        return False
    subject = RC.sticker_subject(text)
    if not subject:
        J.reply("¿De qué los hago? Por ejemplo: «hazme stickers de los planetas».", "IMAGEN")
        return True
    prov, msg = J.image_backend()
    if not prov:
        J.reply(f"No puedo: {msg}.", "IMAGEN")
        return True
    estilo, formato = imagenes.detect_style(text), imagenes.detect_aspect(text)
    J.reply((f"Hago los stickers de {subject} y una hoja carta para recortar…" if sheet else f"Dibujo {subject} sin fondo…"), "IMAGEN")

    def work_st():
        try:
            folder, files, pdf = J.rc103_stickers(subject, sheet, estilo, formato)
        except (RuntimeError, OSError, ValueError) as e:
            J.notify(f"No pude hacer los stickers: {e}.", "IMAGEN")
            return
        for f in files + ([pdf] if pdf else []):
            J.generated_files.add(f)
        opened = J._open_doc(pdf or files[0])
        where = f"Documentos, carpeta Jarvis, Imágenes, «{os.path.basename(folder)}»"
        J.notify((f"Listos {len(files)} stickers sin fondo (PNG) y la hoja para imprimir y recortar, en {where}" if sheet else
                  f"Lista la imagen sin fondo (PNG transparente), en {where}") + (" (la abrí)." if opened else "."), "IMAGEN")
    _rc_run(work_st)
    return True


__all__ = ["rc103_cut", "rc103_stickers", "rc103_gif", "recorte103_voice"]
