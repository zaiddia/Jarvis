"""12.158 (lógica pura): ¿por qué está lento el internet? Con la señal del wifi, la respuesta del router, la de internet y la velocidad se dice
si el problema es la señal, el router, el proveedor, este computador o la página de búsqueda de nombres (DNS)."""
import re

import manos as MN


def _n(s):
    m = re.search(r"\d+(?:[.,]\d+)?", s or "")
    return float(m.group(0).replace(",", ".")) if m else None


def lee_wifi(txt):
    """Salida de «netsh wlan show interfaces» (español o inglés) → {"wifi", "red", "senal", "canal", "banda", "enlace"}"""
    d = {}
    for ln in str(txt or "").splitlines():
        if ":" in ln:
            k, v = ln.split(":", 1)
            d.setdefault(MN.norm(k), v.strip())

    def g(*ks):
        return next((d[k] for k in d for x in ks if k.startswith(x)), "")
    est = MN.norm(g("estado", "state"))
    con = est.startswith("conect") or est.startswith("connected")
    canal = int(_n(g("canal", "channel")) or 0)
    bt = MN.norm(g("banda", "band"))
    banda = "5" if bt.startswith("5") else "6" if bt.startswith("6") else "2.4" if bt.startswith("2") else "2.4" if 0 < canal <= 14 else "5" if canal else ""
    s = _n(g("senal", "signal"))
    return {"wifi": bool(con and s is not None), "red": g("ssid") if con else "", "senal": int(s) if con and s is not None else None, "canal": canal, "banda": banda,
            "enlace": _n(g("velocidad de recepcion", "receive rate")) if con else None}


