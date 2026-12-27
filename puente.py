"""12.96 (lógica pura, sin Windows ni red): pasar archivos entre el celular y el computador, quién está en mi wifi,
vigilante de internet y fondo de pantalla del día. Lo que toca Windows, la red y las páginas está en nucleo/puente96.py.
"""
import csv
import datetime
import io
import ipaddress
import os
import re
import unicodedata
import urllib.parse

# ════════════════════════════════════════════════════════════════ 1. PASAR ARCHIVOS
_BAD = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_RESERVED = {"con", "prn", "aux", "nul"} | {f"com{i}" for i in range(1, 10)} | {f"lpt{i}" for i in range(1, 10)}
_KINDS = (("foto", (".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".gif", ".bmp", ".tif", ".tiff", ".dng")),
          ("video", (".mp4", ".mov", ".mkv", ".webm", ".avi", ".3gp", ".m4v", ".wmv")),
          ("audio", (".mp3", ".m4a", ".wav", ".ogg", ".opus", ".aac", ".flac", ".amr")),
          ("PDF", (".pdf",)),
          ("documento", (".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".txt", ".odt", ".ods", ".odp", ".csv", ".rtf")))
_PLURAL = {"foto": ("una foto", "fotos"), "video": ("un video", "videos"), "audio": ("un audio", "audios"),
           "PDF": ("un PDF", "PDF"), "documento": ("un documento", "documentos"), "archivo": ("un archivo", "archivos")}


def safe_name(name):
    """Nombre de archivo seguro para Windows, sin carpetas (nada de «..\\»), conservando tildes y eñes."""
    name = unicodedata.normalize("NFC", str(name or "")).replace("\\", "/").split("/")[-1]
    name = _BAD.sub("_", name).strip().rstrip(". ")
    stem, ext = os.path.splitext(name)
    stem = stem.strip(". ") or "archivo"
    if stem.lower() in _RESERVED:
        stem = "_" + stem
    if not re.fullmatch(r"\.[\w-]{1,12}", ext or ""):
        ext = ""
    return stem[:120] + ext.lower()


def unique_path(folder, name, exists=os.path.exists):
    """foto.jpg → foto (2).jpg si ya existe."""
    path = os.path.join(folder, name)
    stem, ext = os.path.splitext(name)
    i = 2
    while exists(path):
        path = os.path.join(folder, f"{stem} ({i}){ext}")
        i += 1
    return path


def human_size(n):
    n = float(n or 0)
    for unit in ("bytes", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            txt = f"{n:.0f}" if unit == "bytes" or n >= 100 else f"{n:.1f}"
            return txt.replace(".", ",") + " " + unit
        n /= 1024
    return ""


def kind_of(name):
    ext = os.path.splitext(str(name).lower())[1]
    for kind, exts in _KINDS:
        if ext in exts:
            return kind
    return "archivo"


def _join(parts):
    parts = list(parts)
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " y " + parts[-1]


def count_text(names):
    """['a.jpg','b.jpg','c.mp4'] → «2 fotos y un video»."""
    counts = {}
    for n in names:
        k = kind_of(n)
        counts[k] = counts.get(k, 0) + 1
    order = [k for k, _ in _KINDS] + ["archivo"]
    parts = [(_PLURAL[k][0] if counts[k] == 1 else f"{counts[k]} {_PLURAL[k][1]}") for k in order if counts.get(k)]
    return _join(parts) if parts else "nada"


XF_OPEN = re.compile(
    r"\b(?:recib\w*|pas\w*|trae\w*|trai\w*|mand\w*|envi\w*|sub\w*|compart\w*)\s+(?:(?:las|los|unas|unos|mis|tus|una|un)\s+)?"
    r"(?:fotos?|archivos?|videos?|documentos?|pdfs?|imagenes?)\s+(?:del|desde el|al|hacia el|para el|con el)\s+"
    r"(?:celular|telefono|movil|computador|pc|portatil)\b|\bpasar archivos\b|\bpaso de archivos\b")
XF_CLOSE = re.compile(r"\b(?:deja de|ya no|no)\s+(?:recibir|pasar|mandar|compartir)\s+(?:mas\s+)?(?:fotos|archivos)\b|"
                      r"\b(?:cierra|termina|apaga)\s+(?:el\s+)?(?:paso de archivos|pasar archivos)\b")
XF_FOLDER = re.compile(r"\babre\s+(?:la carpeta de\s+)?(?:lo que|las fotos que|los archivos que)\s+(?:me\s+)?(?:llego|llegaron|mande|mandaste|pase)\s+"
                       r"(?:del|desde el)\s+celular\b|\babre (?:la carpeta )?(?:de )?(?:las fotos|los archivos) del celular\b")


XF_CHECK = re.compile(r"\bpor ?que (?:el celular |mi celular |el telefono )?no (?:abre|entra|conecta|carga|se conecta|llega|funciona)\w*\b.*\b(?:pagina|codigo|qr|pasar archivos)\b|"
                      r"\bpor ?que (?:el|mi) (?:celular|telefono) no (?:abre|entra|conecta|se conecta)\b|"
                      r"\brevisa (?:la )?conexion (?:con|del) (?:el )?celular\b|\bel celular no (?:abre|entra|carga|conecta)\w* (?:la pagina|el codigo|el qr|a jarvis)\b")


def xf_parse(t):
    """→ 'abrir' | 'cerrar' | 'carpeta' | 'revisar' | None (t ya normalizado)."""
    if XF_CHECK.search(t):
        return "revisar"
    if XF_CLOSE.search(t):
        return "cerrar"
    if XF_FOLDER.search(t):
        return "carpeta"
    if XF_OPEN.search(t):
        return "abrir"
    return None


def xf_direction(t):
    """«al celular» → el computador manda; si no, el celular manda."""
    return "al_celular" if re.search(r"\b(?:al|hacia el|para el)\s+(?:celular|telefono|movil)\b", t) else "del_celular"


# ════════════════════════════════════════════════════════════════ 2. QUIÉN ESTÁ EN MI WIFI
_ARP = re.compile(r"^\s*(\d{1,3}(?:\.\d{1,3}){3})\s+([0-9a-fA-F]{2}(?:[-:][0-9a-fA-F]{2}){5})\b", re.M)


def norm_mac(mac):
    h = re.sub(r"[^0-9a-fA-F]", "", str(mac)).upper()
    return ":".join(h[i:i + 2] for i in range(0, 12, 2)) if len(h) == 12 else ""


def is_multicast_mac(mac):
    m = norm_mac(mac)
    return not m or m == "FF:FF:FF:FF:FF:FF" or bool(int(m[:2], 16) & 1)


def is_random_mac(mac):
    """Dirección «privada» (la que inventan los celulares nuevos para cada wifi): bit de administración local."""
    m = norm_mac(mac)
    return bool(m) and bool(int(m[:2], 16) & 2)


def lan_net(my_ip):
    """La red /24 de este equipo, solo si es una red privada (la de la casa). None si no."""
    try:
        a = ipaddress.ip_address(my_ip)
    except ValueError:
        return None
    if a.version != 4 or not a.is_private or a.is_loopback or a.is_link_local:
        return None
    return ipaddress.ip_network(f"{my_ip}/24", strict=False)


def lan_hosts(my_ip):
    net = lan_net(my_ip)
    return [str(h) for h in net.hosts() if str(h) != my_ip] if net else []


def parse_arp(text, my_ip=""):
    """Salida de «arp -a» → [{"ip", "mac"}] de la misma red /24 que este equipo (sin difusión ni multicast)."""
    out, seen = [], set()
    net = lan_net(my_ip) if my_ip else None
    for ip, mac in _ARP.findall(text or ""):
        try:
            a = ipaddress.ip_address(ip)
        except ValueError:
            continue
        if a.is_multicast or ip.endswith(".255") or ip.endswith(".0") or is_multicast_mac(mac):
            continue
        if my_ip and (net is None or a not in net):
            continue
        m = norm_mac(mac)
        if m in seen:
            continue
        seen.add(m)
        out.append({"ip": ip, "mac": m})
    return out


def parse_gateway(ipconfig_text, my_ip):
    """Salida de «ipconfig» → la puerta de enlace del adaptador que tiene my_ip ('' si no aparece). En español e inglés."""
    blocks = re.split(r"\n(?=\S)", (ipconfig_text or "").replace("\r", ""))
    for b in blocks:
        if my_ip and my_ip not in b:
            continue
        m = re.search(r"(?:enlace predeterminada|Default Gateway)[ .]*:(.*(?:\n\s{20,}\S.*)*)", b, re.I)
        if m:
            ips = re.findall(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b", m.group(1))
            if ips:
                return ips[0]
    return ""


def parse_oui_csv(text):
    """oui.csv de la IEEE (Registry,Assignment,Organization Name,…) → {"A42BB0": "Fabricante"}."""
    out = {}
    for row in csv.reader(io.StringIO(text or "")):
        if len(row) >= 3 and re.fullmatch(r"[0-9A-Fa-f]{6}", row[1].strip()):
            out[row[1].strip().upper()] = row[2].strip()
    return out


_BRANDS = (("apple", "Apple"), ("samsung", "Samsung"), ("xiaomi", "Xiaomi"), ("huawei", "Huawei"), ("honor device", "Honor"),
           ("motorola", "Motorola"), ("lenovo", "Lenovo"), ("lg electronics", "LG"), ("lg innotek", "LG"), ("sony", "Sony"),
           ("tp-link", "TP-Link"), ("tenda", "Tenda"), ("mercusys", "Mercusys"), ("zte", "ZTE"), ("intel", "Intel"),
           ("realtek", "Realtek"), ("hewlett", "HP"), ("hp inc", "HP"), ("seiko epson", "Epson"), ("canon", "Canon"),
           ("brother industries", "Brother"), ("amazon", "Amazon"), ("google", "Google"), ("roku", "Roku"), ("hisense", "Hisense"),
           ("tcl ", "TCL"), ("dell", "Dell"), ("asustek", "Asus"), ("acer", "Acer"), ("microsoft", "Microsoft"),
           ("nintendo", "Nintendo"), ("espressif", "Espressif"), ("tuya", "Tuya"), ("oppo", "Oppo"),
           ("vivo mobile", "Vivo"), ("realme", "Realme"), ("oneplus", "OnePlus"), ("nokia", "Nokia"), ("arris", "Arris"),
           ("technicolor", "Technicolor"), ("sagemcom", "Sagemcom"), ("ubiquiti", "Ubiquiti"), ("cisco", "Cisco"),
           ("netgear", "Netgear"), ("d-link", "D-Link"), ("azurewave", "AzureWave"), ("liteon", "Lite-On"),
           ("hon hai", "Foxconn"), ("raspberry", "Raspberry Pi"), ("vizio", "Vizio"), ("philips", "Philips"),
           ("kyocera", "Kyocera"), ("ricoh", "Ricoh"), ("xerox", "Xerox"), ("lexmark", "Lexmark"))


def short_vendor(org):
    o = str(org or "").lower()
    for key, name in _BRANDS:
        if key in o:
            return name
    first = re.sub(r"[,.].*$", "", str(org or "")).strip()
    first = re.sub(r"\s+(?:co|inc|ltd|corp|corporation|limited|technologies|technology|electronics|international)\b.*$", "", first, flags=re.I)
    return first.strip().title()[:24]


def vendor_of(mac, table):
    m = norm_mac(mac)
    return short_vendor(table.get(m.replace(":", "")[:6], "")) if m and table else ""


_TV = re.compile(r"(?:\btv\b|televisor|bravia|roku|chromecast|fire-?tv|webos|tizen|android-?tv|smart-?tv)", re.I)
_PC = re.compile(r"(?:^desktop-|^laptop-|\bportatil\b|\bmacbook|\bimac\b|\bmac-?mini|\bsurface\b|\bthinkpad\b)", re.I)
_PHONE = re.compile(r"(?:iphone|ipad|galaxy|redmi|\bpoco\b|\bmoto\b|android|\bpixel\b|huawei|honor|oppo|\bvivo\b|realme|xiaomi)", re.I)
_PRINT = re.compile(r"(?:epson|canon|brother|printer|impresora|laserjet|deskjet|officejet|ricoh|xerox|kyocera|lexmark)", re.I)


def guess_kind(vendor="", host="", gateway=False, me=False, random=False):
    """Qué tipo de aparato parece ser. Nunca es seguro: es una pista para que usted lo reconozca."""
    h = (host or "").lower()
    v = vendor or ""
    if me:
        return "este computador"
    if gateway:
        return "el router (módem)"
    if _TV.search(h):
        return "televisor"
    if _PRINT.search(h) or v in ("Epson", "Canon", "Brother", "Ricoh", "Xerox", "Kyocera", "Lexmark"):
        return "impresora"
    if _PC.search(h):
        return "computador"
    if _PHONE.search(h):
        return "celular o tablet"
    if v in ("Espressif", "Tuya"):
        return "aparato inteligente (enchufe, bombillo o cámara)"
    if v in ("Roku", "Hisense", "TCL", "Vizio"):
        return "televisor"
    if v == "Nintendo":
        return "consola de juegos"
    if v == "Amazon":
        return "Alexa o Fire TV"
    if v == "Google":
        return "Chromecast, Nest o celular Pixel"
    if v == "Apple":
        return "iPhone, iPad o Mac"
    if v in ("Samsung", "LG", "Sony"):
        return f"celular, tablet o televisor {v}"
    if v in ("Xiaomi", "Huawei", "Honor", "Motorola", "Oppo", "Vivo", "Realme", "OnePlus", "Nokia"):
        return "celular o tablet"
    if v in ("Intel", "Realtek", "Dell", "HP", "Asus", "Acer", "Lenovo", "Microsoft", "AzureWave", "Lite-On", "Foxconn"):
        return "computador"
    if v in ("TP-Link", "Tenda", "Mercusys", "Ubiquiti", "Netgear", "D-Link", "Cisco", "ZTE", "Arris", "Technicolor", "Sagemcom"):
        return "router o repetidor de wifi"
    if random:
        return "celular o tablet (con dirección privada)"
    return "aparato desconocido"


def describe_devices(devs, new=()):
    """Lo que dice Jarvis: «Hay 7 aparatos conectados a tu red, además de este computador: …»."""
    others = [d for d in devs if not d.get("yo")]
    if not others:
        return "No encontré otros aparatos en su red. Puede que este computador no esté en la wifi de la casa."
    names, counts = [], {}
    for d in others:
        if d.get("nombre"):
            names.append(d["nombre"])
        else:
            k = d.get("tipo") or "aparato desconocido"
            counts[k] = counts.get(k, 0) + 1
    for k, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        names.append(k if n == 1 else f"{n} de tipo {k}")
    total = len(others)
    txt = (f"Hay {total} aparato{'s' if total != 1 else ''} en su red, además de este computador: "
           + _join(names[:8]) + ("…" if len(names) > 8 else "") + ".")
    new = list(new)
    if new:
        txt += (f" {'Uno' if len(new) == 1 else len(new)} nunca lo{'s' if len(new) != 1 else ''} había visto: "
                + _join([f"{d.get('tipo')} ({d.get('ip')})" for d in new[:3]]) + ".")
    return txt


def diff_new(known, seen):
    """known: {mac: {...}} guardados; seen: [{mac, …}] de ahora → los que nunca había visto."""
    return [d for d in seen if d["mac"] not in known and not d.get("yo")]


LAN_SCAN = re.compile(r"\bquien(?:es)?\s+(?:esta|estan|se (?:conecto|conectaron|ha conectado)|usa|usan|esta usando|me roba)\w*\s+"
                      r"(?:conectad\w+\s+)?(?:a |en |de )?(?:mi |el |la )?(?:wifi|internet|red)\b|"
                      r"\bque\s+(?:aparatos|dispositivos|equipos|celulares)\s+(?:hay|estan)\s+(?:conectados\s+)?(?:en|a)\s+(?:mi |el |la )?(?:wifi|red|internet)\b|"
                      r"\b(?:aparatos|dispositivos) conectados (?:a|en) (?:mi |el |la )?(?:wifi|red|internet)\b|"
                      r"\b(?:me\s+)?(?:estan\s+)?robando (?:el |mi )?(?:wifi|internet)\b|\bmuestrame mi red\b")
LAN_WATCH_ON = re.compile(r"\b(?:vigila|cuida)\s+(?:mi |el |la )?(?:wifi|red)\b|\bavisame (?:si|cuando) se conecte (?:alguien|algo|un aparato)")
LAN_WATCH_OFF = re.compile(r"\b(?:deja de|ya no|no)\s+vigil\w+\s+(?:mi |el |la )?(?:wifi|red)\b")


def lan_parse(t):
    if LAN_WATCH_OFF.search(t):
        return "no_vigilar"
    if LAN_WATCH_ON.search(t):
        return "vigilar"
    if LAN_SCAN.search(t):
        return "ver"
    return None


# ════════════════════════════════════════════════════════════════ 3. VIGILANTE DE INTERNET
NM_KEEP_DAYS = 120


def nm_new():
    return {"v": 1, "last": 0.0, "fail_since": 0.0, "fails": 0, "outages": [], "speeds": [], "seen": {}}


def _day(ts):
    return datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d")


def nm_probe(st, now, ok, gap_max=300, min_fails=2):
    """Anota una comprobación. → lista de eventos: ("caida", desde) o ("volvio", caída).
    Si pasó mucho desde la anterior (equipo apagado o dormido), ese rato no cuenta: no sabemos qué pasó."""
    ev = []
    gap = bool(st["last"]) and now - st["last"] > gap_max
    if gap:
        if st["fail_since"] and st["fails"] >= min_fails and st["last"] - st["fail_since"] >= 60:
            st["outages"].append({"desde": st["fail_since"], "hasta": st["last"], "corte": True})
        st["fail_since"], st["fails"] = 0.0, 0
    elif st["last"]:
        d = _day(now)
        st["seen"][d] = round(st["seen"].get(d, 0) + (now - st["last"]))
    if ok:
        if st["fail_since"] and st["fails"] >= min_fails:
            o = {"desde": st["fail_since"], "hasta": now}
            st["outages"].append(o)
            ev.append(("volvio", o))
        st["fail_since"], st["fails"] = 0.0, 0
    else:
        st["fails"] += 1
        if not st["fail_since"]:
            st["fail_since"] = now
        if st["fails"] == min_fails:
            ev.append(("caida", st["fail_since"]))
    st["last"] = now
    cut = now - NM_KEEP_DAYS * 86400
    st["outages"] = [o for o in st["outages"] if o["hasta"] >= cut]
    st["speeds"] = [s for s in st["speeds"] if s["t"] >= cut]
    old = _day(cut)
    st["seen"] = {k: v for k, v in st["seen"].items() if k >= old}
    return ev


def nm_add_speed(st, now, down, up, ping, auto=True):
    st["speeds"].append({"t": now, "bajada": round(float(down), 1), "subida": round(float(up), 1),
                         "ping": round(float(ping or 0)), "auto": bool(auto)})


SPEED_SLOTS = {1: (12,), 2: (10, 20), 3: (9, 15, 21), 4: (8, 12, 16, 20)}


def nm_speed_due(st, now, per_day):
    """¿Toca medir la velocidad? Mide a ciertas horas repartidas en el día; si el equipo estaba apagado a esa hora, la
    mide en cuanto pueda, pero solo una vez por franja."""
    slots = SPEED_SLOTS.get(int(per_day or 0), ())
    if not slots:
        return False
    dt = datetime.datetime.fromtimestamp(now)
    past = [h for h in slots if dt.hour >= h]
    if not past:
        return False
    start = dt.replace(hour=past[-1], minute=0, second=0, microsecond=0).timestamp()
    return not any(s["t"] >= start and s.get("auto") for s in st["speeds"])


def period_bounds(t, now):
    """«hoy», «ayer», «esta semana», «la semana pasada», «el mes pasado», «este mes» (por omisión) → (inicio, fin, nombre)."""
    dt = datetime.datetime.fromtimestamp(now)
    d0 = dt.replace(hour=0, minute=0, second=0, microsecond=0)
    now = now + 1                       # «hasta ahora» incluye lo anotado en este mismo instante (el reloj de Windows es grueso)
    if re.search(r"\bhoy\b", t):
        return d0.timestamp(), now, "hoy"
    if re.search(r"\bayer\b", t):
        y = d0 - datetime.timedelta(days=1)
        return y.timestamp(), d0.timestamp(), "ayer"
    if re.search(r"\bsemana pasada\b", t):
        w = d0 - datetime.timedelta(days=d0.weekday() + 7)
        return w.timestamp(), (w + datetime.timedelta(days=7)).timestamp(), "la semana pasada"
    if re.search(r"\bsemana\b", t):
        w = d0 - datetime.timedelta(days=d0.weekday())
        return w.timestamp(), now, "esta semana"
    m0 = d0.replace(day=1)
    if re.search(r"\bmes pasado\b", t):
        p = (m0 - datetime.timedelta(days=1)).replace(day=1)
        return p.timestamp(), m0.timestamp(), "el mes pasado"
    return m0.timestamp(), now, "este mes"


def nm_report(st, start, end, plan=0):
    outs = []
    for o in st["outages"]:
        a, b = max(o["desde"], start), min(o["hasta"], end)
        if b > a and b - a >= 60:
            outs.append({"desde": a, "hasta": b, "min": round((b - a) / 60), "corte": bool(o.get("corte"))})
    if st["fail_since"] and st["fails"] >= 2 and end - st["fail_since"] >= 60 and start <= st["fail_since"] < end:
        outs.append({"desde": st["fail_since"], "hasta": end, "min": round((end - st["fail_since"]) / 60), "ahora": True})
    sp = [s for s in st["speeds"] if start <= s["t"] < end]
    total = sum(o["min"] for o in outs)
    by_day = {}
    for o in outs:
        k = _day(o["desde"])
        by_day[k] = by_day.get(k, 0) + o["min"]
    d_start, d_end = _day(start), _day(max(start, end - 1))
    seen = sum(v for k, v in st["seen"].items() if d_start <= k <= d_end)
    rep = {"caidas": outs, "n": len(outs), "minutos": total, "mas_larga": max(outs, key=lambda o: o["min"]) if outs else None,
           "peor_dia": max(by_day.items(), key=lambda kv: kv[1]) if by_day else None, "vigilado_h": round(seen / 3600, 1),
           "velocidades": sp, "plan": float(plan or 0)}
    if sp:
        downs = [s["bajada"] for s in sp]
        rep.update(bajada_prom=round(sum(downs) / len(downs), 1), bajada_min=min(downs), bajada_max=max(downs),
                   subida_prom=round(sum(s["subida"] for s in sp) / len(sp), 1))
        if plan:
            rep["pct_plan"] = round(100 * rep["bajada_prom"] / plan)
            rep["bajo_mitad"] = sum(1 for d in downs if d < plan / 2)
    return rep


def minutes_text(m):
    m = int(round(m))
    if m < 60:
        return f"{m} minuto{'s' if m != 1 else ''}"
    h, r = divmod(m, 60)
    return f"{h} hora{'s' if h != 1 else ''}" + (f" y {r} minuto{'s' if r != 1 else ''}" if r else "")


def mbps(v):
    return (f"{v:.0f}" if v >= 10 else f"{v:.1f}").replace(".", ",")


_DAYS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")


def nm_text(rep, label):
    if not rep["vigilado_h"] and not rep["velocidades"] and not rep["n"]:
        return f"Todavía no tengo datos de {label}: voy anotando desde ahora, mientras el computador esté prendido."
    if rep["n"] == 0:
        txt = f"{label.capitalize()} el internet no se cayó ni una vez mientras el computador estuvo prendido."
    else:
        lg = rep["mas_larga"]
        d = datetime.datetime.fromtimestamp(lg["desde"])
        txt = (f"{label.capitalize()} el internet se cayó {rep['n']} {'vez' if rep['n'] == 1 else 'veces'}, en total {minutes_text(rep['minutos'])}. "
               f"La caída más larga fue el {_DAYS[d.weekday()]} {d.day} a las {d:%H:%M}: {minutes_text(lg['min'])}.")
    if rep["velocidades"]:
        txt += f" La bajada promedio fue de {mbps(rep['bajada_prom'])} megas (entre {mbps(rep['bajada_min'])} y {mbps(rep['bajada_max'])})"
        if rep.get("pct_plan") is not None:
            txt += f": el {rep['pct_plan']} % de las {mbps(rep['plan'])} que paga"
            if rep.get("bajo_mitad"):
                txt += f"; {rep['bajo_mitad']} de {len(rep['velocidades'])} mediciones dieron menos de la mitad"
        txt += "."
    if not rep["plan"]:
        txt += " Si me dice de cuántas megas es su plan («mi plan es de 300 megas»), lo comparo."
    return txt


NM_REPORT = re.compile(r"\bcomo\s+(?:estuvo|ha estado|ha funcionado|funciono|ha andado|anduvo)\s+(?:el |mi )?internet\b|"
                       r"\b(?:informe|reporte|resumen)\s+(?:del?|de mi)\s+internet\b|\bcuantas veces se\s+(?:cayo|ha caido|fue|ha ido)\s+(?:el )?internet\b|"
                       r"\bcuando se\s+(?:cayo|fue)\s+(?:el )?internet\b|\bcaidas (?:del?|de mi) internet\b|\bque tal (?:estuvo|ha estado) (?:el |mi )?internet\b")
NM_PLAN = re.compile(r"\bmi plan (?:de internet )?es de (\d{1,5})\s*(?:megas|mb|mbps|megabits|mega)\b|"
                     r"\bpago (?:por )?(\d{1,5})\s*(?:megas|mbps|mb) de internet\b|\btengo (?:un plan de )?(\d{1,5}) megas(?: de internet)?\b")
NM_OFF = re.compile(r"\b(?:deja de|ya no|no)\s+vigil\w+\s+(?:el |mi )?internet\b")
NM_ON = re.compile(r"\b(?:vigila|anota|registra)\s+(?:el |mi |las caidas del? )?internet\b")


def nm_parse(t):
    m = NM_PLAN.search(t)
    if m:
        return ("plan", int(next(g for g in m.groups() if g)))
    if NM_OFF.search(t):
        return ("no_vigilar", None)
    if NM_REPORT.search(t):
        return ("informe", None)
    if NM_ON.search(t):
        return ("vigilar", None)
    return None


# ════════════════════════════════════════════════════════════════ 4. FONDO DE PANTALLA DEL DÍA
BING_URL = "https://www.bing.com/HPImageArchive.aspx?format=js&idx=0&n=1&mkt=es-ES"
APOD_URL = "https://api.nasa.gov/planetary/apod?api_key=DEMO_KEY&thumbs=false"


def parse_bing(data):
    imgs = (data or {}).get("images") or []
    if not imgs:
        return None
    im = imgs[0]
    base = im.get("urlbase") or ""
    path = base + "_1920x1080.jpg" if base else im.get("url", "")
    if not path.startswith("/"):
        return None
    cr = im.get("copyright", "")
    m = re.match(r"^(.*?)\s*\(©\s*(.+)\)\s*$", cr)
    lugar, credito = (m.group(1), m.group(2)) if m else (cr, "")
    return {"fuente": "bing", "fecha": im.get("startdate", ""), "titulo": im.get("title") or lugar, "lugar": lugar,
            "credito": credito, "url": "https://www.bing.com" + path, "texto": ""}


def parse_apod(data):
    if not data or data.get("media_type") != "image":
        return None
    url = data.get("hdurl") or data.get("url") or ""
    if not url.startswith("https://"):
        return None
    return {"fuente": "nasa", "fecha": data.get("date", ""), "titulo": data.get("title", ""), "lugar": "",
            "credito": re.sub(r"\s+", " ", data.get("copyright") or "NASA").strip(), "url": url, "texto": data.get("explanation", "")}


def pick_source(setting, day_ord):
    if setting == "alternar":
        return "nasa" if day_ord % 2 == 0 else "bing"
    return "nasa" if setting == "nasa" else "bing"


def explain_prompt(info):
    if info.get("fuente") == "nasa":
        return ("Esta es la explicación oficial de la NASA de la imagen astronómica del día, en inglés. Cuéntala en español, en 2 o 3 "
                "frases sencillas y con un dato curioso, sin agregar nada que no diga el texto.\n\nTítulo: "
                f"{info.get('titulo', '')}\n\n{info.get('texto', '')[:3000]}")
    if info.get("fuente") == "commons":
        return ("Este es el título de una foto de Wikimedia Commons. En 1 o 2 frases en español, di qué muestra y un dato del que estés seguro; si el título no alcanza, di solo qué muestra.\n\n"
                f"Título: {info.get('titulo', '')}")
    return ("Esta es la foto del día de Bing. En 2 frases en español, di qué muestra y un dato curioso del lugar. Usa solo datos de los "
            f"que estés seguro; si no sabes nada del lugar, di solo qué muestra.\n\nTítulo: {info.get('titulo', '')}\nDescripción: {info.get('lugar', '')}")


def explain_fallback(info):
    if not info:
        return "Todavía no le he puesto ningún fondo."
    who = f" Foto de {info['credito']}." if info.get("credito") else ""
    if info.get("fuente") == "nasa":
        return f"Es la imagen astronómica del día de la NASA: «{info.get('titulo', '')}».{who}"
    if info.get("fuente") == "commons":
        return f"Es una foto de Wikimedia Commons: «{info.get('titulo', '')}».{who}"
    place = info.get("lugar") or ""
    return (f"Es la foto del día de Bing: «{info.get('titulo', '')}»" + (f", {place}" if place and place != info.get("titulo") else "")
            + f".{who}")


WALL_WHAT = re.compile(r"\bque\s+(?:es|muestra|hay en|lugar es)\s+(?:este|el|mi|ese)\s+fondo(?: de pantalla)?\b|\bde donde es\s+(?:este|el|ese)\s+fondo\b|"
                       r"\bque (?:foto|imagen) (?:es la del|tengo de) fondo\b")
WALL_PREV = re.compile(r"\b(?:vuelve|regresa|devuelveme|pon(?:me)?|deja)\s+(?:a |al |el |mi )?(?:mi )?fondo(?: de pantalla)?\s+(?:anterior|de antes|original|que tenia|de siempre)\b|"
                       r"\bquita(?:me)?\s+(?:el\s+)?fondo del dia\b")
WALL_OFF = re.compile(r"\b(?:deja de|ya no|no (?:me )?)\s*cambi\w*\s+(?:mas\s+)?(?:el\s+)?fondo\b|\bdesactiva (?:el )?fondo del dia\b")
WALL_DAILY = re.compile(r"\b(?:cambia(?:me)?|pon(?:me)?|ponle)\s+(?:un |el |otro )?fondo(?: de pantalla| del escritorio)?\s+(?:nuevo\s+)?(?:cada dia|todos los dias|diario|cada manana)\b|"
                        r"\bactiva (?:el )?fondo del dia\b|\bfondo (?:de pantalla )?(?:del dia|diario) (?:automatico|todos los dias|cada dia)\b")
WALL_NOW = re.compile(r"\b(?:cambia(?:me)?|pon(?:me)?|ponle|dame|quiero)\s+(?:un |el |otro |una )?(?:nuevo )?fondo\s+"
                      r"(?:(?:de pantalla|del escritorio|del (?:computador|pc))\b(?!\s+(?:de|a|en|con)\s+(?:la|esta|esa|una|mi)\s+(?:foto|imagen))|"
                      r"(?:del dia|de hoy|de la nasa|de bing|astronomico|espacial|nuevo)\b)|\bfondo de pantalla del dia\b")
WALL_SAVE = re.compile(r"\bguarda(?:me)?\s+(?:este|el|ese)\s+fondo\b")


WALL_TEMA = re.compile(r"^(?:jarvis\s+)?(?:pon(?:me)?|ponle|usa|quiero)\s+(?:como|de)\s+fondo(?: de pantalla| del escritorio)?\s+(?:una?s?\s+)?(?:(?:foto|imagen|paisaje)s?\s+(?:de|del|con)\s+)?(.{3,60})$|"
                       r"^(?:jarvis\s+)?(?:pon(?:me)?|ponle|usa|quiero)\s+(?:una?s?\s+)?(?:foto|imagen)\s+(?:de|del|con)\s+(.{3,60}?)\s+(?:como|de)\s+fondo(?: de pantalla| del escritorio)?$|"
                       r"^(?:jarvis\s+)?(?:cambia(?:me)?|pon(?:me)?)\s+(?:el |un )?fondo(?: de pantalla| del escritorio)?\s+(?:de|con|por)\s+(?:una?s?\s+)?(?:(?:foto|imagen)\s+(?:de|del|con)\s+)?(.{3,60})$")


def wall_tema(t):
    """12.139: «pon de fondo unas montañas nevadas» → «montañas nevadas»."""
    m = WALL_TEMA.match(t)
    q = next((g for g in m.groups() if g), "").strip() if m else ""
    return "" if re.search(r"^(?:musica|cancion|sonido|lluvia de|ruido|pantalla|escritorio|computador|pc\b|bing|la nasa|nasa|esta|esa|este|ese|mi|la foto|la imagen|hoy|siempre|antes|(?:foto|imagen)$)|\bdia\b|\bvolumen\b", q) else q


def commons_url(q):
    return "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrlimit": 30, "gsrsearch": q + " filetype:bitmap filew:>1900",
                                                                                "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 2560})


def parse_commons(d, evita=()):
    """La primera foto apaisada y grande que no se haya puesto ya. → info como la de Bing, o None."""
    for p in sorted(((d.get("query") or {}).get("pages") or {}).values(), key=lambda p: p.get("index", 99)):
        i = (p.get("imageinfo") or [{}])[0]
        u, w, h = i.get("thumburl") or i.get("url") or "", i.get("width") or 0, i.get("height") or 1
        if i.get("mime") not in ("image/jpeg", "image/png") or w < 1900 or not 1.3 <= w / h <= 2.4 or p.get("title") in evita or not u.startswith("https://upload.wikimedia.org/"):
            continue
        m = {k: re.sub(r"<[^>]+>", "", str((i.get("extmetadata") or {}).get(k, {}).get("value", ""))).strip() for k in ("Artist", "LicenseShortName")}
        t = re.sub(r"\.\w{3,4}$", "", re.sub(r"^\w+:", "", p.get("title", ""))).replace("_", " ")
        return {"fuente": "commons", "fecha": "", "titulo": t[:90], "lugar": "", "credito": " · ".join(x[:60] for x in m.values() if x), "url": u, "texto": "", "id": p.get("title")}
    return None


def wall_parse(t):
    if WALL_WHAT.search(t):
        return "que_es"
    if WALL_PREV.search(t):
        return "anterior"
    if WALL_OFF.search(t):
        return "no_diario"
    if WALL_SAVE.search(t):
        return "guardar"
    if WALL_DAILY.search(t):
        return "diario"
    if WALL_NOW.search(t):
        return "ahora"
    return None


def wall_source_in(t):
    if re.search(r"\bnasa\b|\bastronomic\w*|\bespacial\b|\bdel espacio\b", t):
        return "nasa"
    if re.search(r"\bbing\b", t):
        return "bing"
    return ""


def cover_box(w, h, W, H):
    """Escala para cubrir W×H (recortando lo que sobre) → (ancho, alto, x, y)."""
    s = max(W / w, H / h)
    nw, nh = round(w * s), round(h * s)
    return nw, nh, (W - nw) // 2, (H - nh) // 2


def fit_box(w, h, W, H):
    """Escala para caber entera en W×H → (ancho, alto, x, y)."""
    s = min(W / w, H / h)
    nw, nh = round(w * s), round(h * s)
    return nw, nh, (W - nw) // 2, (H - nh) // 2


# ════════════════════════════════════════════════════════════════ 12.96.1: ¿POR QUÉ EL CELULAR NO LLEGA?
def _virtual_ip(ip):
    """Direcciones típicas de adaptadores virtuales (WSL, Hyper-V, Docker, VirtualBox, zona Wi-Fi del propio PC)."""
    a = ipaddress.ip_address(ip)
    return a in ipaddress.ip_network("172.16.0.0/12") or ip.startswith(("192.168.56.", "192.168.137.", "192.168.99."))


def rank_ips(ips, default=""):
    """IPv4 de este equipo → las de red de casa, la más probable primero. «default» es la que usa Windows para salir a
    internet (la de la wifi o el cable de verdad, salvo con VPN)."""
    out = []
    for ip in [default] + list(ips):
        try:
            a = ipaddress.ip_address(ip)
        except ValueError:
            continue
        if a.version != 4 or not a.is_private or a.is_loopback or a.is_link_local or ip in out:
            continue
        out.append(ip)

    def key(ip):
        virt = _virtual_ip(ip)
        return (virt, 0 if ip == default else 1, 0 if ip.startswith("192.168.") else 1 if ip.startswith("10.") else 2)
    return sorted(out, key=key)


def fw_verdict(rules, profile):
    """Reglas de entrada del firewall para Jarvis («Allow|Private», «Block|Public», «Allow|Any»…) y el tipo de red actual →
    'permitido' | 'bloqueado' | 'sin_regla' | '' (no se sabe)."""
    if not profile:
        return ""
    allow = block = False
    for r in rules or []:
        action, _, prof = str(r).partition("|")
        profs = {p.strip().lower() for p in prof.split(",")}
        if "any" in profs or profile.lower() in profs:
            if action.strip().lower() == "block":
                block = True
            elif action.strip().lower() == "allow":
                allow = True
    return "bloqueado" if block else "permitido" if allow else "sin_regla"


def xf_diagnosis(profile, verdict, ips, seen_phone, others_fw=(), neighbors=None, server_ok=True):
    """→ lista de (id, consejo), el más probable primero, para cuando el celular no abre la página.
    others_fw: firewalls de otros programas (McAfee, Norton…); neighbors: cuántos aparatos además del módem se ven en la
    wifi (None = no se sabe); server_ok: el servidor del celular contesta en este computador."""
    tips = []
    if seen_phone:
        return tips
    if not server_ok:
        tips.append(("servidor", "El servidor del celular no está contestando en este computador. Cierre Jarvis por completo y "
                     "vuelva a abrirlo; si sigue igual, puede que otro programa esté usando el puerto (cámbielo en Ajustes › Windows y celular)."))
    if profile.lower() == "public":
        tips.append(("red_publica", "Windows tiene esta wifi marcada como red pública y ahí no deja que el celular entre. "
                     "Cámbiela a privada: Configuración › Red e Internet › Wi-Fi › (su red) › Tipo de perfil de red: Privada."))
    if verdict == "bloqueado":
        tips.append(("firewall", "El firewall de Windows tiene bloqueado a Jarvis. En «Permitir una aplicación a través del Firewall», "
                     "busque Jarvis (o Python) y marque la casilla «Privada»."))
    elif verdict == "sin_regla":
        tips.append(("firewall", "El firewall de Windows no tiene permiso para Jarvis. En «Permitir una aplicación a través del Firewall», "
                     "pulse «Cambiar la configuración», luego «Permitir otra aplicación», escoja Jarvis y marque «Privada»."))
    others = [o for o in others_fw if o]
    if others:
        tips.append(("otro_firewall", f"Este computador tiene además el firewall de {_join(others)}, que puede bloquear al celular aunque "
                     "Windows lo permita. Abra ese programa y permita a Jarvis en la red de la casa (o apague su firewall un momento "
                     "para probar y vuelva a encenderlo)."))
    if neighbors == 0:
        tips.append(("aislamiento", "En su wifi no veo ningún otro aparato además del módem, ni siquiera el celular: lo más probable "
                     "es que el módem no deje que los aparatos se vean entre sí («aislamiento de clientes» o «AP isolation»). "
                     "Revise que el celular no esté en la red de invitados ni en otra wifi del mismo módem (por ejemplo la de 5G); "
                     "si es la misma, pídale al operador que desactive el aislamiento, o conecte el computador a la zona Wi-Fi del celular."))
    if len(ips) > 1:
        tips.append(("otra_ip", "Este computador tiene varias direcciones; si el código no abre, pruebe con las otras (abajo)."))
    if neighbors != 0:
        tips.append(("aislamiento", "Algunas redes de invitados, del colegio o de algunos módems no dejan que los aparatos se vean "
                     "entre sí. Si nada de lo anterior sirve, pruebe con la wifi principal de la casa o con la zona Wi-Fi del celular."))
    return tips


URGENT_TIPS = ("servidor", "red_publica", "firewall", "otro_firewall")


def xf_checklist(d):
    """Resultado de la revisión → [(estado, texto)] con estado 'ok' | 'mal' | 'ojo' | '?' para mostrar en la ventana."""
    out = []
    if d.get("servidor") is not None:
        out.append(("ok", "El servidor del celular está encendido") if d["servidor"] else ("mal", "El servidor del celular no contesta"))
    p = (d.get("perfil") or "").lower()
    out.append(("ok", "La wifi está como red privada") if p in ("private", "domainauthenticated")
               else ("mal", "La wifi está como red pública") if p == "public" else ("?", "No pude saber si la red es pública o privada"))
    fw = d.get("firewall")
    out.append({"permitido": ("ok", "El firewall de Windows deja entrar a Jarvis"), "bloqueado": ("mal", "El firewall de Windows bloquea a Jarvis"),
                "sin_regla": ("mal", "El firewall de Windows no tiene permiso para Jarvis"), "apagado": ("ok", "El firewall de Windows está apagado"),
                }.get(fw, ("?", "Todavía no sé si el firewall de Windows deja entrar a Jarvis") if d.get("revisando") else
                      ("?", "No pude revisar el firewall de Windows")))
    others = [o for o in d.get("otros_fw") or [] if o]
    out.append(("ojo", "Hay otro firewall: " + _join(others)) if others else ("ok", "No hay otro programa de firewall"))
    n = d.get("vecinos")
    if n is not None:
        out.append(("ok", f"Veo {n} aparato{'s' if n != 1 else ''} más en la wifi (no hay aislamiento)") if n
                   else ("mal", "No veo ningún otro aparato en la wifi: el módem parece aislarlos"))
    return out
