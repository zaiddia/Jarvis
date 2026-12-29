"""12.153: convertir en .mp4 una animación hecha en una página (HTML, CSS, SVG o canvas).

Antigravity no puede generar videos, pero sí programa animaciones. Aquí se abre la página en un navegador oculto, con un reloj propio que avanza
cuadro por cuadro (así no importa si el equipo es lento), se fotografía cada cuadro y se arma el video con la voz, la música y los subtítulos.
La página queda aislada: solo ve los archivos de su carpeta y no sale a internet.
"""
import json
import mimetypes
import os
import re
import subprocess
import urllib.parse

import animar
import cine

W, H, FPS = 1280, 720, 24
MAX_SEG = 180
SITIO = "http://animacion.jarvis/"

# El reloj de la página: Date, performance.now, setTimeout, setInterval, requestAnimationFrame y las animaciones de CSS y SVG van con él.
RELOJ = r"""
(() => {
  let ahora = 0, id = 1; const base = 1767225600000, cola = new Map(), cuadros = new Map(), R = Date, vistas = new WeakMap();
  class D extends R { constructor(...a) { a.length ? super(...a) : super(base + Math.floor(ahora)); } static now() { return base + Math.floor(ahora); } }
  window.Date = D; performance.now = () => ahora;
  const pon = (f, ms, cada, a) => { const n = id++; ms = Math.max(Number(ms) || 0, cada ? 4 : 0); cola.set(n, { f: typeof f === "function" ? f : new Function(String(f)), en: ahora + ms, cada: cada ? ms : 0, a }); return n; };
  window.setTimeout = (f, ms, ...a) => pon(f, ms, false, a); window.setInterval = (f, ms, ...a) => pon(f, ms, true, a);
  window.clearTimeout = window.clearInterval = (n) => { cola.delete(n); };
  window.requestAnimationFrame = (f) => { const n = id++; cuadros.set(n, f); return n; }; window.cancelAnimationFrame = (n) => { cuadros.delete(n); };
  const corre = (f, a) => { try { f(...a); } catch (e) { console.error(e); } };
  const css = () => { for (const a of document.getAnimations ? document.getAnimations() : []) {
      let v = vistas.get(a); if (!v) { v = { t0: ahora, fin: false }; vistas.set(a, v); try { a.pause(); } catch (e) {} }
      if (v.fin) continue;
      const tope = a.effect ? Number(a.effect.getComputedTiming().endTime) : Infinity, ct = (ahora - v.t0) * (a.playbackRate || 1);
      try { if (isFinite(tope) && ct >= tope) { v.fin = true; a.finish(); } else a.currentTime = ct; } catch (e) {} }
    for (const s of document.querySelectorAll("svg")) { try { s.pauseAnimations(); s.setCurrentTime(ahora / 1000); } catch (e) {} } };
  window.__avanza = async (hasta) => {
    for (let n = 0; n < 4000; n++) {
      let k = null, m = null; for (const [i, x] of cola) if (x.en <= hasta && (!m || x.en < m.en)) { k = i; m = x; }
      if (!m) break;
      ahora = Math.max(ahora, m.en); if (m.cada) m.en += m.cada; else cola.delete(k);
      corre(m.f, m.a); await null; await null; await null;
    }
    ahora = hasta; const fs = [...cuadros.values()]; cuadros.clear(); fs.forEach((f) => corre(f, [ahora])); await null; await null; css();
  };
  window.__dura = () => { let d = Number(window.DURACION) || 0; if (d) return d;
    for (const a of document.getAnimations ? document.getAnimations() : []) { const t = a.effect ? Number(a.effect.getComputedTiming().endTime) : 0; if (isFinite(t)) d = Math.max(d, t / 1000); } return d; };
  window.__empieza = () => { const b = [...document.querySelectorAll("button, [role=button], .btn")].find((x) => x.offsetParent && /^\W*(?:iniciar|inicia|empezar|empieza|comenzar|comienza|reproducir|ver|play|start)\b/i.test((x.innerText || x.title || x.getAttribute("aria-label") || "").trim()) || x.offsetParent && /^\s*▶/.test(x.innerText || ""));
    if (b) b.click(); return !!b; };
})();
"""


class NoSePudo(Exception):
    """Lo que pasó, en palabras sencillas."""


def segundos_pedidos(pedido):
    """«un video de 20 segundos», «de un minuto y medio» → segundos, o 0."""
    n = animar_norm(pedido)
    num = {"un": 1, "una": 1, "dos": 2, "tres": 3, "medio": 0.5}
    m = re.search(r"\b(\d{1,3}|un|una|dos|tres|medio) (segundos?|minutos?)\b( y medio)?", n)
    if not m:
        return 0
    v = float(num.get(m.group(1)) or m.group(1)) + (0.5 if m.group(3) else 0)
    return int(max(4, min(MAX_SEG, v * (60 if m.group(2).startswith("min") else 1))))


def animar_norm(t):
    import maneras
    return maneras.norm(t)


