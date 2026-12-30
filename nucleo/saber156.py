"""12.156: «muéstrame el mapa de lo que sabes»: todo lo que Jarvis recuerda, conectado, para corregirlo o borrarlo tocándolo.

No copia nada: lee cada memoria en el momento. Solo se abre en este equipo. La lógica está en sabermapa.py. Los nombres globales de
Jarvis se usan como J.<nombre>.
"""
import aula
import lecciones
import misiones
import perfil
import personas as PE
import sabermapa as SM
import temas
from nucleo import J


def _nodos156():
    N = SM.nodo
    out = [N("pf:" + str(x.get("id")), "ti", perfil.to_second_person(x["texto"]), x["texto"], "Me lo contaste" if not x.get("fuente") else "Lo aprendí conversando", x.get("fecha"), ("corregir", "borrar"))
           for x in perfil.facts[:60]]
    out += [N("lc:" + x["id"], "reglas", x["texto"], x["texto"], "Lo pediste" if x.get("origen") == "tú" else "De una corrección", x.get("fecha"), ("corregir", "borrar")) for x in lecciones.items]
    out += [N("en:" + k, "ensenado", v["frase"], f"Cuando dices «{v['frase']}» hago: {v['orden']}", "Me lo enseñaste", v.get("f"), ("borrar",)) for k, v in list(J.en154().items())[:40]]
    cursos = {}
    for c in aula.data.get("cursos", {}):
        g = c.split(" · ")
        cursos.setdefault(g[0], "cu:" + c)
        out.append(N("cu:" + c, "cursos", c.replace(" · ", " – "), f"{c.replace(' · ', ' – ')}: {len(aula.students(c))} estudiantes en la lista", "Tus listas de curso"))
    for p in PE.data["personas"][:40]:
        pid = "pe:" + p["id"]
        out.append(N(pid, "personas", PE.label(p) if p.get("rel") else p["nombre"], (PE.label(p) if p.get("rel") else p["nombre"]) + (f", de {p['curso']}" if p.get("curso") else ""), "Tus fichas", "", ("ficha",),
                     cursos.get(p.get("curso") or "", "")))
        out += [N(f"he:{p['id']}:{h['id']}", "personas", h["texto"], h["texto"], h["fuente"].capitalize(), h["fecha"], ("corregir", "borrar"), pid) for h in p["hechos"][-8:]]
    out += [N("te:" + x["q"], "temas", x["q"], f"Sigo las noticias sobre {x['q']}", "Lo pediste", x.get("t"), ("borrar",)) for x in temas.data["temas"]]
    out += [N("bi:" + d["id"], "biblioteca", d["nombre"], f"{d['nombre']}: {d.get('chars', 0) // 1800 + 1} páginas, más o menos", "Lo guardaste", d.get("fecha"), ("borrar",)) for d in J.bib_docs()]
    out += [N("mi:" + m["id"], "metas", m["objetivo"], m["objetivo"], "Misión " + m["estado"], m.get("creada") or m.get("creado")) for m in misiones.data["misiones"] if m["estado"] in ("activa", "pausada")]
    out += [N("ha:" + str(h.get("id") or i), "metas", h.get("nombre") or h.get("que") or "Hábito", h.get("nombre") or h.get("que") or "Hábito", "Tus hábitos", h.get("desde")) for i, h in enumerate(J.hb129_items())]
    return out


def saber156_cambia(a, i, texto=""):
    """→ el mensaje. Borra o corrige en la memoria de donde salió."""
    k, _, r = str(i).partition(":")
    texto = " ".join(str(texto or "").split())[:300]
    if a == "corregir":
        if len(texto) < 3:
            return "Escribe cómo debe quedar."
        if k == "pf":
            f = next((x for x in perfil.facts if str(x.get("id")) == r), None)
            if f:
                f["texto"] = texto
                perfil.save()
                return "Corregido."
        elif k == "lc":
            f = next((x for x in lecciones.items if x["id"] == r), None)
            if f:
                f["texto"] = texto
                lecciones.save()
                return "Corregido."
        elif k == "he":
            p, _, h = r.partition(":")
            if PE.edit(p, h, texto):
                return "Corregido."
        return "Ese dato ya no está."
    ok = False
    if k == "pf":
        f = next((x for x in perfil.facts if str(x.get("id")) == r), None)
        if f:
            perfil.facts.remove(f)
            perfil.save()
            ok = True
    elif k == "lc":
        ok = lecciones.delete(r)
    elif k == "en":
        ok = bool(J.en154_quita(r))
    elif k == "he":
        p, _, h = r.partition(":")
        ok = bool(PE.edit(p, h, None))
    elif k == "te":
        ok = bool(temas.quita(r))
    elif k == "bi":
        ok = bool(J.bib_remove(r))
    return "Borrado: ya no lo recuerdo." if ok else "Ese dato ya no está."


@J.app.route("/lo-que-se")
def saber156_page():
    from flask import abort, render_template, request
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)
    return render_template("saber156.html", version=J.VERSION)


@J.socketio.on("saber156")
def handle_saber156(data=None):
    d, msg = data or {}, ""
    if J.lk_locked():
        return {"ok": False, "msg": "Jarvis está bloqueado: escribe tu PIN."}
    if d.get("accion") in ("corregir", "borrar"):
        msg = saber156_cambia(d["accion"], d.get("id"), d.get("texto"))
    return dict(SM.arma(_nodos156()), ok=True, msg=msg)


def saber156_voice(text, t):
    if not SM.pide(J.normalize(text)):
        return False
    if getattr(J._tl, "remote", False):
        J.reply("El mapa de lo que sé solo se abre en el computador.", "MEMORIA")
        return True
    J.open_window("/lo-que-se", "Lo que sé")
    J.reply("Te abrí el mapa de lo que sé. Toca un punto para ver de dónde salió, corregirlo o borrarlo.", "MEMORIA")
    return True


__all__ = ["saber156_cambia", "saber156_page", "handle_saber156", "saber156_voice"]
