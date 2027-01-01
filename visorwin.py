"""12.161 (lógica pura): los errores que Windows anota en el Visor de eventos, en palabras normales: qué pasó, si importa y qué hacer.

Casi todo lo que aparece ahí es ruido. Aquí se junta lo repetido, se calla lo inofensivo y se destaca lo que de verdad daña: disco, memoria, apagones,
pantallas azules y programas que se cierran una y otra vez.
"""
import datetime
import re
import unicodedata

# Lo que Microsoft mismo dice que se puede ignorar, o que nadie puede arreglar y no afecta el uso
RUIDO = {("distributedcom", 10016), ("distributedcom", 10010), ("distributedcom", 10005), ("esent", 455), ("esent", 490), ("security-spp", 8198), ("security-spp", 16385), ("perflib", 1008), ("perflib", 1023),
         ("capi2", 4107), ("capi2", 513), ("user profiles service", 1534), ("tpm-wmi", 1796), ("devicesetupmanager", 131), ("schannel", 36871), ("schannel", 36887), ("schannel", 36874), ("winlogon", 4005),
         ("netbt", 4321), ("time-service", 134), ("sidebyside", 33), ("sidebyside", 35), ("sidebyside", 59), ("sidebyside", 63), ("volsnap", 36), ("bits-client", 16392), ("server", 2505), ("appmodel-runtime", 69)}
# (origen, número) → (gravedad 3 urgente · 2 conviene · 1 por si acaso, título, qué pasó, qué hacer, [(acción, texto)])
CONOCIDOS = {
    ("disk", 7): (3, "El disco tiene sectores dañados", "Windows no pudo leer una parte del disco.", "Guarda ya una copia de tus archivos importantes y luego revisa el disco. Si se repite, hay que cambiarlo.", [("copia", "Hacer copia de Jarvis"), ("chkdsk", "Copiar la orden para revisar el disco")]),
    ("disk", 11): (3, "Falla en la conexión del disco", "El disco o su cable respondieron mal.", "Si es una USB o un disco externo, prueba otro puerto u otro cable. Si es el disco interno, haz copia de tus archivos.", [("copia", "Hacer copia de Jarvis")]),
    ("disk", 51): (2, "El disco falló al guardar memoria", "Windows tuvo un error al escribir en un disco.", "Si pasó al sacar una USB, no es grave: expúlsala antes de quitarla. Si no, haz copia y revisa el disco.", [("chkdsk", "Copiar la orden para revisar el disco")]),
    ("disk", 153): (2, "El disco tarda en responder", "Windows tuvo que repetir una lectura o escritura.", "Si se repite mucho, haz copia de tus archivos y revisa el disco y su cable.", [("copia", "Hacer copia de Jarvis")]),
    ("ntfs", 55): (3, "Archivos del disco dañados", "La estructura de archivos del disco tiene errores.", "Cierra todo y revisa el disco: Windows lo repara al reiniciar.", [("chkdsk", "Copiar la orden para revisar el disco")]),
    ("ntfs", 137): (2, "El disco no terminó de guardar", "Suele pasar al quitar una USB sin expulsarla.", "Expulsa las memorias antes de sacarlas.", []),
    ("whea-logger", 18): (3, "Falla del procesador o la memoria", "El equipo mismo reportó un error de sus partes.", "Revisa que no se caliente y quita cualquier ajuste de velocidad. Si se repite, llévalo a revisión.", [("memoria", "Probar la memoria RAM")]),
    ("whea-logger", 1): (3, "Falla de una parte del equipo", "El equipo mismo reportó un error de sus partes.", "Si se repite, llévalo a revisión con esta fecha y hora.", [("memoria", "Probar la memoria RAM")]),
    ("bugcheck", 1001): (3, "Pantalla azul", "Windows se detuvo por un error grave y reinició.", "Actualiza Windows y los controladores. Si empezó al conectar algo nuevo, desconéctalo.", [("ms-settings:windowsupdate", "Buscar actualizaciones"), ("memoria", "Probar la memoria RAM")]),
    ("kernel-power", 41): (2, "El equipo se apagó de golpe", "Se fue la luz, se agotó la batería, se dejó pulsado el botón o se trabó.", "Si no fue la luz ni la batería, revisa que no se caliente y actualiza los controladores.", [("ms-settings:windowsupdate", "Buscar actualizaciones")]),
    ("display", 4101): (2, "El controlador de video se reinició", "La pantalla pudo parpadear o quedarse negra un momento.", "Actualiza el controlador de la tarjeta gráfica.", [("ms-settings:windowsupdate-optionalupdates", "Ver controladores nuevos")]),
    ("resource-exhaustion-detector", 2004): (2, "Se acabó la memoria", "Un programa usó casi toda la memoria del equipo.", "Cierra programas o pestañas que no uses.", [("cerrar_top", "Ver qué gasta más")]),
    ("windowsupdateclient", 20): (1, "No se pudo instalar una actualización", "Windows Update falló al instalar algo.", "Reinicia y vuelve a intentarlo.", [("ms-settings:windowsupdate", "Abrir Windows Update")]),
    ("volmgr", 161): (1, "No se guardó el informe de un fallo", "Windows no pudo escribir el archivo que deja una pantalla azul.", "Revisa que el disco tenga espacio libre.", [("temporales", "Liberar espacio")]),
    ("srv", 2013): (2, "El disco está casi lleno", "Windows avisó que queda poco espacio.", "Borra lo que no uses o mueve archivos a otra parte.", [("temporales", "Liberar espacio")]),
    ("kernel-boot", 29): (1, "El arranque rápido falló una vez", "Windows arrancó de la forma normal.", "No hay que hacer nada si no se repite.", []),
}
_SERVICIO = {7000, 7001, 7009, 7011, 7022, 7023, 7024, 7031, 7032, 7034}