def guion(carpeta):
    """El guion.json que deja Antigravity: → {"duracion", "musica", "escenas": [{"inicio", "fin", "texto"}]} con lo que sirva."""
    try:
        with open(os.path.join(carpeta, "guion.json"), encoding="utf-8-sig") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return {"duracion": 0, "musica": "", "escenas": []}
    d = {"escenas": d} if isinstance(d, list) else d if isinstance(d, dict) else {}

    def num(v):
        try:
            return max(0.0, min(float(MAX_SEG), float(v)))
        except (TypeError, ValueError):
            return None
    esc, hasta = [], 0.0
    for x in d.get("escenas") if isinstance(d.get("escenas"), list) else []:
        if not isinstance(x, dict):
            continue
        a, b, t = num(x.get("inicio")), num(x.get("fin")), re.sub(r"\s+", " ", str(x.get("texto") or x.get("narracion") or "")).strip()[:600]
        if a is None or not t:
            continue
        a = max(a, hasta)
        b = b if b and b > a + 0.5 else a + max(2.0, len(t) / 14)
        esc.append({"inicio": a, "fin": b, "texto": t})
        hasta = b
        if len(esc) >= 40:
            break
    return {"duracion": num(d.get("duracion")) or 0, "musica": str(d.get("musica") or "").strip().lower(), "escenas": esc}


def linea_de_tiempo(esc, voces, dura):
    """Si la voz de una escena dura más que la escena, la animación va más despacio en ese tramo: así no se cortan ni se pisan.
    voces: segundos de voz de cada escena. → [(desde, hasta, segundos en el video, nº de escena o None)] en orden y sin huecos."""
    out, t = [], 0.0
    for i, (e, v) in enumerate(zip(esc, voces)):
        if e["inicio"] > t + 0.02:
            out.append((t, e["inicio"], e["inicio"] - t, None))
        fin = max(e["fin"], e["inicio"] + 0.5)
        largo = fin - e["inicio"]
        out.append((e["inicio"], fin, max(largo, v + 0.35 if v else 0), i))
        t = fin
    if dura > t + 0.02:
        out.append((t, dura, dura - t, None))
    return out


def momento(tramos, s):
    """El instante de la animación que corresponde al segundo s del video."""
    for a, b, d, _ in tramos:
        if s < d:
            return a + (b - a) * s / d
        s -= d
    return tramos[-1][1] if tramos else s


def _abre(pw):
    ult = None
    for kw in ({"channel": "msedge"}, {"channel": "chrome"}, {}) if os.name == "nt" else ({}, {"channel": "chrome"}):
        try:
            return pw.chromium.launch(headless=True, args=["--mute-audio", "--hide-scrollbars"], **kw)
        except Exception as e:                           # noqa: BLE001  (ese navegador no está: se prueba el siguiente)
            ult = e
    raise NoSePudo("no pude abrir Edge ni Chrome para filmar la animación") from ult


