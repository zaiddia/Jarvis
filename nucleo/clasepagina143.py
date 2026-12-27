"""12.143: «hazme una página sobre las fracciones para 6A»: una página interactiva en un solo archivo, con QR para verla en el celular.

La IA pone el contenido y Jarvis lo dibuja; la lógica está en clasepagina.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import base64
import io
import json
import os
import secrets
import time

import adjuntos
import animar
import aula
import clasepagina as PG
from nucleo import J
from nucleo import collage140 as C140

pg143 = {"busy": False, "publicas": {}}
_O143W = "PÁGINA"


def _fotos143(d):
    """Una foto libre por sección «foto», metida dentro del archivo. La que no aparezca se quita. → créditos."""
    from PIL import Image
    cred, quedan, ya = [], [], set()
    for s in d["secciones"]:
        if s["tipo"] != "foto":
            quedan.append(s)
            continue
        try:
            x = next((q for q in C140._cg_busca(s["busca"]) if q["id"] not in ya), None) if not J.is_offline() else None
            if not x:
                continue
            ya.add(x["id"])
            im = Image.fromarray(C140._cg_abre(C140._cg_get(x["url"]), 1000))
            b = io.BytesIO()
            im.save(b, "JPEG", quality=80, optimize=True)
        except Exception as e:                               # noqa: BLE001  (sin esa foto la página igual sirve)
            J.log_terminal(f"Página: no pude traer una foto ({str(e)[:80]}).", "AVISO")
            continue
        s = dict(s, img="data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode())
        quedan.append(s)
        cred.append(f"Foto «{s['pie'] or s['busca']}»: {x['autor']} · {x['licencia']} · Wikimedia Commons")
    d["secciones"] = quedan
    return cred


def pg143_hace(tema, curso="", material=""):
    """→ (ruta del .html, contenido). ValueError o AIError si no se pudo."""
    g = aula.grade_of(curso) if curso else None
    fuente = None if material or J.is_offline() else C140.cg140_fuente(tema)
    d = PG.limpia(J._extract_json(J.ai_chat([{"role": "user", "content": PG.prompt(tema, g or "", material, fuente["texto"] if fuente else "")}], json_mode=True, max_tokens=9000)))
    C140.cg140["cancel"] = False if not C140.cg140["busy"] else C140.cg140["cancel"]
    cred = ([f"Datos: «{fuente['titulo']}», Wikipedia en español (CC BY-SA 4.0)"] if fuente else []) + _fotos143(d)
    with open(J.get_resource_path(os.path.join("static", "clase", "plantilla.html")), encoding="utf-8") as f:
        pag = PG.html(f.read(), d, cred, J.settings.get("aula_docente") or "")
    carpeta = os.path.join(J.settings["output_dir"], "Páginas")
    os.makedirs(carpeta, exist_ok=True)
    out = os.path.join(carpeta, animar.safe_name(d["titulo"]) + time.strftime(" %Y-%m-%d %H%M%S") + ".html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(pag)
    return out, d


@J.mobile_app.route("/w/<code>", methods=["GET"])
def pagina143(code):
    from flask import abort, send_file
    p = pg143["publicas"].get(str(code))
    if not p or not os.path.exists(p):
        abort(404)
    return send_file(p, mimetype="text/html; charset=utf-8")


@J.app.route("/pagina-qr.png")
def pagina_qr143():
    import qrcode
    from flask import Response, abort, request
    c = request.args.get("c", "")
    if c not in pg143["publicas"]:
        abort(404)
    b = io.BytesIO()
    qrcode.make(J._lan(f"/w/{c}"), box_size=10, border=2).save(b, format="PNG")
    return Response(b.getvalue(), mimetype="image/png", headers={"Cache-Control": "no-store"})


def clasepagina143_voice(text, t):
    o = PG.orden(t)
    if not o:
        return False
    if pg143["busy"]:
        J.reply("Todavía estoy haciendo la página anterior. Te aviso al terminar.", _O143W)
        return True
    if J.state.get("ai") != "ok":
        J.reply("Para escribir la página necesito la IA conectada.", _O143W)
        return True
    mat, nom = "", ""
    if o["material"]:
        its = [i for i in adjuntos.recent(3600, 4) if i["tipo"] not in ("video", "audio", "imagen")]
        if not its:
            J.reply("Sube primero el documento con el clip y repíteme «hazme una página con este documento».", _O143W)
            return True
        nom = ", ".join(i["nombre"] for i in its[-2:])
        mat = "\n\n".join(J.content_for_ai(i, 12000)[0] for i in its[-2:]).strip()
        if len(mat) < 200:
            J.reply("Ese documento no tiene texto que yo pueda leer. Prueba con un Word o un PDF con texto.", _O143W)
            return True
    from collage import _tal_cual
    tema = _tal_cual(text, o["tema"]) if o["tema"] else ""
    curso = (J._resolve_course(o["grado"]) or o["grado"]) if o["grado"] else ""
    J.reply(f"Hago la página {'sobre «' + tema + '»' if tema else 'con «' + nom + '»'}: explicación, actividades y quiz. Te aviso en un par de minutos.", _O143W)

    def work():
        pg143["busy"] = True
        try:
            out, d = pg143_hace(tema, curso, mat)
        except J.AIError as e:
            J.notify(J.ai_error_reply(e), _O143W)
            return
        except (ValueError, OSError, json.JSONDecodeError) as e:
            J.notify(f"No pude hacer la página: {str(e)[:160]}.", _O143W)
            return
        finally:
            pg143["busy"] = False
        J.generated_files.add(out)
        J.ar124.update(hits=[out], t=time.time())
        code = secrets.token_urlsafe(5)
        pg143["publicas"][code] = out
        J._open_doc(out)
        qr = bool(J.mobile.get("server"))
        if qr:
            J._open_projector()
            J.socketio.emit("ticket", {"open": True, "url": J._lan(f"/w/{code}"), "qr": "/pagina-qr.png?c=" + code, "tipo": "video", "tema": "Página · " + d["titulo"], "n": 0})
        J.notify(f"Lista la página «{d['titulo']}», con {len(d['secciones'])} secciones." + (" El QR está en el proyector y funciona en la wifi del salón." if qr else "") +
                 " Es un solo archivo que abre sin internet: puedes mandarlo por WhatsApp o subirlo a Classroom. Quedó en Páginas. Revisa las respuestas del quiz antes de compartirla.", _O143W)
    J.start_job("Haciendo la página de la clase", work, "pagina")
    return True


__all__ = ["pg143", "pg143_hace", "clasepagina143_voice"]
