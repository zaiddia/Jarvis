"""12.161: «hazme una presentación animada sobre el ciclo del agua para 7A»: a pantalla completa, en un solo archivo.

La lógica está en animadeck.py y el dibujo en static/clase/presenta.html. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import base64
import io
import json
import os
import time

import adjuntos
import animadeck as D
import animar
import aula
from collage import _tal_cual
from nucleo import J
from nucleo import collage140 as C140

pr161 = {"busy": False}
_O161pr = "PRESENTACIÓN"


def _fotos161(d):
    """Una foto libre de Wikimedia Commons por lámina «foto», metida en el archivo. La que no aparezca se quita. → créditos."""
    from PIL import Image
    cred, quedan, ya = [], [], set()
    for s in d["laminas"]:
        if s["tipo"] != "foto":
            quedan.append(s)
            continue
        try:
            x = next((q for q in C140._cg_busca(s["busca"]) if q["id"] not in ya), None) if not J.is_offline() else None
            if not x:
                continue
            ya.add(x["id"])
            b = io.BytesIO()
            Image.fromarray(C140._cg_abre(C140._cg_get(x["url"]), 1600)).save(b, "JPEG", quality=82, optimize=True)
        except Exception as e:                               # noqa: BLE001  (sin esa foto la presentación igual sirve)
            J.log_terminal(f"Presentación: no pude traer una foto ({str(e)[:80]}).", "AVISO")
            continue
        quedan.append(dict(s, img="data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()))
        cred.append(f"Foto «{s['titulo'] or s['busca']}»: {x['autor']}, {x['licencia']}, Wikimedia Commons")
    d["laminas"] = quedan
    return cred


def pr161_hace(tema, curso="", material=""):
    """→ (ruta del .html, presentación, avisos). ValueError o AIError si no se pudo."""
    g = aula.grade_of(curso) if curso else None
    fuente = None if material or J.is_offline() else C140.cg140_fuente(tema)
    txt = material or (fuente["texto"] if fuente else "")
    crudo = J._extract_json(J.ai_chat([{"role": "user", "content": D.prompt(tema, g or "", material, fuente["texto"] if fuente else "")}], json_mode=True, max_tokens=8000))
    d, avisos = D.limpia(crudo, txt)
    C140.cg140["cancel"] = False if not C140.cg140["busy"] else C140.cg140["cancel"]
    cred = ([f"Datos: «{fuente['titulo']}», Wikipedia en español (CC BY-SA 4.0)"] if fuente else []) + _fotos161(d)
    with open(J.get_resource_path(os.path.join("static", "clase", "presenta.html")), encoding="utf-8") as f:
        pag = D.html(f.read(), d, cred, J.settings.get("aula_docente") or "")
    carpeta = os.path.join(J.settings["output_dir"], "Presentaciones animadas")
    os.makedirs(carpeta, exist_ok=True)
    out = os.path.join(carpeta, animar.safe_name(d["titulo"]) + time.strftime(" %Y-%m-%d %H%M%S") + ".html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(pag)
    return out, d, avisos


def presenta161_voice(text, t):
    o = D.orden(text)
    if not o:
        return False
    if pr161["busy"]:
        J.reply("Todavía estoy haciendo la presentación anterior. Te aviso al terminar.", _O161pr)
        return True
    if J.state.get("ai") != "ok":
        J.reply("Para escribir la presentación necesito la IA conectada.", _O161pr)
        return True
    if not o["tema"] and not o["material"]:
        J.reply("¿De qué tema? Por ejemplo: «hazme una presentación animada sobre el sistema solar para 7A».", _O161pr)
        return True
    mat, nom = "", ""
    if o["material"]:
        its = [i for i in adjuntos.recent(3600, 4) if i["tipo"] not in ("video", "audio", "imagen")]
        if not its:
            J.reply("Sube primero el documento con el clip y repíteme «hazme una presentación animada con este documento».", _O161pr)
            return True
        nom = ", ".join(i["nombre"] for i in its[-2:])
        mat = "\n\n".join(J.content_for_ai(i, 12000)[0] for i in its[-2:]).strip()
        if len(mat) < 200:
            J.reply("Ese documento no tiene texto que yo pueda leer. Prueba con un Word o un PDF con texto.", _O161pr)
            return True
    tema = _tal_cual(text, o["tema"]) if o["tema"] else ""
    curso = (J._resolve_course(o["grado"]) or o["grado"]) if o["grado"] else ""
    J.reply(f"Hago la presentación animada {'sobre «' + tema + '»' if tema else 'con «' + nom + '»'}. Te la abro en un par de minutos.", _O161pr)

    def work():
        pr161["busy"] = True
        try:
            out, d, avisos = pr161_hace(tema, curso, mat)
        except J.AIError as e:
            J.notify(J.ai_error_reply(e), _O161pr)
            return
        except (ValueError, OSError, json.JSONDecodeError) as e:
            J.notify(f"No pude hacer la presentación: {str(e)[:160]}.", _O161pr)
            return
        finally:
            pr161["busy"] = False
        J.generated_files.add(out)
        J.ar124.update(hits=[out], t=time.time())
        J._open_doc(out)
        quite = f" Quité {avisos[0]}{' y otros datos' if len(avisos) > 1 else ''}, porque no aparecía en la fuente." if avisos else ""
        J.notify(f"Lista la presentación «{d['titulo']}», con {len(d['laminas'])} láminas. Pulsa «Empezar» para verla a pantalla completa; avanza con las flechas o el control, y con N ves tus notas en otra ventana.{quite} "
                 "Es un solo archivo que abre sin internet. Dale una mirada antes de clase.", _O161pr)
    J.start_job("Haciendo la presentación animada", work, "presenta161")
    return True


__all__ = ["pr161", "pr161_hace", "presenta161_voice"]
