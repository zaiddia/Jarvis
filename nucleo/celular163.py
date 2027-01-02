"""12.163: lo que la app 2.5 le pide al PC por el sobre cifrado: las evaluaciones para calificar con la cámara del celular, y su copia de seguridad.

Calificar se hace en el teléfono, sin internet; el PC presta la clave de cada evaluación y recibe lo que marcó cada estudiante, así el
análisis y el refuerzo salen igual que con las fotos. La copia guarda chats, memoria y ajustes del celular cifrados con la protección
de Windows: solo tu usuario, en este equipo, la puede abrir. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import base64
import json
import os
import re
import threading
import time

import examenes
import omr
import secreto
import seguimiento
import sincel as SC
import versiones
from nucleo import J

_lock163 = threading.Lock()
MAX163, TROZO163, GUARDA163 = 40_000_000, 1_500_000, 5     # bytes por copia, por pedazo, y cuántas copias de cada celular
_MARCA163 = b"JVCEL1:"


# ============================================================================ EVALUACIONES
def _ficha163(ex):
    d = {k: ex[k] for k in ("code", "titulo", "curso", "clave", "n_opt", "estudiantes", "cerrado")}
    d["hechos"] = {k: r["nota"] for k, r in ex["resultados"].items()}
    if ex.get("versiones"):
        d["versiones"], d["vmap"] = [{k: v[k] for k in ("v", "orden", "ops")} for v in ex["versiones"]], ex.get("vmap") or {}
    return d


def _nueva163(e):
    """Una evaluación creada en el celular: entra al PC con el mismo código que llevan sus hojas."""
    try:
        code, clave, n_opt = int(e["code"]), [int(x) for x in e["clave"]], int(e["n_opt"])
        est = {str(int(k)): str(v)[:80] for k, v in (e.get("estudiantes") or {}).items()}
    except (KeyError, TypeError, ValueError, AttributeError):
        return "La evaluación llegó incompleta."
    if not (1 <= code <= 0x3FFF and 1 <= len(clave) <= omr.MAX_Q and 2 <= n_opt <= 5 and all(0 <= x < n_opt for x in clave)):
        return "La evaluación llegó con datos que no sirven."
    ya = examenes.get(code)
    if ya:
        return "" if ya["titulo"] == str(e.get("titulo"))[:120] and ya["clave"] == clave else f"En el PC ya hay otra evaluación con el código {code}."
    ex = examenes.new(e.get("titulo") or "Evaluación", str(e.get("curso") or "")[:40], clave, n_opt, [], est)
    with examenes._lock:                                   # new() le pone un código al azar: aquí manda el que ya está impreso
        examenes.data["examenes"].pop(str(ex["code"]), None)
        ex["code"] = code
        examenes.data["examenes"][str(code)] = ex
        examenes.save()
    return ""


def _resultado163(r):
    ex = examenes.get(r.get("code"))
    if not ex:
        return False
    ans = [a if a == "multi" or (isinstance(a, int) and not isinstance(a, bool) and 0 <= a < ex["n_opt"]) else None for a in (r.get("answers") or [])[:len(ex["clave"])]]
    num, nombre = int(r.get("student") or 0), str(r.get("nombre") or "")[:80]
    if not num and nombre:                                 # una hoja en blanco a la que le pusieron nombre en el celular
        num = next((int(k) for k, v in ex["estudiantes"].items() if SC.norm(v) == SC.norm(nombre)), 0)
    if ex.get("versiones"):                                # las respuestas vienen como están en la hoja: se pasan al orden original
        letra = (ex.get("vmap") or {}).get(str(r.get("student")), "A")
        ans = versiones.to_base(ans, next((v for v in ex["versiones"] if v["v"] == letra), ex["versiones"][0]))
    if not num:                                            # la misma hoja sin nombre no se cuenta dos veces
        for k in [k for k, v in ex["resultados"].items() if k.startswith("s") and nombre and v["nombre"] == nombre]:
            ex["resultados"].pop(k)
    examenes.add_result(ex["code"], num, ans, omr.grade(ans, ex["clave"]), nombre=nombre if nombre or not num else "", origen="celular")
    return True


def cel163_examenes(b):
    if examenes.locked:
        return {"ok": False, "motivo": "El PC no puede abrir sus evaluaciones cifradas."}
    malas, n = [], 0
    for e in (b.get("nuevas") or [])[:40]:
        err = _nueva163(e) if isinstance(e, dict) else "La evaluación llegó dañada."
        if err:
            malas.append({"code": (e or {}).get("code") if isinstance(e, dict) else None, "motivo": err})
    mal = {m["code"] for m in malas}
    for r in (b.get("resultados") or [])[:400]:
        if isinstance(r, dict) and r.get("code") not in mal:
            try:
                n += _resultado163(r)
            except (TypeError, ValueError, KeyError):
                continue
    if n:
        J.log_terminal(f"Del celular {'llegó 1 hoja calificada' if n == 1 else f'llegaron {n} hojas calificadas'}.", "CALIFICAR")
        J.calificar_emite163()
    l = sorted((e for e in examenes.data["examenes"].values() if e.get("tipo", "hoja") == "hoja"), key=lambda e: e["creado"], reverse=True)
    return {"ok": True, "examenes": [_ficha163(e) for e in l[:30]], "malas": malas, "recibidos": n}


def cel163_ya_anotada(curso, nombre, act, nota):
    """Si la app ya anotó esa nota en el curso, se corrige ahí mismo en vez de anotarla dos veces. → True si estaba."""
    base = SC.clave_curso(str(curso).split(" · ")[0])
    with seguimiento._lock:
        for c, est in seguimiento.data.items():
            if SC.clave_curso(c.split(" · ")[0]) != base:
                continue
            for e, l in est.items():
                if SC.norm(e) != SC.norm(nombre):
                    continue
                x = next((x for x in l if x.get("origen") == "celular" and SC.norm(x["actividad"]) == SC.norm(str(act)[:80])), None)
                if x:
                    if x["nota"] != nota:
                        x["nota"] = nota
                        seguimiento.save()
                    return True
    return False


# ============================================================================ LA COPIA DEL CELULAR
def _dir163():
    return os.path.join(J.CONFIG_DIR, "copias_celular")


def _llave163():
    """Una llave propia, guardada con la protección de Windows."""
    from cryptography.fernet import Fernet
    p = os.path.join(_dir163(), "llave.txt")
    try:
        with open(p, encoding="utf-8") as f:
            k, ok = secreto.unseal(f.read().strip())
        if ok and k:
            return Fernet(k.encode())
        raise ValueError("Esas copias son de otro usuario de Windows o de otro equipo.")
    except FileNotFoundError:
        k = Fernet.generate_key().decode()
        os.makedirs(_dir163(), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(secreto.seal(k))
        return Fernet(k.encode())


def _lista163():
    out = []
    try:
        for f in os.listdir(_dir163()):
            m = re.fullmatch(r"([\w-]{1,40})~(\d{10})~([\w -]{0,40})\.jcopia", f)
            if m:
                out.append({"id": f, "equipo": m[1], "t": int(m[2]), "modelo": m[3], "bytes": os.path.getsize(os.path.join(_dir163(), f))})
    except OSError:
        pass
    return sorted(out, key=lambda x: -x["t"])


def cel163_copia(b):
    """b: {"accion": "lista" | "guarda" | "baja" | "borra", …}. El contenido va comprimido y en pedazos."""
    ac = b.get("accion")
    with _lock163:
        try:
            if ac == "guarda":
                eq = re.sub(r"[^\w-]", "", str(b.get("equipo") or ""))[:40]
                total, desde, raw = int(b["total"]), int(b["desde"]), base64.b64decode(b.get("datos") or "")
                if not eq or not 0 < total <= MAX163:
                    return {"ok": False, "motivo": "La copia es demasiado grande." if eq else "La copia llegó sin nombre."}
                if desde == 0:
                    llega163.clear()                       # una a la vez; vive en la memoria: nada del celular toca el disco sin cifrar
                    llega163[eq] = bytearray()
                hay = llega163.get(eq)
                if hay is None or desde != len(hay):
                    return {"ok": True, "bytes": len(hay or b""), "lista": False}
                hay += raw[:total - len(hay)]
                if len(hay) < total:
                    return {"ok": True, "bytes": len(hay), "lista": False}
                todo = bytes(llega163.pop(eq))
                mod = re.sub(r"[^\w -]", "", str(b.get("modelo") or ""))[:40].strip()
                cifra = _llave163()
                p = os.path.join(_dir163(), f"{eq}~{int(time.time())}~{mod}.jcopia")
                with open(p + ".tmp", "wb") as f:
                    f.write(_MARCA163 + cifra.encrypt(todo))
                os.replace(p + ".tmp", p)
                for x in [x for x in _lista163() if x["equipo"] == eq][GUARDA163:]:
                    os.remove(os.path.join(_dir163(), x["id"]))
                J.log_terminal(f"Guardé la copia del celular{' ' + mod if mod else ''} ({max(1, len(todo) // 1024)} KB).", "CELULAR")
                return {"ok": True, "bytes": total, "lista": True, "t": int(time.time())}
            its = _lista163()
            if ac == "lista":
                return {"ok": True, "copias": its[:30]}
            x = next((x for x in its if x["id"] == b.get("id")), None)
            if not x:
                return {"ok": False, "motivo": "Esa copia ya no está en el PC."}
            p = os.path.join(_dir163(), x["id"])
            if ac == "borra":
                os.remove(p)
                return {"ok": True}
            if ac == "baja":
                from cryptography.fernet import InvalidToken
                with open(p, "rb") as f:
                    raw = f.read()
                try:
                    todo = _llave163().decrypt(raw[len(_MARCA163):])
                except InvalidToken:
                    return {"ok": False, "motivo": "Esa copia está dañada."}
                desde = max(0, int(b.get("desde") or 0))
                return {"ok": True, "total": len(todo), "datos": base64.b64encode(todo[desde:desde + TROZO163]).decode()}
        except ValueError as e:
            return {"ok": False, "motivo": str(e) if "Windows" in str(e) else "Esa parte llegó dañada."}
        except (KeyError, TypeError):
            return {"ok": False, "motivo": "Esa parte llegó dañada."}
        except OSError as e:
            return {"ok": False, "motivo": f"El PC no pudo guardar la copia ({e.strerror or 'sin espacio'})."}
    return {"ok": False, "motivo": "No conozco esa orden."}


def celular163_voice(text, t):
    if not re.search(r"\b(?:copias?|respaldos?) (?:de seguridad )?(?:del|de mi|de el) (?:celular|telefono)\b", t) or re.search(r"\b(?:haz|hacer|crea|saca|guarda|borra)\w*\b", t):
        return False
    its = _lista163()
    if not its:
        J.reply("Todavía no hay copias del celular. En la app, abre la pestaña PC y toca «Guardar copia ahora»; después se hace sola cada día.", "CELULAR")
        return True
    x = its[0]
    h = (time.time() - x["t"]) / 3600
    J.reply(f"Tengo {len(its)} {'copia' if len(its) == 1 else 'copias'} del celular. La última{' de ' + x['modelo'] if x['modelo'] else ''} es de "
            + ("hace un momento" if h < 1 else f"hace {int(h)} {'hora' if int(h) == 1 else 'horas'}" if h < 24 else f"hace {int(h // 24)} {'día' if h < 48 else 'días'}")
            + ". Para recuperarla en otro teléfono, conéctalo con el código QR y toca «Recuperar» en la pestaña PC.", "CELULAR")
    return True


llega163 = {}

__all__ = ["cel163_examenes", "cel163_copia", "cel163_ya_anotada", "celular163_voice", "llega163"]
