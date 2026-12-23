"""12.124: quitar las pausas largas de una grabación (clases, tutoriales). Lógica pura y órdenes de ffmpeg.

Idea tomada de ITACHI (MIT), escrita de nuevo. El original solo se lee; el resultado es otro archivo. Cada corte cae en un
cuadro exacto, para que la imagen y el sonido pierdan lo mismo y no se descuadren.
"""
import os
import re
import subprocess
import tempfile

VIDEO = (".mp4", ".mkv", ".mov", ".webm", ".avi", ".m4v")
AUDIO = (".mp3", ".wav", ".m4a", ".ogg", ".aac", ".flac")
_NW = 0x08000000 if os.name == "nt" else 0


def _run(cmd, timeout):
    return subprocess.run(cmd, capture_output=True, text=True, errors="replace", creationflags=_NW, timeout=timeout, stdin=subprocess.DEVNULL)


def info(ff, path):
    """→ {"secs", "fps" ("30000/1001"…), "video", "audio"}."""
    e = _run([ff, "-hide_banner", "-i", path], 60).stderr
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", e)
    secs = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0
    v = re.search(r"Stream #\S+.*Video:(?!.*attached pic).*", e)
    f = re.search(r"([\d.]+) fps", v.group(0)) if v else None
    fps = float(f.group(1)) if f else 0.0
    exact = {23.98: (24000, 1001), 29.97: (30000, 1001), 59.94: (60000, 1001)}.get(fps) or (round(fps * 1000), 1000)
    return {"secs": secs, "fps": exact if fps else None, "video": bool(v and f), "audio": bool(re.search(r"Stream #\S+.*Audio:", e))}


def conservar(log, secs, aire=0.18, minimo=0.25):
    """Los trozos que se quedan, con un poco de aire alrededor de la voz para no comerse palabras."""
    quiet, a = [], None
    for k, v in re.findall(r"silence_(start|end): (-?[\d.]+)", log):
        if k == "start":
            a = max(0.0, float(v))
        elif a is not None:
            quiet.append((a, float(v)))
            a = None
    if a is not None:
        quiet.append((a, secs))
    keep, at = [], 0.0
    for s, e in quiet:
        to = min(secs, s + (0 if s <= 0 else aire))
        if to - at > minimo:
            keep.append((at, to))
        at = max(at, secs if e >= secs - 0.01 else e - aire)
    if secs - at > minimo:
        keep.append((at, secs))
    return keep


def salida(path):
    base, ext = os.path.splitext(path)
    ext = ".mp4" if ext.lower() in VIDEO else ".mp3"
    out, i = f"{base} (sin silencios){ext}", 2
    while os.path.exists(out):
        out, i = f"{base} (sin silencios {i}){ext}", i + 1
    return out


def cortar(ff, path, pausa=0.8, piso=-35, timeout=7200):
    """→ {"ok", "out", "antes", "despues", "cortes", "motivo"}."""
    st = os.stat(path)
    i = info(ff, path)
    if not i["audio"] or i["secs"] <= 0:
        return {"ok": False, "motivo": "ese archivo no tiene sonido que yo pueda leer"}
    r = _run([ff, "-hide_banner", "-nostdin", "-i", path, "-vn", "-af", f"silencedetect=noise={piso}dB:d={pausa}", "-f", "null", "-"], timeout)
    if r.returncode:
        return {"ok": False, "motivo": "no pude analizar el sonido"}
    keep = conservar(r.stderr, i["secs"])
    if not keep:
        return {"ok": False, "motivo": "la grabación entera está en silencio, así que la dejé igual"}
    if i["secs"] - sum(b - a for a, b in keep) < 1:
        return {"ok": False, "motivo": "no tiene pausas largas para quitar"}
    if i["video"]:
        num, den = i["fps"]
        cut = [(round(a * num / den), round(b * num / den)) for a, b in keep]
        cut = [(a, b) for a, b in cut if b > a]
        segs = [(a * den / num, b * den / num) for a, b in cut]
    else:
        segs = keep
    n = len(segs)
    parts = ["[0:a]asplit=%d%s" % (n, "".join(f"[s{k}]" for k in range(n)))] if n > 1 else ["[0:a]anull[s0]"]
    parts += [f"[s{k}]atrim=start={a:.6f}:end={b:.6f},asetpts=PTS-STARTPTS[p{k}]" for k, (a, b) in enumerate(segs)]
    parts.append("".join(f"[p{k}]" for k in range(n)) + f"concat=n={n}:v=0:a=1[a]")
    if i["video"]:
        sel = "+".join(f"between(n,{a},{b - 1})" for a, b in cut)
        parts.insert(0, f"[0:v]fps={num}/{den}:start_time=0,select='{sel}',setpts=N/({num}/{den})/TB[v]")
    out = salida(path)
    fd, script = tempfile.mkstemp(suffix=".txt")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(";\n".join(parts))
        maps = ["-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"] \
            if i["video"] else ["-map", "[a]", "-b:a", "192k"]
        r = _run([ff, "-hide_banner", "-nostdin", "-n", "-i", path, "-filter_complex_script", script] + maps + [out], timeout)
        if r.returncode:                                # ffmpeg 8 cambió el nombre de esa opción
            if os.path.exists(out):
                os.remove(out)
            r = _run([ff, "-hide_banner", "-nostdin", "-n", "-i", path, "-/filter_complex", script] + maps + [out], timeout)
    finally:
        os.remove(script)
    want = sum(b - a for a, b in segs)
    got = info(ff, out)["secs"] if os.path.exists(out) else 0
    now = os.stat(path)
    if r.returncode or abs(got - want) > max(1.0, want * 0.03) or (now.st_size, now.st_mtime) != (st.st_size, st.st_mtime):
        if os.path.exists(out):
            os.remove(out)
        return {"ok": False, "motivo": "el resultado no quedó bien, así que lo descarté; el original está intacto"}
    return {"ok": True, "out": out, "antes": i["secs"], "despues": got, "cortes": n, "motivo": ""}


def dura(s):
    s = int(round(s))
    return f"{s} segundos" if s < 90 else f"{s // 60} min {s % 60:02d} s" if s < 3600 else f"{s // 3600} h {s % 3600 // 60} min"