def lee_ping(txt, mandados=10):
    """Salida de «ping» → {"perdidos": %, "ms": mediana, "max": peor}; ms None si no contestó ninguno."""
    v = sorted(float(x) for x in re.findall(r"(?:tiempo|time)\s*[=<]\s*(\d+)\s*ms", str(txt or ""), re.I))
    v = v[:mandados]
    return {"perdidos": round(100 * (mandados - len(v)) / mandados), "ms": v[len(v) // 2] if v else None, "max": v[-1] if v else None}


def _num(v):
    return (f"{v:.0f}" if v >= 10 else f"{v:.1f}").replace(".", ",")


def diagnostica(d):
    """d: wifi (lee_wifi), router e internet (lee_ping), dns (ms o None), bajada, subida (Mbps o None), usando (Mbps que ya gastaba este PC),
    quien [programas], plan (Mbps), hay (¿hay internet?). → {"culpa", "dice", "haz": [..]}"""
    w, r, i = d.get("wifi") or {}, d.get("router") or {}, d.get("internet") or {}
    baja, plan, us = d.get("bajada"), d.get("plan") or 0, d.get("usando") or 0
    s = w.get("senal")
    r_ms, r_per = r.get("ms"), r.get("perdidos", 0)
    r_contesta = r_ms is not None                            # muchos routers no contestan el ping: eso solo no los acusa
    if not d.get("hay", True):
        if w.get("wifi") or r_contesta:
            return {"culpa": "proveedor" if r_contesta else "router", "dice": "Este computador sí llega al router, pero el router no tiene internet." if r_contesta else
                    "Estás conectado al wifi, pero no hay salida a internet y el router no me contesta.",
                    "haz": ["Apaga el router 30 segundos y vuelve a encenderlo", "Si en 5 minutos no vuelve, llama a tu proveedor: la falla está de ahí para allá"]}
        return {"culpa": "senal", "dice": "Este computador no está conectado a ninguna red.", "haz": ["Conéctate al wifi o revisa el cable de red"]}
    poca = baja is not None and (baja < 5 or plan and baja < plan * 0.4)
    if us >= 3 and (baja is None or us > baja * 0.5):
        q = d.get("quien") or []
        return {"culpa": "pc", "dice": f"Este mismo computador ya estaba usando {_num(us)} megas" + (f"; los programas con más conexiones son {', '.join(q[:3])}" if q else "") + ".",
                "haz": ["Pausa las descargas, la nube (OneDrive, Drive) o las actualizaciones de Windows y vuelve a probar"]}
    if s is not None and (s < 45 or s < 60 and (poca or r_per >= 10 or (r_ms or 0) > 40)):
        return {"culpa": "senal", "dice": f"La señal del wifi llega débil: {s} %.",
                "haz": ["Acércate al router o quita lo que haya en medio (paredes, espejos, la nevera)", "Si siempre trabajas ahí, usa cable o un repetidor"]
                + (["Prueba la red de 2.4 GHz: llega más lejos"] if w.get("banda") in ("5", "6") else [])}
    if r_contesta and (r_per >= 10 or r_ms > 40 or (r.get("max") or 0) > 250):
        return {"culpa": "router", "dice": f"El problema está entre este computador y el router: tarda {_num(r_ms)} milisegundos" + (f" y se pierden {r_per} de cada 100 mensajes" if r_per else "") + ", cuando debería tardar menos de 10.",
                "haz": ["Reinicia el router (30 segundos apagado)", "Mira cuántos aparatos hay conectados: di «quién está en mi wifi»"]
                + (["Cámbiate a la red de 5 GHz si tu router la tiene: la de 2.4 suele estar saturada"] if w.get("banda") == "2.4" else [])}
    enl = w.get("enlace")
    if poca and w.get("banda") == "2.4" and enl and enl < 80 and plan >= 50:
        return {"culpa": "router", "dice": f"Estás en la red de 2.4 GHz, que aquí solo da {_num(enl)} megas de enlace.", "haz": ["Conéctate a la red de 5 GHz del mismo router"]}
    if i.get("perdidos", 0) >= 10 or (i.get("ms") or 0) > 200 or poca:
        q = []
        if poca:
            q.append(f"llegan {_num(baja)} megas" + (f" de los {_num(plan)} de tu plan" if plan else ""))
        if (i.get("ms") or 0) > 200:
            q.append(f"internet responde en {_num(i['ms'])} milisegundos")
        if i.get("perdidos", 0) >= 10:
            q.append(f"se pierden {i['perdidos']} de cada 100 mensajes")
        otros = "" if r_contesta else " (el router no contesta a mi prueba, así que no lo descarto del todo)"
        return {"culpa": "proveedor", "dice": "La señal y este computador están bien; el problema viene de afuera: " + " y ".join(q) + f"{otros}.",
                "haz": ["Mira si alguien en casa está descargando o viendo video en 4K", "Reinicia el router una vez", "Si sigue igual, llama a tu proveedor. Di «cómo ha estado mi internet» y te doy el informe con fechas para el reclamo"]}
    if (d.get("dns") or 0) > 400:
        return {"culpa": "dns", "dice": f"La velocidad está bien, pero encontrar cada página tarda {_num(d['dns'])} milisegundos: por eso se demoran en empezar a cargar.",
                "haz": ["Reinicia el router", "Si sigue, cambia el DNS de Windows a 1.1.1.1 o 8.8.8.8 (Configuración › Red e Internet)"]}
    if baja is None:
        return {"culpa": "", "dice": "La señal, el router y la respuesta de internet están bien, pero no pude medir la velocidad.", "haz": ["Repite la prueba en un minuto"]}
    return {"culpa": "", "dice": "Ahora mismo tu internet está bien" + (f": llegan {_num(baja)} megas" if baja else "") + ". Si una página va lenta, el problema es de esa página.",
            "haz": ["Si se pone lento a ratos, pídeme esto justo cuando pase"]}


def frase(d, r):
    w, m = d.get("wifi") or {}, []
    if w.get("wifi"):
        m.append(f"wifi {w['senal']} %" + (f" en {w['banda'].replace('.', ',')} GHz" if w.get("banda") else ""))
    if (d.get("router") or {}).get("ms") is not None:
        m.append(f"router {_num(d['router']['ms'])} ms")
    if (d.get("internet") or {}).get("ms") is not None:
        m.append(f"internet {_num(d['internet']['ms'])} ms")
    if d.get("bajada") is not None:
        m.append(f"{_num(d['bajada'])} megas de bajada" + (f" y {_num(d['subida'])} de subida" if d.get("subida") else ""))
    return r["dice"] + " " + " ".join(f"{h}." for h in r["haz"]) + (f" (Medí: {', '.join(m)}.)" if m else "")


_RED = r"(?:el |la |mi |este |esta )?(?:internet|wifi|wi fi|red|conexion|senal(?: del? (?:wifi|internet))?)"
_MAL = r"(?:(?:muy|tan|super|re|bastante|demasiado|un poco|algo) )?(?:lent[oa]|lentisim[oa]|mal[oa]?|pesad[oa]|inestable|fatal|pesim[oa]|debil|horrible)"
_LENTO = re.compile(rf"\b{_RED} (?:me )?(?:esta|va|anda|sigue|se (?:puso|pone|siente))(?: funcionando| muy)? {_MAL}|\b(?:esta|va|anda|sigue)(?: funcionando)? {_MAL} {_RED}\b|"
                    rf"\b{_RED} (?:se (?:cae|corta|va|desconecta)|falla|no (?:me )?(?:funciona|sirve|carga|anda)(?: bien)?)|\bse (?:me )?(?:cae|corta|va|desconecta)(?: mucho| a cada rato)? {_RED}\b|"
                    rf"\b(?:diagnostica(?:me)?|que (?:le pasa|tiene|pasa con)|arregla(?:me)?|que hay (?:mal )?con) (?:a |con )?{_RED}$|\bno (?:me )?(?:carga|cargan|abre|abren) (?:ninguna|las|la) paginas?\b|\binternet lento\b")
_NO_LENTO = re.compile(r"\b(?:celular|telefono|tableta|tablet|ensayo|taller|clase|estudiantes?|poema|cuento|escribe|redacta|correo|carta|cuando|si el|avisame|ayer|la semana|este mes|informe|historia de)\b")
_VEL = re.compile(r"\b(?:que tan (?:rapido|rapida|bueno|buena)|cuantas megas|que velocidad)\b.{0,25}\b(?:internet|wifi|conexion|tengo|llegan)\b")


def pide(texto):
    """→ "diagnostico" | "velocidad" | "" """
    n = MN.norm(texto)
    if len(n.split()) > 16 or _NO_LENTO.search(n):
        return ""
    return "diagnostico" if _LENTO.search(n) else "velocidad" if _VEL.search(n) else ""


__all__ = ["lee_wifi", "lee_ping", "diagnostica", "frase", "pide"]
