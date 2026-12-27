"""12.140: «hazme un documental de un minuto sobre la Expedición Botánica»: fotos de verdad recortadas, papel, sonidos y la voz de Jarvis.

Lee el artículo de Wikipedia, la IA escribe el guion, Jarvis comprueba que las cifras estén en la fuente, busca fotos y películas libres en Wikimedia Commons, la IA con
visión escoge las que sirven y collagepinta.py lo pinta en este equipo. El proyecto queda guardado: «cambia la foto de la toma 3», «quita la toma 4», «pásalo a horizontal».

La lógica está en collage.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import concurrent.futures
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request

import animar
import aula
import collage as CG
import confianza
import explica as EX
import laminas
import perezoso
from nucleo import J

CP = perezoso.lazy("collagepinta", owner=sys.modules[__name__], gname="CP")      # trae OpenCV: al usarse, no al abrir Jarvis

cg140 = {"busy": False, "cancel": False, "pct": 0, "tema": "", "dir": "", "agy": False}
_EXT = (".jpg", ".jpeg", ".png", ".webp", ".heic", ".bmp")


def cg140_dir(*sub):
    return os.path.join(J.settings["output_dir"], "Documentales", *sub)


def _cg_get(url, limit=30_000_000, timeout=30):
    """Solo de Wikimedia, por https, y diciendo quién pregunta (así lo piden)."""
    if not re.match(r"^https://(?:commons|upload|thumb)\.wikimedia\.org/", url):
        raise ValueError("esa dirección no es de Wikimedia")
    req = urllib.request.Request(url, headers={"User-Agent": f"Jarvis/{J.VERSION} (https://github.com/zaiddia/Jarvis)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read(limit + 1)
    if len(data) > limit:
        raise ValueError("el archivo es demasiado grande")
    return data


def _cg_corta():
    if cg140["cancel"]:
        raise RuntimeError("cancelado")


# ============================================================================ DE DÓNDE SALE EL TEXTO
def cg140_fuente(tema):
    """El artículo de Wikipedia que de verdad trata del tema. → {"titulo", "url", "texto", "fotos"} o None."""
    palabras = {w[:6] for w in EX.norm(tema).split() if len(w) > 3}
    for url in (EX.url_titulo(tema), EX.url_texto(tema)):
        try:
            ps = ((json.loads(J._get_text(url)).get("query") or {}).get("pages") or [{}])[0]
        except Exception as e:                              # noqa: BLE001
            J.log_terminal(f"Documental: Wikipedia no respondió ({str(e)[:80]}).", "AVISO")
            return None
        txt = ps.get("extract") or ""
        if len(txt) < 400 or "disambiguation" in (ps.get("pageprops") or {}):
            continue
        cab = {w[:6] for w in EX.norm(ps["title"] + " " + txt[:1500]).split()}
        if palabras and len(palabras & cab) * 2 < len(palabras):
            continue                                         # la búsqueda trajo otra cosa
        limpio, _ = confianza.scan(re.split(r"\n==+ *(?:V[eé]ase tambi[eé]n|Referencias|Bibliograf[ií]a|Enlaces externos|Notas) *==+", txt)[0])
        f = {"titulo": ps["title"], "url": ps.get("fullurl") or "", "texto": limpio, "fotos": []}
        try:
            fs = (json.loads(J._get_text(EX.url_fotos(ps["title"]))).get("query") or {}).get("pages") or []
            f["fotos"] = [x for x in EX.fotos(fs, [], ps["title"], 40) if not CG._NO.search(EX.norm(x["pie"]))][:18]
        except Exception:                                    # noqa: BLE001 (sin las fotos del artículo: se buscan en Commons)
            pass
        return f
    return None


def _cg_mias():
    d = cg140_dir("Mis fotos")
    os.makedirs(d, exist_ok=True)
    fs = sorted(p for p in glob.glob(os.path.join(d, "*")) if p.lower().endswith(_EXT))[:24]
    return [{"ruta": p, "pie": re.sub(r"[_-]+", " ", os.path.splitext(os.path.basename(p))[0]).strip(), "autor": "", "licencia": "", "mia": True} for p in fs]


# ============================================================================ GUION
def cg140_guion(o, fuente, mias):
    g = aula.grade_of(o["curso"]) if o.get("curso") else None
    texto, fotos = (fuente["texto"], fuente["fotos"]) if fuente else ("", [])

    def pide(aviso=""):
        raw = J.ai_chat([{"role": "user", "content": CG.prompt(o["tema"], texto, fotos, g or "", o["segundos"], o["estilo"], mias, aviso, o.get("ia", ""))}], json_mode=True, max_tokens=7000)
        return CG.limpia(J._extract_json(raw), o["estilo"])
    gu = pide()
    mal = CG.sin_respaldo(gu["tomas"], texto)
    if mal:                                                  # una segunda oportunidad, diciéndole cuáles
        _cg_corta()
        J.log_terminal("Documental: estas cifras no están en la fuente y las devuelvo: " + ", ".join(f"{n} (toma {i})" for i, n in mal), "DOCUMENTAL")
        try:
            otra = pide("OJO: en tu intento anterior pusiste estas cifras que NO están en el artículo: " + ", ".join(sorted({n for _, n in mal})) + ". No las uses; cuenta esas tomas de otra manera.")
            if len(CG.sin_respaldo(otra["tomas"], texto)) < len(mal):
                gu = otra
        except (ValueError, J.AIError):
            pass
        mal = CG.sin_respaldo(gu["tomas"], texto)
        for i, n in mal:                                     # lo que siga sin respaldo no sale en letras gigantes
            c = gu["tomas"][i - 1]
            if c["tipo"] == "cifra":
                c.update(tipo="idea", texto=" ".join(c["narracion"].split()[:9]), clave="")
                c.pop("cifra", None)
    gu["dudas"] = sorted({n for _, n in CG.sin_respaldo(gu["tomas"], texto)})
    return gu


# ============================================================================ FOTOS
def _cg_busca(q, video=False):
    for x in [q] + CG.corta_busqueda(q):
        _cg_corta()
        try:
            r = CG.lee(json.loads(_cg_get(CG.url_videos(x) if video else CG.url_fotos(x), 4_000_000)), x, video)
        except (OSError, ValueError) as e:
            J.log_terminal(f"Documental: Commons no respondió a «{x}» ({str(e)[:80]}).", "AVISO")
            continue
        if r:
            return r
    return []


def _cg_ojo(tema, pedidos, minis):
    """La IA con visión escoge. pedidos: [(clave, búsqueda, [números])], minis: {número: RGB}. → ({clave: número}, {no}) o ({}, set()) si no hay quién mire."""
    import numpy as np
    from PIL import Image
    if not minis or not J._vision_cfg()[0]:
        return {}, set()
    ns = sorted(minis)
    col, lado = 6, 210
    s = np.full(((len(ns) + col - 1) // col * (lado + 6) + 6, col * (lado + 6) + 6, 3), 30, np.uint8)
    for k, n in enumerate(ns):
        y, x = 6 + k // col * (lado + 6), 6 + k % col * (lado + 6)
        s[y:y + lado, x:x + lado] = CP.cubre(minis[n], lado, lado)
        t = CP.letrero(str(n), "letra", (255, 255, 255), 80, 40, 30, lineas=1, borde=3, cborde=(0, 0, 0))
        a = t[..., 3:].astype(np.float32) / 255
        z = s[y:y + t.shape[0], x:x + t.shape[1]]
        z[:] = (z * (1 - a) + t[..., :3] * a).astype(np.uint8)
    fd, ruta = tempfile.mkstemp(suffix=".jpg")
    os.close(fd)
    try:
        Image.fromarray(s).save(ruta, quality=86)
        d = J._vision_json(CG.prompt_ojo(tema, [(i + 1, q, c) for i, (_, q, c) in enumerate(pedidos)]), ruta)
    except Exception as e:                                   # noqa: BLE001 (sin visión: quedan las mejor clasificadas)
        J.log_terminal(f"Documental: no pude mirar las fotos antes de usarlas ({str(e)[:90]}).", "AVISO")
        return {}, set()
    finally:
        os.remove(ruta)
    ent = lambda v: int(v) if str(v).strip().isdigit() else -1      # noqa: E731
    d = d if isinstance(d, dict) else {}
    el = d.get("elige") if isinstance(d.get("elige"), dict) else {}
    no = {ent(x) for x in (d.get("no") if isinstance(d.get("no"), list) else [])}
    out = {}
    for i, (clave, _, c) in enumerate(pedidos):
        v = ent(el.get(str(i + 1), -1))
        if v == 0 or v in c:
            out[clave] = v
    return out, no


def cg140_fotos(gu, fuente, mias, carpeta, solo=None):
    """Busca, escoge y baja las fotos de cada toma. Deja en cada toma c["usa"] = [{"archivo", "pie", "autor", "licencia", …}]. → True si la IA las miró."""
    fotos = fuente["fotos"] if fuente else []
    ya = {f.get("id") or f.get("url") for c in gu["tomas"] for f in c.get("usa") or []}
    os.makedirs(os.path.join(carpeta, "fotos"), exist_ok=True)
    faltan, cand, minis, pedidos, num = [], {}, {}, [], 0
    for i, c in enumerate(gu["tomas"]):
        if solo is not None and i != solo:
            continue
        c["usa"] = [None] * len(c.get("fotos") or [])
        if c["tipo"] == "archivo":
            c["usa"] = []
            continue
        for k, f in enumerate(c.get("fotos") or []):
            m = re.fullmatch(r"([AM])\s?(\d{1,2})", f["q"].strip(), re.I)
            lista = mias if m and m.group(1).upper() == "M" else fotos
            x = lista[int(m.group(2)) - 1] if m and 0 < int(m.group(2)) <= len(lista) else None
            if x is not None and (x.get("url") or x.get("ruta")) not in ya:
                ya.add(x.get("url") or x.get("ruta"))
                c["usa"][k] = dict(x)
            else:
                faltan.append((i, k, (x["pie"] if x else c.get("detalle") or c["narracion"])[:80] if m else f["q"]))
    for i, k, q in faltan:
        r = [x for x in _cg_busca(q) if x["id"] not in ya][:4]
        if r:
            cand[(i, k)] = []
            for x in r[:3]:
                num += 1
                cand[(i, k)].append((num, x))
            pedidos.append(((i, k), q, [n for n, _ in cand[(i, k)]]))
        cg140["pct"] = min(24, cg140["pct"] + 1)

    def mini(par):
        n, x = par
        try:
            return n, _cg_abre(_cg_get(x["mini"], 6_000_000), 400)
        except Exception:                                    # noqa: BLE001
            return n, None
    with concurrent.futures.ThreadPoolExecutor(3) as ex:
        for n, im in ex.map(mini, [p for v in cand.values() for p in v]):
            if im is not None:
                minis[n] = im
    # las del artículo que escogió por el pie de foto también se miran (que no haya sorpresas en el salón)
    revisa = {}
    for i, c in enumerate(gu["tomas"]):
        for k, x in enumerate(c.get("usa") or []):
            if x and not x.get("mia") and not x.get("archivo"):
                num += 1
                revisa[(i, k)] = num
                n, im = mini((num, {"mini": re.sub(r"/\d+px-", "/330px-", x["url"])}))
                if im is not None:
                    minis[num] = im
                pedidos.append(((i, k), x["pie"][:80], [num]))
    _cg_corta()
    miro, eli, no = False, {}, set()
    claves = sorted(minis)
    for a in range(0, len(claves), 36):
        parte = {n: minis[n] for n in claves[a:a + 36]}
        e, z = _cg_ojo(gu["titulo"], [(c, q, [n for n in ns if n in parte]) for c, q, ns in pedidos if any(n in parte for n in ns)], parte)
        eli.update(e)
        no |= z
        miro = miro or bool(e)
    for clave, n in revisa.items():
        if n in no:
            gu["tomas"][clave[0]]["usa"][clave[1]] = None
    for (i, k), v in cand.items():
        v = [(n, x) for n, x in v if n not in no and x["id"] not in ya]
        n = eli.get((i, k), -1)
        x = next((x for m, x in v if m == n), None) if n > 0 else (v[0][1] if v and n < 0 else None)
        if x:
            ya.add(x["id"])
            gu["tomas"][i]["usa"][k] = dict(x)
    for i, c in enumerate(gu["tomas"]):                      # bajar las elegidas
        if "usa" not in c or (solo is not None and i != solo):
            continue
        listas = []
        for k, x in enumerate(c["usa"]):
            _cg_corta()
            if not x:
                continue
            try:
                dst = os.path.join("fotos", f"toma{i + 1}_{k + 1}_{int(time.time() * 1000) % 100000}.jpg")
                if x.get("ruta"):
                    im = CP.abre(x["ruta"])
                else:
                    im = _cg_abre(_cg_get(x["url"]), 1600)
                from PIL import Image
                Image.fromarray(im).save(os.path.join(carpeta, dst), quality=92)
                f = {q: x.get(q, "") for q in ("url", "autor", "licencia", "pagina", "id", "mia")}
                listas.append(dict(f, archivo=dst.replace(os.sep, "/"), pie=(c["fotos"][k].get("pie") if k < len(c["fotos"]) else "") or ""))
            except Exception as e:                           # noqa: BLE001 (esa toma se cuenta de otra forma)
                J.log_terminal(f"Documental: no pude bajar una foto de la toma {i + 1} ({str(e)[:80]}).", "AVISO")
        c["usa"] = listas
    return miro


def _cg_pinta_ia(pedido, formato, estado):
    """Una imagen de Antigravity o, si no puede, del generador de Jarvis. → (RGB, quién la hizo) o (None, "")."""
    if J.gy133_riesgos(pedido, []):
        J.log_terminal("Documental: una escena nombraba a un estudiante y no la mandé a ninguna IA de imágenes.", "AVISO")
        return None, ""
    if estado["agy"] and J.gy133_exe() and not J.gy133["on"]:
        tmp = tempfile.mkdtemp(prefix="jarvis_escena_")
        cg140["agy"] = True
        try:
            r = J.gy133_run(pedido, aparte=tmp)
            fs = [f for f in r["archivos"] if f.lower().endswith(_EXT)]
            if fs:
                return CP.abre(fs[-1]), "Antigravity"
            J.log_terminal("Documental: Antigravity no entregó la imagen.", "AVISO")
        except (ValueError, OSError) as e:
            J.log_terminal(f"Documental: Antigravity no pudo con una imagen ({str(e)[:120]}).", "AVISO")
        finally:
            cg140["agy"] = False
            shutil.rmtree(tmp, ignore_errors=True)
        estado["agy"] = False                                # si falló una vez (casi siempre el cupo), no insistir en este video
    _cg_corta()
    if estado["otro"]:
        tmp = tempfile.mkdtemp(prefix="jarvis_escena_")
        try:
            return CP.abre(J.make_image(pedido, folder=tmp, estilo="realista", formato="3:4" if formato == "vertical" else "16:9")), "Jarvis"
        except (RuntimeError, OSError, ValueError) as e:
            J.log_terminal(f"Documental: mi generador no pudo con una imagen ({str(e)[:120]}).", "AVISO")
            estado["otro"] = False
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return None, ""


def cg140_recrea(tomas, cuales, tema, formato, carpeta, que=""):
    """12.142: pinta con IA las escenas que no tienen foto y las deja marcadas («Recreación con IA»). → cuántas hizo."""
    from PIL import Image
    estado, hechas = {"agy": True, "otro": True}, 0
    os.makedirs(os.path.join(carpeta, "fotos"), exist_ok=True)
    for i in cuales:
        _cg_corta()
        if not (estado["agy"] or estado["otro"]):
            break
        c = tomas[i]
        im, quien = _cg_pinta_ia(CG.pedido_imagen(c, tema, formato, que), formato, estado)
        if im is None:
            continue
        dst = f"fotos/toma{i + 1}_ia_{int(time.time() * 1000) % 1000000}.jpg"
        Image.fromarray(im).save(os.path.join(carpeta, dst), quality=92)
        c["usa"] = [{"archivo": dst, "ia": quien, "pie": ""}]
        hechas += 1
    return hechas


def _cg_abre(data, lado):
    fd, r = tempfile.mkstemp(suffix=".img")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        return CP.abre(r, lado)
    finally:
        os.remove(r)


def _cg_clip(c, i, carpeta):
    """Cinco segundos de una película libre de Commons, sin bajarla entera. → [cuadros RGB] y su crédito en c["usa"]."""
    import numpy as np
    import imageio_ffmpeg
    q = (c.get("fotos") or [{"q": ""}])[0]["q"]
    ff = animar.ffmpeg_exe() or imageio_ffmpeg.get_ffmpeg_exe()
    for x in _cg_busca(q, True)[:3] if q else []:
        _cg_corta()
        dst = os.path.join("fotos", f"toma{i + 1}.mp4")
        cmd = [ff, "-y", "-loglevel", "error", "-nostdin", "-protocol_whitelist", "https,tls,tcp,crypto,file,pipe", "-user_agent", f"Jarvis/{J.VERSION} (https://github.com/zaiddia/Jarvis)", "-ss", f"{max(0.0, x['dura'] * .3 - 1):.1f}", "-i", x["url"],
               "-t", "5", "-an", "-vf", "scale=960:-2,fps=10", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", os.path.join(carpeta, dst)]
        try:
            subprocess.run(cmd, check=True, capture_output=True, timeout=75, creationflags=animar._no_window())
            fs = _cg_cuadros(os.path.join(carpeta, dst))
        except (subprocess.SubprocessError, OSError) as e:
            J.log_terminal(f"Documental: no pude traer una película ({str(e)[:60]}).", "AVISO")
            continue
        if len(fs) >= 10 and float(np.mean([f.std() for f in fs[::5]])) > 12:
            c["usa"] = [dict({k: x.get(k, "") for k in ("url", "autor", "licencia", "pagina", "id")}, archivo=dst.replace(os.sep, "/"), pie="", video=True)]
            return fs
    return []


def _cg_cuadros(ruta):
    import cv2
    v, out = cv2.VideoCapture(ruta), []
    while len(out) < 60:
        ok, f = v.read()
        if not ok:
            break
        out.append(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))
    v.release()
    return out


# ============================================================================ MAPA
def cg140_mapa(lugares):
    """Los contornos de los lugares y de lo que tienen alrededor (Natural Earth, viene con Jarvis). → {"marco", "lugares", "nombre"} o None."""
    import numpy as np
    for base in ("departamentos", "paises"):
        ids = []
        for q in lugares:
            i = laminas._nombres(base).get(EX.norm(q))
            if i and i not in ids:
                ids.append(i)
        if len(ids) < len(lugares) or not ids:
            continue
        d = laminas.datos()[base]
        lat = [x["c"][1] for x in d if x["id"] in ids]
        k = max(.35, float(np.cos(np.radians(sum(lat) / len(lat)))))
        an = lambda x: [np.array(p[0], np.float32) * (k, -1) for p in x["p"]]      # noqa: E731
        return {"marco": [an(x) for x in d], "lugares": [an(x) for x in d if x["id"] in ids], "nombre": ", ".join(laminas.nombre(i, base) for i in ids)}
    return None


# ============================================================================ ARMAR
def _cg_guarda(p, carpeta):
    tmp = os.path.join(carpeta, "proyecto.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(p, f, ensure_ascii=False, indent=1)
    os.replace(tmp, os.path.join(carpeta, "proyecto.json"))


def cg140_ultimo():
    if cg140["dir"] and os.path.exists(os.path.join(cg140["dir"], "proyecto.json")):
        return cg140["dir"]
    fs = sorted(glob.glob(os.path.join(cg140_dir(), "*", "proyecto.json")), key=os.path.getmtime)
    return os.path.dirname(fs[-1]) if fs else ""


def cg140_pinta(p, carpeta, clips=None):
    """El proyecto guardado → MP4. No sale a internet: usa las fotos de su carpeta (la voz sí puede ser la de Edge)."""
    CP.carga_tijera(os.path.dirname(J.get_resource_path(os.path.join("recursos", "vision", "LICENCIAS.txt"))))
    tomas, usadas = [], []
    for i, c in enumerate(p["tomas"]):
        d = {k: v for k, v in c.items() if k not in ("fotos", "usa")}
        d["_imgs"] = []
        for f in c.get("usa") or []:
            r = os.path.normpath(os.path.join(carpeta, f["archivo"]))
            if not r.startswith(os.path.normpath(carpeta) + os.sep) or not os.path.exists(r):
                continue
            if f.get("video"):
                d["_clip"] = (clips or {}).get(i) or _cg_cuadros(r)
            else:
                d["_imgs"].append({"rgb": CP.abre(r), "pie": f.get("pie", ""), "ia": f.get("ia", "")})
            usadas.append((i + 1, f))
        if c["tipo"] == "mapa":
            d["_mapa"] = cg140_mapa(c.get("lugares") or [])
        tomas.append(d)
    ls = CG.creditos(p.get("fuente"), usadas) + [f"Hecho con Jarvis{' por ' + J.settings['aula_docente'] if J.settings.get('aula_docente') else ''}"]
    tomas.append({"tipo": "creditos", "texto": "Fuentes y fotos" if usadas or p.get("fuente") else "Fin", "lineas": ls, "narracion": "", "minimo": min(7.0, 2.6 + .35 * len(ls))})
    p["version"] = p.get("version", 0) + 1
    out = os.path.join(carpeta, p["nombre"] + (f" v{p['version']}" if p["version"] > 1 else "") + ".mp4")
    tmp = tempfile.mkdtemp(prefix="jarvis_documental_")

    def prog(x, _etapa):
        cg140["pct"] = 25 + int(75 * x)
    try:
        r = CP.pinta({"titulo": p["titulo"], "look": p["look"], "formato": p["formato"], "tomas": tomas}, out, synth=J._synth, progreso=prog, cancela=lambda: cg140["cancel"], tmp=tmp, subtitulos=p.get("subtitulos", True),
                     musica=p.get("musica", True))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    with open(os.path.join(carpeta, "Créditos.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(CG.creditos(p.get("fuente"), usadas)) + "\n\n" + (p.get("fuente") or {}).get("url", "") + "\n" + "\n".join(f"Toma {t}: {x.get('pagina') or x.get('url')}" for t, x in usadas if not x.get("mia") and not x.get("ia")) + "\n")
    p["mp4"], p["hoja"] = os.path.basename(out), os.path.basename(r["hoja"]) if r["hoja"] else ""
    _cg_guarda(p, carpeta)
    return r


def cg140_hace(o):
    """De la orden al video. → (resultado, proyecto, carpeta, dudas)."""
    mias = _cg_mias() if o["mias"] else []
    fuente = cg140_fuente(o["tema"]) if o["tema"] and not J.is_offline() else None
    cg140["pct"] = 4
    _cg_corta()
    gu = cg140_guion(o, fuente, mias)
    cg140["pct"] = 12
    nombre = animar.safe_name(gu["titulo"])
    carpeta = cg140_dir(nombre + time.strftime(" %Y-%m-%d %H%M%S"))
    os.makedirs(carpeta, exist_ok=True)
    try:
        miro = cg140_fotos(gu, fuente, mias, carpeta)
        clips = {}
        for i, c in enumerate(gu["tomas"]):
            if c["tipo"] == "archivo":
                clips[i] = _cg_clip(c, i, carpeta)
                if not clips[i]:                             # no hubo película: una foto de lo mismo
                    c["tipo"] = "foto"
                    cg140_fotos(gu, fuente, mias, carpeta, solo=i)
        if not J.is_offline():
            cg140_recrea(gu["tomas"], CG.por_recrear(gu["tomas"], o.get("ia", "")), o["tema"], o["formato"], carpeta)
        p = {"nombre": nombre, "titulo": gu["titulo"], "tema": o["tema"], "look": gu["look"], "formato": o["formato"], "subtitulos": o["subtitulos"], "musica": o["musica"], "tomas": gu["tomas"], "miro": miro,
             "fuente": {"titulo": fuente["titulo"], "url": fuente["url"]} if fuente else None}
        r = cg140_pinta(p, carpeta, clips)
    except BaseException:
        if not glob.glob(os.path.join(carpeta, "*.mp4")):
            shutil.rmtree(carpeta, ignore_errors=True)       # no dejar carpetas a medias
        raise
    cg140["dir"] = carpeta
    return r, p, carpeta, gu["dudas"]


def _cg_entrega(r, p, dudas=(), cambio=False):
    J.generated_files.add(r["mp4"])
    J.video_job["last"] = J.share_video(r["mp4"], p["titulo"])
    J._open_doc(r["mp4"])
    m, s = divmod(int(r["segundos"]), 60)
    dura = (f"{m} min " if m else "") + f"{s} s"
    ia = sum(bool(f.get("ia")) for c in p["tomas"] for f in c.get("usa") or [])
    n = sum(len(c.get("usa") or []) for c in p["tomas"]) - ia
    if cambio:
        J.notify(f"Listo el cambio en «{p['titulo']}» ({dura}). La versión anterior sigue en la carpeta.", "DOCUMENTAL")
        return
    msg = f"Listo el documental «{p['titulo']}»: {dura}, {r['tomas'] - 1} tomas y {n} foto{'s' if n != 1 else ''} real{'es' if n != 1 else ''}" + ("" if r["voz"] else ", sin voz porque no hubo motor de voz (lleva subtítulos)") + ". "
    if ia:
        msg += f"{ia} escena{'s son' if ia > 1 else ' es'} de IA y lleva{'n' if ia > 1 else ''} el letrero «Recreación con IA». "
    if p.get("fuente"):
        msg += f"El guion sale del artículo «{p['fuente']['titulo']}» de Wikipedia y los créditos van al final. "
    else:
        msg += "No encontré un artículo que lo respalde: revise los datos antes de mostrarlo. "
    if dudas:
        msg += "Estas cifras no las encontré en la fuente, revíselas: " + ", ".join(dudas[:6]) + ". "
    if n and not p.get("miro") and any(not f.get("mia") and not f.get("ia") for c in p["tomas"] for f in c.get("usa") or []):
        msg += "Sin IA con visión no pude mirar las fotos: véalo antes de proyectarlo. "
    J.notify(msg + "Puede decirme «cambia la foto de la toma 3», «quita la toma 4» o «muestra el QR del documental».", "DOCUMENTAL")


def _cg_trabaja(etiqueta, tema, fn):
    cg140.update(busy=True, cancel=False, pct=0, tema=tema)

    def work():
        try:
            fn()
        except J.AIError as e:
            J.notify(J.ai_error_reply(e), "DOCUMENTAL")
        except Exception as e:                               # noqa: BLE001
            if cg140["cancel"]:
                J.notify("Cancelé el documental.", "DOCUMENTAL")
            else:
                J.note_error("DOCUMENTAL", e)
                J.notify(f"No pude hacer el documental: {str(getattr(e, 'why', e))[:180]}.", "DOCUMENTAL")
        finally:
            cg140["busy"] = False
    J.start_job(etiqueta, work, "documental")


# ============================================================================ VOZ
def collage140_voice(text, t):
    o = CG.orden(text) or CG.orden(t)
    if not o:
        return False
    op = o["op"]
    if op in ("estado", "cancela") and not cg140["busy"]:
        if op == "cancela":
            return False
        J.reply("Ahora no estoy haciendo ningún documental.", "DOCUMENTAL")
        return True
    if op == "estado":
        J.reply(f"Voy en el {cg140['pct']} % del documental «{cg140['tema']}».", "DOCUMENTAL")
        return True
    if op == "cancela":
        cg140["cancel"] = True
        if cg140["agy"]:
            J.gy133_stop()
        J.reply("Cancelo el documental.", "DOCUMENTAL")
        return True
    if op == "mias":
        os.makedirs(cg140_dir("Mis fotos"), exist_ok=True)
        J._open_doc(cg140_dir("Mis fotos"))
        J.reply("Esta es la carpeta. Ponga ahí sus fotos con un nombre que diga qué muestran («salida al río.jpg») y pídame «un documental con mis fotos sobre la salida al río».", "DOCUMENTAL")
        return True
    if op == "nuevo":
        return _cg_nuevo(o)
    d = cg140_ultimo()
    if not d:
        if op in ("foto", "quita", "texto", "recrea") and "documental" not in t:
            return False
        J.reply("Todavía no hay ningún documental. Dígame, por ejemplo, «hazme un documental sobre la Expedición Botánica».", "DOCUMENTAL")
        return True
    try:
        with open(os.path.join(d, "proyecto.json"), encoding="utf-8") as f:
            p = json.load(f)
    except (OSError, ValueError):
        J.reply("El proyecto del documental está dañado; toca hacerlo de nuevo.", "DOCUMENTAL")
        return True
    if op == "abre":
        J._open_doc(os.path.join(d, p.get("mp4") or ""))
        J.reply(f"Abro el documental «{p['titulo']}».", "DOCUMENTAL")
        return True
    if op == "tomas":
        J._open_doc(os.path.join(d, p.get("hoja") or ""))
        J.reply(f"Estas son las {len(p['tomas'])} tomas numeradas y, al final, los créditos. Dígame «cambia la foto de la toma 3 por una de…» o «quita la toma 4».", "DOCUMENTAL")
        return True
    if op == "qr":
        J.video_job["last"] = J.share_video(os.path.join(d, p.get("mp4") or ""), p["titulo"])
        return J.video_qr_voice("muestra el qr del video", "muestra el qr del video")
    return _cg_cambia(o, p, d)


def _cg_nuevo(o):
    if cg140["busy"]:
        J.reply(f"Ya estoy haciendo el documental «{cg140['tema']}» (va en el {cg140['pct']} %). Le aviso al terminar.", "DOCUMENTAL")
        return True
    if o["mias"] and not _cg_mias():
        J._open_doc(cg140_dir("Mis fotos"))
        J.reply("La carpeta «Mis fotos» está vacía; se la abrí. Ponga ahí las fotos con un nombre que diga qué muestran y vuelva a pedírmelo.", "DOCUMENTAL")
        return True
    if not o["tema"]:
        J.reply("¿Sobre qué hago el documental? Por ejemplo: «hazme un documental de un minuto sobre la Expedición Botánica».", "DOCUMENTAL")
        return True
    if J.state.get("ai") != "ok":
        J.reply("Para escribir el guion del documental necesito la IA conectada.", "DOCUMENTAL")
        return True
    if not animar.ffmpeg_exe():
        J.reply("Me falta el componente de video. Actualice Jarvis o ejecute instalar.bat (instala imageio-ffmpeg).", "DOCUMENTAL")
        return True
    if o["curso"]:
        o["curso"] = J._resolve_course(o["curso"]) or o["curso"]
    J.reply(f"Hago el documental sobre «{o['tema']}»: unos {o['segundos']} segundos, en {o['formato']}, con " + ("sus fotos" if o["mias"] else "fotos reales de licencia libre") + (" y escenas pintadas con IA" if o["ia"] == "si" else "") + " y mi voz. Tarda unos minutos y le aviso.", "DOCUMENTAL")

    def fn():
        r, p, _, dudas = cg140_hace(o)
        _cg_entrega(r, p, dudas)
    _cg_trabaja("Haciendo el documental", o["tema"], fn)
    return True


def _cg_cambia(o, p, d):
    op, n = o["op"], o.get("toma", 0)
    if cg140["busy"]:
        J.reply(f"Estoy trabajando en «{cg140['tema']}» (va en el {cg140['pct']} %). Cuando termine hago el cambio.", "DOCUMENTAL")
        return True
    if n and not 1 <= n <= len(p["tomas"]):
        J.reply(f"El documental tiene {len(p['tomas'])} tomas. ¿Cuál cambio?", "DOCUMENTAL")
        return True
    if op == "quita" and (n == 1 or len(p["tomas"]) <= 3):
        J.reply("La primera toma es el título; esa no la quito." if n == 1 else "Le quedan muy pocas tomas; no quito más.", "DOCUMENTAL")
        return True
    c = p["tomas"][n - 1] if n else None
    if op in ("foto", "recrea"):
        if J.is_offline():
            J.reply("Para eso necesito internet.", "DOCUMENTAL")
            return True
        if op == "foto" and c["tipo"] in ("cifra", "mapa", "idea") and not o["que"]:
            J.reply(f"La toma {n} no lleva foto. Si quiere una, dígame de qué: «cambia la foto de la toma {n} por una de…».", "DOCUMENTAL")
            return True
    di = {"foto": f"Cambio la foto de la toma {n}", "recrea": f"Pido la imagen de la toma {n}, que llevará el letrero «Recreación con IA»,", "quita": f"Quito la toma {n}", "texto": f"Cambio lo que digo en la toma {n}", "estilo": f"Lo paso al estilo {o.get('estilo')}", "forma": f"Lo paso a {o.get('formato')}"}[op]
    J.reply(di + " y lo vuelvo a armar. Le aviso.", "DOCUMENTAL")

    def fn():
        if op == "foto":
            viejas = c.get("usa") or []
            if c["tipo"] in ("cifra", "mapa", "idea", "archivo"):
                c["tipo"] = "foto"
            q = o["que"] or next((f["q"] for f in c.get("fotos") or [] if not re.fullmatch(r"[AM]\s?\d+", f["q"])), "") or viejas and viejas[0].get("id", "").split(":")[-1].rsplit(".", 1)[0] or c.get("detalle") or p["tema"]
            c["fotos"] = [{"q": q, "pie": (c.get("fotos") or [{}])[0].get("pie", "")}]
            fuera = {"tipo": "idea", "usa": viejas}          # la de antes cuenta como usada: no vuelve a salir
            gu = {"titulo": p["titulo"], "tomas": p["tomas"] + [fuera]}
            p["miro"] = cg140_fotos(gu, None, [], d, solo=n - 1) or p.get("miro")
            if not c.get("usa"):
                J.notify(f"No encontré otra foto libre de «{q}»; dejé el documental como estaba.", "DOCUMENTAL")
                return
        elif op == "recrea":
            if not cg140_recrea(p["tomas"], [n - 1], p["tema"] or p["titulo"], p["formato"], d, o["que"]):
                J.notify("Ni Antigravity ni mi generador pudieron con esa imagen; suele ser el cupo. Dejé el documental como estaba.", "DOCUMENTAL")
                return
            if c["tipo"] not in ("titulo", "recorte", "detras", "foto"):
                c["tipo"] = "foto"
        elif op == "quita":
            p["tomas"].pop(n - 1)
        elif op == "texto":
            c["narracion"] = o["que"][:1].upper() + o["que"][1:260]
        elif op == "estilo":
            p["look"] = o["estilo"]
        else:
            p["formato"] = o["formato"]
        r = cg140_pinta(p, d)
        cg140["dir"] = d
        _cg_entrega(r, p, cambio=True)
    _cg_trabaja("Cambiando el documental", p["titulo"], fn)
    return True


__all__ = ["cg140", "cg140_dir", "cg140_fuente", "cg140_guion", "cg140_fotos", "cg140_recrea", "cg140_mapa", "cg140_pinta", "cg140_ultimo", "cg140_hace", "collage140_voice"]