def norm(t):
    t = "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", t).strip()


def origen(p):
    return re.sub(r"^microsoft[- ]windows[- ]", "", norm(p))


def script(horas, tope=400):
    """La orden de PowerShell. Solo lee; no necesita administrador."""
    return ("$e=@(); foreach($l in 'System','Application'){ $e += Get-WinEvent -FilterHashtable @{LogName=$l;Level=1,2;StartTime=(Get-Date).AddHours(-%d)} -MaxEvents %d -ErrorAction SilentlyContinue }; "
            "ConvertTo-Json -Compress -Depth 3 @($e | ForEach-Object { @{p=$_.ProviderName;i=$_.Id;n=$_.Level;t=$_.TimeCreated.ToString('s');d=@($_.Properties | Select-Object -First 6 | ForEach-Object { \"$($_.Value)\" });"
            "m=\"$($_.Message)\".Substring(0,[Math]::Min(400,\"$($_.Message)\".Length))} })") % (int(horas), int(tope))


def _sin_ruta(t):
    """Sin carpetas personales ni identificadores: lo que se muestra o se le cuenta a la IA."""
    t = re.sub(r"(?i)[a-z]:\\users\\[^\\\s\"']+", r"C:\\Users\\…", str(t or ""))
    t = re.sub(r"\bS-1-[\d-]{6,}\b|\{?[0-9a-fA-F]{8}-[0-9a-fA-F-]{20,}\}?", "…", t)
    return re.sub(r"\s+", " ", t).strip()


