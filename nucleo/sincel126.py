"""12.126: el celular y el PC con los mismos cursos, asistencia, notas, pendientes y horario; y la conexión entre ellos, cifrada.

La app nueva manda todo dentro de un «sobre» (AES-GCM) cuya llave sale del código del QR: el código no viaja nunca y quien
mire la wifi no ve nada. Los sobres repetidos o viejos se rechazan. La regla para juntar los datos está en sincel.py.
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import base64
import hashlib
import json
import os
import threading
import time

from flask import abort, request

import aula
import datos
import horario
import notas
import seguimiento
import sincel as SC
from nucleo import J

sc126 = {"path": None, "last": 0.0, "resumen": None}
_sc_lock126 = threading.Lock()
_vistos126 = {}
MAX_SOBRE126 = 4_000_000


# ============================================================================ EL SOBRE CIFRADO
def _llave126():
    return hashlib.sha256(b"jarvis-sobre-v1:" + J.settings["mobile_token"].encode()).digest()


def sobre_cerrar(d):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    iv = os.urandom(12)
    return {"iv": base64.b64encode(iv).decode(), "ct": base64.b64encode(AESGCM(_llave126()).encrypt(iv, json.dumps(d, ensure_ascii=False).encode(), b"jarvis")).decode()}


def sobre_abrir(s):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    return json.loads(AESGCM(_llave126()).decrypt(base64.b64decode(s["iv"]), base64.b64decode(s["ct"]), b"jarvis"))


def sobre_recibe(s):
    """Abre un sobre y mira que sea de hoy y no se repita. → (lo que pide, None) o (None, qué contestar)."""
    try:
        d = sobre_abrir(s if isinstance(s, dict) else {})
        d = {"ruta": str(d["ruta"]), "cuerpo": d.get("cuerpo") or {}, "t": float(d["t"]), "id": str(d["id"])[:40]}
    except Exception:                                   # noqa: BLE001  (no lo cerró este celular)
        return None, 403
    now = time.time()
    if abs(now - d["t"]) > 300:
        return None, 409                                # el reloj del celular va distinto: se ajusta y repite
    with _sc_lock126:
        for k in [k for k, v in _vistos126.items() if now - v > 700]:
            _vistos126.pop(k)
        if d["id"] in _vistos126:
            return None, 409
        _vistos126[d["id"]] = now
    return d, None


def sobre_hace(d):
    """Por dentro, las mismas rutas del panel de siempre."""
    with J.mobile_app.test_client() as c:
        h = {"X-Jarvis-Token": J.settings["mobile_token"]}
        r = c.get(d["ruta"], headers=h) if d["ruta"] == "/api/estado" else c.post(d["ruta"], headers=h, json=d["cuerpo"])
        return {"status": r.status_code, "cuerpo": r.get_json(silent=True)}


@J.mobile_app.route("/api/sobre", methods=["POST"])
def mobile_sobre126():
    ip = request.remote_addr or "?"
    if not J.settings["mobile_token"] or (request.content_length or 0) > MAX_SOBRE126:
        abort(403)
    d, err = sobre_recibe(request.get_json(silent=True))
    if err == 403:                                      # 12.162: los intentos fallidos solo cierran la puerta al que no trae el código; antes dejaban por fuera al celular recién emparejado
        f = J.mobile["fails"].get(ip, (0, 0.0))
        if f[0] >= 20 and time.time() - f[1] < 600:
            abort(429)
        J.mobile["fails"][ip] = (f[0] + 1, time.time())
        abort(403)
    if err:
        return {"hora": time.time()}, 409
    J.mobile["fails"].pop(ip, None)
    J.re162_vio(ip, "wifi")
    ruta, cuerpo = d["ruta"], d["cuerpo"]
    if ruta == "/api/sync":
        return sobre_cerrar(sc126_sync(cuerpo))
    if ruta == "/api/grabacion":                       # 12.128: lo que grabó el celular
        return sobre_cerrar(J.gc128_recibe(cuerpo))
    if ruta == "/api/pc":                              # 12.143: ver y tocar la pantalla (solo por el sobre)
        return sobre_cerrar(J.pr143_recibe(cuerpo))
    if ruta == "/api/examenes":                        # 12.163: calificar con la cámara del celular
        return sobre_cerrar(J.cel163_examenes(cuerpo))
    if ruta == "/api/copia":                           # 12.163: la copia de seguridad de la app
        return sobre_cerrar(J.cel163_copia(cuerpo))
    if ruta not in ("/api/estado", "/api/orden", "/api/aprobar"):
        abort(404)
    return sobre_cerrar(sobre_hace(d))


# ============================================================================ LO QUE HAY EN EL PC, CON LA FORMA DEL CELULAR
def sc126_mio(ids=()):
    """ids: pendientes que el celular ya conoce (los hechos solo se mandan si los tenía)."""
    cur = {}
    for c, names in aula.data["cursos"].items():
        x = cur[c] = {"est": list(names), "asis": {d: list(v) for d, v in aula.data["asistencia"].get(c, {}).items()}, "notas": {}}
        k = next((q for q in seguimiento.data if SC.clave_curso(q) == SC.clave_curso(c)), c)
        for e, lst in seguimiento.data.get(k, {}).items():
            for n in lst:
                act = next((a for a in x["notas"] if SC.norm(a) == SC.norm(n["actividad"])), n["actividad"])
                x["notas"].setdefault(act, {})[e] = n["nota"]
    return {"cursos": cur, "notas": [n for n in notas.notes if not n.get("hecho") or n["id"] in ids],
            "horario": [{"dia": (h["dia"] + 1) % 7, "ini": h["inicio"], "fin": h["fin"], "curso": h["curso"], "materia": h.get("materia", "")} for h in horario.items]}


def _aplicar126(antes, junto):
    """Escribe en el PC solo lo que cambió. Un estudiante que se quitó de la lista conserva sus notas en el PC."""
    dif = {k: junto.get(k) for k in dict.fromkeys(list(junto) + list(antes)) if not SC._igual(k, antes.get(k), junto.get(k))}
    if not dif:
        return 0
    nom = {SC.clave_curso(c): c for c in aula.data["cursos"]}
    tocado = {k[0] for k in dif}
    with aula._lock:
        for k, v in dif.items():
            if k[0] == "c" and v is not None:
                nom[k[2:]] = v
                aula.data["cursos"].setdefault(v, [])
                aula.data["activo"] = aula.data["activo"] or v
        for k, v in dif.items():
            p = k.split("|")
            if k[0] == "e" and p[1] in nom:
                lst = aula.data["cursos"][nom[p[1]]]
                if v is None:
                    lst[:] = [e for e in lst if SC.norm(e) != p[2]]
                else:
                    lst.append(v)
                aula.data["pendientes"].pop(nom[p[1]], None)
        for k, v in dif.items():
            p = k.split("|")
            if k[0] == "f" and f"e|{p[1]}|{p[3]}" in junto:
                day = aula.data["asistencia"].setdefault(nom[p[1]], {}).setdefault(p[2], [])
                day[:] = [e for e in day if SC.norm(e) != p[3]] + ([junto[f"e|{p[1]}|{p[3]}"]] if v else [])
        if tocado & set("cef"):
            aula.save()
    nuevas = []
    with seguimiento._lock:
        for k, v in dif.items():
            p = k.split("|")
            if k[0] != "n" or f"e|{p[1]}|{p[3]}" not in junto:
                continue
            ck = next((q for q in seguimiento.data if SC.clave_curso(q) == p[1]), nom[p[1]])
            ek = next((e for e in seguimiento.data.get(ck, {}) if SC.norm(e) == p[3]), junto[f"e|{p[1]}|{p[3]}"])
            lst = seguimiento.data.setdefault(ck, {}).setdefault(ek, [])
            same = [x for x in lst if SC.norm(x["actividad"]) == p[2]]
            if v is None:
                lst[:] = [x for x in lst if x not in same]
            elif same:
                same[-1]["nota"] = v[0]
            else:
                it = {"actividad": v[1][:80], "nota": v[0], "fecha": time.strftime("%Y-%m-%d"), "origen": "celular"}
                lst.append(it)
                nuevas.append((ck, ek, it))
        if "n" in tocado:
            seguimiento.save()
    if len(nuevas) <= 5:                                # unas pocas notas de hoy: las reglas («si alguien saca menos de 3») se enteran
        for ck, ek, it in nuevas:
            for fn in list(seguimiento.listeners):
                try:
                    fn(ck, ek, it["actividad"], it["nota"], "celular")
                except Exception as e:                  # noqa: BLE001
                    J.note_error("CELULAR", e)
    if "p" in tocado:
        with notas._lock:
            for k, v in dif.items():
                if k[0] != "p":
                    continue
                n = next((x for x in notas.notes if x["id"] == k[2:]), None)
                if v is None:
                    notas.notes[:] = [x for x in notas.notes if x["id"] != k[2:]]
                elif n:
                    if (n.get("fecha"), n.get("hora")) != (v[1], v[2]):
                        n["avisado"] = []
                    n.update(texto=v[0], fecha=v[1], hora=v[2], hecho=v[3])
                else:
                    notas.notes.append({"id": k[2:], "texto": v[0], "creado": time.strftime("%Y-%m-%dT%H:%M"), "fecha": v[1], "hora": v[2], "hecho": v[3], "avisado": []})
            notas.save()
    if "h" in tocado:
        its = [dict(x) for x in horario.items]
        for k, v in dif.items():
            if k[0] == "h":
                p = k.split("|")
                dia = (int(p[1]) - 1) % 7
                old = next((x for x in its if x["dia"] == dia and x["inicio"] == p[2]), {})
                its = [x for x in its if not (x["dia"] == dia and x["inicio"] == p[2])]
                if v is not None:
                    its.append({**old, "dia": dia, "inicio": p[2], "fin": v[0], "curso": v[1], "materia": v[2]})
        horario.set_all(sorted(its, key=lambda x: (x["dia"], x["inicio"])))
    return len(dif)


# ============================================================================ SINCRONIZAR
def _bases126():
    try:
        d = datos.read_json(sc126["path"])
    except Exception:                                   # noqa: BLE001  (dañada o con otra clave: se empieza sin base, y sin base no se borra nada)
        d = None
    return d if isinstance(d, dict) else {}


def sc126_sync(b):
    """b: {"equipo", "ver", "datos", "confirmar"} → {"ok", "ver", "datos", "ids", "choques", "cuenta"} o {"ok": False, "motivo", …}."""
    if J.alto124["on"]:
        return {"ok": False, "motivo": "Jarvis está en parada de emergencia en el PC."}
    if not isinstance(b.get("datos"), dict) or not b.get("equipo"):
        return {"ok": False, "motivo": "La app no mandó sus datos."}
    with _sc_lock126:
        bases = _bases126()
        if aula.locked or seguimiento.locked:      # el PC no pudo abrir sus datos: parecería que los borraste
            return {"ok": False, "motivo": "El PC no puede abrir sus datos cifrados; no cambié nada."}
        eq = str(b["equipo"])[:40]
        dev = bases.setdefault(eq, {"bases": {}, "ocultos": []})
        base = dev["bases"].get(str(b.get("ver") or ""))
        hoy = SC.desde()
        cel = SC.aplanar(b["datos"], hoy)
        ids = {k[2:] for k in list(cel) + list(base or {}) if k[0] == "p"}
        todo = SC.aplanar(sc126_mio(ids), hoy)
        # un curso borrado en el celular se esconde allá; en el PC no se borra
        aqui = {k[2:] for k in cel if k[0] == "c"}
        dev["ocultos"] = [c for c in dict.fromkeys(dev["ocultos"] + [k[2:] for k in (base or {}) if k[0] == "c" and k[2:] not in aqui and k in todo]) if c not in aqui]
        esc = set(dev["ocultos"])
        saca = lambda d: {k: v for k, v in (d or {}).items() if not (k[0] in "cefn" and k.split("|")[1] in esc)}      # noqa: E731
        pc, bs = saca(todo), saca(base)
        cel, cambio = SC.emparejar(pc, cel, bs)
        junto, choques, borra = SC.juntar(bs, pc, cel)
        lado = SC.demasiados(borra, pc, cel) or ("cel" if any(k[0] == "c" and k not in junto for k in cel) else "")
        if lado and not b.get("confirmar"):
            quien = "el celular" if lado == "pc" else "el PC"
            return {"ok": False, "pregunta": True, "n": borra[lado],
                    "motivo": f"En {quien} ya no están {borra[lado]} datos que había antes. ¿Los borro también en {'el PC' if lado == 'pc' else 'el celular'}?"}
        n = _aplicar126(pc, junto)
        ver = os.urandom(6).hex()
        viejas = [k for k in dev["bases"] if k != str(b.get("ver") or "")]
        for k in viejas[:-1]:
            dev["bases"].pop(k)
        dev["bases"][ver] = junto
        dev["t"] = time.time()
        for k in sorted(bases, key=lambda k: bases[k].get("t", 0))[:-6]:
            bases.pop(k)                                # como mucho 6 celulares
        datos.write_json(sc126["path"], bases)
    cuenta = SC.contar(junto)
    sc126.update(last=time.time(), resumen=cuenta)
    if n:
        J.log_terminal(f"Celular sincronizado: {n} {'cambio llegó' if n == 1 else 'cambios llegaron'} al PC.", "CELULAR")
        try:
            J.aula_emit({"type": "state", **aula.snapshot()})
        except Exception:                               # noqa: BLE001
            pass
    orden = {SC.clave_curso(c): [SC.norm(e) for e in v] for c, v in aula.data["cursos"].items()}
    return {"ok": True, "ver": ver, "datos": SC.armar(junto, orden), "ids": cambio, "cuenta": cuenta, "recibidos": n,
            "choques": [x for x in (SC.describir(k, p, c, junto) for k, p, c in choques) if x][:20]}


def sincel126_start():
    sc126["path"] = os.path.join(J.CONFIG_DIR, "celular_sync.json")


__all__ = ["sc126", "MAX_SOBRE126", "sobre_cerrar", "sobre_abrir", "sobre_hace", "sobre_recibe", "mobile_sobre126", "sc126_mio", "sc126_sync", "sincel126_start"]