def filma(pagina, salida, synth=None, progreso=None, cancela=None, tmp=".", segundos=0, musica=None):
    """La página → .mp4. synth(texto, base) → ruta del audio o None. musica(tipo, tmp) → ruta o "". → {"mp4", "srt", "segundos", "voz", "musica"}"""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise NoSePudo("falta el componente del navegador (playwright): actualiza Jarvis o ejecuta instalar.bat") from e
    ff = animar.ffmpeg_exe()
    if not ff:
        raise NoSePudo("falta el componente de video (imageio-ffmpeg): actualiza Jarvis o ejecuta instalar.bat")
    raiz = os.path.realpath(os.path.dirname(pagina))
    g = guion(raiz)
    esc = g["escenas"]
    wavs, voces = [], []
    for i, e in enumerate(esc):
        if cancela and cancela():
            raise NoSePudo("cancelado")
        w = None
        try:
            a = synth(e["texto"], os.path.join(tmp, f"v{i:02d}")) if synth else None
            w = animar.to_wav(a, os.path.join(tmp, f"w{i:02d}.wav"), ff) if a else None
        except Exception:                                # noqa: BLE001  (sin voz en esa escena: quedan los subtítulos)
            w = None
        wavs.append(w)
        voces.append(animar.wav_seconds(w) if w else 0)
        if progreso:
            progreso(0.15 * (i + 1) / len(esc), "voz")

    def sirve(route):
        u = route.request.url
        r = os.path.realpath(os.path.join(raiz, urllib.parse.unquote(urllib.parse.urlsplit(u).path).lstrip("/"))) if u.startswith(SITIO) else ""
        if r.startswith(raiz + os.sep) and os.path.isfile(r):
            route.fulfill(path=r, content_type=mimetypes.guess_type(r)[0] or "application/octet-stream")
        else:
            route.abort()
    mudo = os.path.join(tmp, "imagen.mp4")
    with sync_playwright() as pw:
        nav = _abre(pw)
        try:
            ctx = nav.new_context(viewport={"width": W, "height": H}, service_workers="block", accept_downloads=False)
            ctx.route("**/*", sirve)
            ctx.route_web_socket("**/*", lambda ws: ws.close())
            ctx.add_init_script(RELOJ)
            pg = ctx.new_page()
            pg.on("dialog", lambda d: d.dismiss())
            pg.goto(SITIO + urllib.parse.quote(os.path.basename(pagina)), wait_until="load", timeout=30000)
            pg.evaluate("() => document.fonts && document.fonts.ready.then(() => 1)")
            pg.evaluate("() => window.__avanza(0)")
            pg.evaluate("() => window.__empieza()")
            pg.evaluate("() => window.__avanza(1)")
            dura = g["duracion"] or pg.evaluate("() => window.__dura()") or segundos or 0
            dura = min(MAX_SEG, max(dura, esc[-1]["fin"] if esc else 0) or 20)
            tramos = linea_de_tiempo(esc, voces, dura)
            total = min(MAX_SEG * 1.5, sum(d for _, _, d, _ in tramos))
            n = max(2, int(round(total * FPS)))
            cdp = ctx.new_cdp_session(pg)
            p = subprocess.Popen([ff, "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(FPS), "-i", "-", "-vf", f"scale={W}:{H},format=yuv420p", "-c:v", "libx264",
                                  "-preset", "veryfast", "-crf", "19", mudo], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=animar._no_window())
            distintos, antes = 0, None
            try:
                for k in range(n):
                    if cancela and cancela():
                        raise NoSePudo("cancelado")
                    pg.evaluate("(t) => window.__avanza(t)", max(1, 1000 * momento(tramos, k / FPS)))
                    img = cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 92, "optimizeForSpeed": True})["data"]
                    distintos += img != antes
                    antes = img
                    p.stdin.write(_b64(img))
                    if progreso and k % 12 == 0:
                        progreso(0.15 + 0.8 * k / n, "imagen")
            finally:
                try:
                    p.stdin.close()
                except OSError:
                    pass
                p.wait(120)
        finally:
            nav.close()
    if distintos < 3:
        raise NoSePudo("la página no se mueve sola, así que no hay qué filmar")
    if p.returncode or not os.path.exists(mudo):
        raise NoSePudo("no pude armar el video")
    # ---- sonido y subtítulos
    audio = animar.build_audio([wavs[i] if i is not None else None for *_, i in tramos], [d for _, _, d, _ in tramos], os.path.join(tmp, "voz.wav"))
    subs, t = [], 0.0
    for _, _, d, i in tramos:
        if i is not None:
            subs += _trozos(esc[i]["texto"], t + 0.1, t + max(1.0, min(d, (voces[i] or d) + 0.2)))
        t += d
    srt = os.path.splitext(salida)[0] + ".srt"
    mus = musica(g["musica"], tmp) if musica and g["musica"] else ""
    cmd = [ff, "-y", "-loglevel", "error", "-i", mudo, "-i", audio]
    if mus:
        cmd += ["-stream_loop", "-1", "-i", mus]
    if subs:
        with open(srt, "w", encoding="utf-8") as f:
            f.write(cine.srt(subs))
        cmd += ["-i", srt]
    voz = "[1:a]aformat=sample_rates=44100:channel_layouts=stereo"
    cmd += ["-filter_complex", f"{voz}[v];[2:a]aformat=sample_rates=44100:channel_layouts=stereo,volume={0.13 if any(voces) else 0.5}[m];[v][m]amix=inputs=2:duration=first:normalize=0,afade=t=out:st={max(0, total - 1.2):.2f}:d=1.2[a]"
            if mus else f"{voz}[a]", "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k"]
    if subs:
        cmd += ["-map", f"{3 if mus else 2}:s", "-c:s", "mov_text", "-metadata:s:s:0", "language=spa"]
    parte = os.path.join(tmp, "listo.mp4")
    r = subprocess.run(cmd + ["-t", f"{total:.2f}", "-movflags", "+faststart", parte], capture_output=True, creationflags=animar._no_window(), timeout=600)
    if r.returncode:
        raise NoSePudo("no pude unir la voz con la imagen")
    import shutil
    shutil.move(parte, salida)
    if progreso:
        progreso(1.0, "listo")
    return {"mp4": salida, "srt": srt if subs else "", "segundos": total, "voz": sum(bool(v) for v in voces), "escenas": len(esc), "musica": bool(mus)}


def _b64(s):
    import base64
    return base64.b64decode(s)


def _trozos(texto, a, b, ancho=84):
    """Los subtítulos de una escena, en trozos de dos líneas como mucho."""
    pal, ls = texto.split(), [""]
    for w in pal:
        if ls[-1] and len(ls[-1]) + len(w) + 1 > ancho:
            ls.append("")
        ls[-1] = (ls[-1] + " " + w).strip()
    tot, out, t = sum(map(len, ls)) or 1, [], a
    for x in ls:
        d = (b - a) * len(x) / tot
        out.append((t, t + d - 0.02, x))
        t += d
    return out


__all__ = ["NoSePudo", "filma", "guion", "linea_de_tiempo", "momento", "segundos_pedidos", "RELOJ", "W", "H", "FPS"]