def explica(e):
    """Un evento → {"k", "peso", "titulo", "que", "haz", "botones"} o None si es ruido."""
    o, i = origen(e.get("p")), int(e.get("i") or 0)
    d = [str(x) for x in (e.get("d") or [])]
    if (o, i) in RUIDO:
        return None
    for (a, b), v in CONOCIDOS.items():
        if b == i and o.endswith(a) or (o, i) == (a, b):
            return {"k": f"{a}:{i}", "peso": v[0], "titulo": v[1], "que": v[2], "haz": v[3], "botones": v[4]}
    if i == 1001 and "pantalla azul" in norm(e.get("m")) or o == "wer-systemerrorreporting":
        v = CONOCIDOS[("bugcheck", 1001)]
        return {"k": "bugcheck:1001", "peso": v[0], "titulo": v[1], "que": v[2], "haz": v[3], "botones": v[4]}
    if o == "application error" and i == 1000 or o == "application hang" and i == 1002 or o == ".net runtime" and i == 1026:
        exe = next((m.group(0) for x in d + [str(e.get("m"))] if (m := re.search(r"[\w .+-]+\.exe\b", x, re.I))), "").strip() or "un programa"
        return {"k": "app:" + exe.lower(), "peso": 1, "app": exe, "titulo": f"{exe} {'dejó de responder' if i == 1002 else 'se cerró solo'}", "que": "El programa falló por su cuenta; Windows siguió bien.",
                "haz": "Si se repite, actualiza el programa o vuelve a instalarlo.", "botones": [("ms-settings:appsfeatures", "Abrir aplicaciones instaladas")]}
    if "service control manager" in o and i in _SERVICIO:
        s = _sin_ruta(d[0] if d and not d[0].isdigit() else (d[1] if len(d) > 1 else "")) or "Un servicio"
        return {"k": "serv:" + norm(s), "peso": 1, "titulo": f"El servicio «{s[:60]}» no funcionó bien", "que": "Un servicio de Windows o de un programa no arrancó o se detuvo.", "haz": "Si el programa al que pertenece te funciona, no hagas nada. Si no, vuelve a instalarlo.", "botones": []}
    if int(e.get("n") or 2) == 1:
        return {"k": f"{o}:{i}", "peso": 2, "titulo": "Error crítico de Windows", "que": _sin_ruta(e.get("m"))[:160] or f"{e.get('p')} ({i})", "haz": "Pídeme que te lo explique.", "botones": []}
    return {"k": f"{o}:{i}", "peso": 0, "titulo": f"{str(e.get('p') or 'Windows').replace('Microsoft-Windows-', '')} ({i})", "que": _sin_ruta(e.get("m"))[:160], "haz": "No parece afectar el uso.", "botones": []}


def _fecha(s):
    try:
        return datetime.datetime.fromisoformat(str(s)[:19])
    except ValueError:
        return None


def junta(eventos):
    """Los errores agrupados, lo importante primero. Un programa que se cae 3 veces o más sube de importancia."""
    g = {}
    for e in eventos if isinstance(eventos, list) else [eventos]:
        if not isinstance(e, dict) or not (x := explica(e)):
            continue
        t = _fecha(e.get("t"))
        y = g.setdefault(x["k"], dict(x, veces=0, ultimo="", detalle=_sin_ruta(e.get("m"))[:400], fuente=f"{e.get('p')} · {e.get('i')}"))
        y["veces"] += 1
        if t and t.isoformat() > y["ultimo"]:
            y["ultimo"] = t.isoformat()
    for y in g.values():
        if y["k"].startswith("app:") and y["veces"] >= 3:
            y["peso"] = 2
        if y["k"] == "kernel-power:41" and y["veces"] >= 3:
            y.update(peso=3, haz="Ya van varias veces. Revisa el cargador, la batería y que no se caliente; si sigue, llévalo a revisión.")
    return sorted(g.values(), key=lambda y: (-y["peso"], -y["veces"], y["k"]))


def nuevos(grupos, vistos, desde=""):
    """Lo que merece un aviso: importante (2 o 3) y que no se haya avisado ya. «vistos»: clave → fecha del último avisado."""
    return [y for y in grupos if y["peso"] >= 2 and y["ultimo"] > max(str(vistos.get(y["k"]) or ""), str(desde))]


def cuando(iso, ahora=None):
    t, n = _fecha(iso), ahora or datetime.datetime.now()
    if not t:
        return ""
    dias = (n.date() - t.date()).days
    return ("hoy" if dias == 0 else "ayer" if dias == 1 else f"hace {dias} días") + f" a las {t.hour % 12 or 12}:{t.minute:02d} {'a. m.' if t.hour < 12 else 'p. m.'}"


def cuenta(grupos, horas=168, ahora=None):
    """Lo que se dice en voz alta y en el chat."""
    imp = [y for y in grupos if y["peso"] >= 2]
    otros = [y for y in grupos if y["peso"] == 1]
    lapso = "las últimas 24 horas" if horas <= 24 else f"los últimos {round(horas / 24)} días"
    if not imp and not otros:
        return f"Windows no anotó errores que importen en {lapso}."
    v = lambda y: f" ({y['veces']} veces, la última {cuando(y['ultimo'], ahora)})" if y["veces"] > 1 else f" ({cuando(y['ultimo'], ahora)})"      # noqa: E731
    out = []
    if imp:
        out.append(f"Hay {len(imp)} cosa{'s' if len(imp) > 1 else ''} para atender en {lapso}:")
        out += [f"{n}. **{y['titulo']}**{v(y)}. {y['que']} {y['haz']}" for n, y in enumerate(imp[:5], 1)]
    else:
        out.append(f"Nada grave en {lapso}.")
    if otros:
        out.append("Menores: " + "; ".join(f"{y['titulo']}{v(y)}" for y in otros[:4]) + ".")
    return "\n".join(out)


_ORD = re.compile(r"\b(?:visor de eventos|errores? (?:de|del|en) (?:windows|sistema)|pantallas? azul(?:es)?|por que se (?:apago|reinicio|cerro|trabo) (?:el|mi|este) (?:pc|computador|equipo|portatil)|"
                  r"(?:que|cuales) errores (?:tiene|ha tenido|hubo en|hay en) (?:el|mi|este) (?:pc|computador|equipo|portatil))\b")
_EXP = re.compile(r"^(?:jarvis )?(?:explica(?:me)?|que significa|como (?:arreglo|soluciono|resuelvo)|ayudame con|soluciona|arregla) (?:el |la )?(?:error|problema)(?: (?:numero )?(\d+|uno|dos|tres|cuatro|cinco))?(?: de windows)?$")
_NUM = {"uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5}


def orden(t):
    """→ ("vigila", bool) | ("explica", n) | ("revisa", horas) | None."""
    n = re.sub(r"[¿?¡!.,]", "", norm(t))
    if re.search(r"\b(?:vigila|avisame de|avisa de|activa|enciende)\b.*\berrores (?:de|del) (?:windows|sistema)\b", n):
        return "vigila", True
    if re.search(r"\b(?:no (?:vigiles|me avises)|deja de (?:vigilar|avisarme)|desactiva|apaga)\b.*\berrores (?:de|del) (?:windows|sistema)\b", n):
        return "vigila", False
    m = _EXP.match(n)
    if m:
        g = m.group(1) or ""
        return ("explica", _NUM.get(g) or int(g or 1)) if g or "windows" in n else None
    if _ORD.search(n):
        return "revisa", 24 if re.search(r"\b(?:hoy|24 horas)\b", n) else 720 if "mes" in n.split() else 168
    return None


def prompt(y):
    """Para que la IA lo explique. Va sin rutas personales."""
    return ("Un docente ve este error en el Visor de eventos de Windows. Explícale en español sencillo, en menos de 130 palabras: qué significa, si es grave y qué hacer, en 2 a 4 pasos seguros que pueda hacer una persona sin conocimientos. "
            "No propongas tocar el Registro, descargar programas «reparadores» ni desactivar el antivirus. Si no estás seguro de la causa, dilo.\n"
            f"Origen: {y['fuente']}\nVeces: {y['veces']}\nTexto: {y['detalle'] or y['que']}")
