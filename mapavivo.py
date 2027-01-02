"""12.88: el mapa de Jarvis en vivo. Lógica pura.

build(repo) lee el código (sin ejecutarlo) y arma las áreas, las piezas y cuánto se usan entre sí. En la versión
ejecutable no está el código fuente: ahí se usa static/mapa/datos.json, que se genera con este mismo build().
trace(frame, known) dice qué piezas están trabajando ahora mismo, mirando la cadena de llamadas.
"""
import ast
import json
import os
import re
from collections import Counter, defaultdict

AREAS = [
    ("voz", "Voz y oído", r"^(escucha|voz|vozlocal|kokoro_voz|descargar_voz|fish68|parakeet.*|humano.*|transcribir|subtitulos|dictadolimpio|"
     r"cortesia|interprete87|vivo|vivo4|vivoqr|podcast156|envivo|audio_compat|agilidad|agil|guiavoz)$"),
    ("ia", "Cerebro (IA)", r"^(ia|cerebro.*|enrutador|ialocal|sabermapa|saber156|menu157|numeros|numeros158|permisosapp|permisos158|redlenta|redlenta158|transcribe1|transcribe158|consejero|consejero159|relevo159|cristal|cristal159|tablerotutor|tutor160|simultaneo160|decide160|recordable|recuerda160|chats|chats161|caracteres|caracter161|motor|motorlocal|nvmodelos|ligero.*|estadoia|iaencasa|autoia|auto155|comprension|frasesnl|razonar|"
     r"calidad|respcache|rapido.*|afinar|afina\d+|verificar|escudo|seguro76|envios|mcp_cliente|jarvis_mcp|conectores|conectar|herramientas|"
     r"habilidades|guias|investigar|buscar|motores\d*|agentes|biblio76|biblioref|fuentes|ytinvestiga|youtube156|aprende|aprendizaje|errores|confianza|instante|instantes|"
     r"cerebrolocal|visual|claro81|conexion\d*|excelencia77|choques|pulir57|nuevas52|funciones70|listo71|auto72|general66|modos|reglas|mapavivo.*|personas|mejora|misiones|agenteweb|memoria123|mejora123|misiones123|web123|centro123|manos|manos124|alto124|encargos|encargos128|tramites|tramites128|vozid|vozid129|oidos130|aprendidos129)$"),
    ("aula", "Aula y docencia", r"^(practica122|aula.*|clase.*|docente.*|estudiantes|seguimiento|horario|boletin.*|examenes|icfes|saber|tecnoreto|retos|zeti|"
     r"calificar|revision|maestria|maestro|tutoria|lecciones|planeacion|periodos|recuperacion|convivencia|colegio.*|cole67|festivos|"
     r"calendario_cali|classroom|gintegra|plataformas|llenador|omr|practica|ensayo.*|escritura.*|juegos|aventura.*|pizarra|pizarron|tablero|"
     r"salon.*|diarioclase|portafolio|asignaturas|catalogo_docente|entregas|formularios|drivedocente|acumulado|ano70|anual|informes|enclase|"
     r"particular|cursopersonal|vocacional|pasoapaso|procedimiento|solucion|kit|comision|ascenso|areas|clausura|cierre54|banco|semana|"
     r"semanal|exposicion|proyectos|clasevoz|clasevoz131|ticket|tareas|accesible|consolidar|formas|formas132|maravillas\d*|estelar\d*|explica)$"),
    ("crear", "Crear (documentos, imágenes, video)", r"^(documentos|adjuntos|adjuntar|estudio.*|imagen.*|imagenes|qwenimg\d*|recorte\d*|agentico|superagente|superagente132|caminos|caminos138|antigravity|antigravity133|mostrar|filmapagina|filma153|sugerir|sugerir154|muestra|muestra152|maneras|antisesion134|honesto|honesto135|criterio|criterio136|programas|programas132|calcexacto|planes\d*|unallamada|estilo\d*|graficadora|graficas|"
     r"diagrama.*|infografia|generador|videos|videomate|videoia63|estudiocine|cine|flowcine|flow144|cinegemini|cinegemini145|lovable|lovable146|collage|collagepinta|collage140|tutorial|tutorial143|doblaje|doblaje143|clasepagina|clasepagina143|animadeck|presenta161|ambiente|ambiente143|escena.*|solidos3d|phet|libro|exportar|conversiones|"
     r"mathtext|mates|pictos|misherramientas|modocodigo|codigo|humanizar|pulido|estilo.*|oficina|paginas|mezclas|guiaviva|animar|"
     r"crear_accesos|silencios|medios124|medios|laminas|laminas137|historieta|historieta128|comparadoc|comparadoc129|dictado|dictado129)$"),
    ("vida", "Vida diaria y hogar", r"^(hogar.*|casa|salud|panelsalud|dinero|divisas|compras|comprador|diaadia|vidadiaria|vidapractica|familia|"
     r"personal|agenda|notas|calendario|rutinas|renta|nocturno|turnonoche|memorianoche|nomolestar|sismos|estafas|infodia|tendencias|momento|"
     r"animo|perfil|recuerdos|atencion|diario|bitacora|eventos|proactivo|novedades|temporizadores|vigilante|retro|secreto|automaticos|"
     r"automatico|puente\d*|tele\d*|telesam|puntero\d*|velada\d*|ajedrez\d*|tarjetas|asistente\d*|plandia\d*|interrumpir|avisos126|autorevisa|revisa156|chist|convocatorias|convocatorias156|iniciativa|iniciativa138|foco|temas|atento137|mapa161|habitos|habitos129|vistos|vistos154|flujos|flujos154)$"),
    ("comunica", "Comunicación", r"^(correo|gmail|gcorreo|whatsapp|celular|avisos|conecta|colegas|compartir|reunion|aprobaciones|bandeja|atento|"
     r"compromisos|gservicios|alcance|copianube|sincel|sincel126|reunionpc|grabapc128|grabacel128|responder|responder129|unabandeja|bandeja154|timbre154|cuentasgoogle|cuentas161)$"),
    ("pc", "Computador y seguridad", r"^(equipo.*|pcsalud|medicopc|visorwin|visor161|relevo162|celular163|windows_shell|ventanaactiva|misapps|aplicaciones|atajos|actualizar|respaldo|"
     r"copia|sincronizar|diagnostico|proteccion|candado|datos|empaquetar_version|descargar_modelo|consumo|servicios|integracion|autonomia|"
     r"skills|rapidez|selector|versiones|dominio|acomoda|acomoda139|vision139|manosvista|caraid|equipopc|copiloto|copiloto143|pcremoto|pcremoto143|perezoso|archivosid|ordenar|ordenar131|indice|indice132|cotidiano|cotidiano154|repaso|repaso154)$"),
    ("hud", "Pantalla (HUD y páginas)", r"^(web|hudplus|hudpro|panel|paneles|pildora|orbe\d*|orbeflot|orbenativo\d*|rostro|animado|pantalla|guiavisual|guia76|guiado|guiado137|capa137|ventanas.*|guia|"
     r"ayudante|catalogo|salonplus)$"),
]


def area(mod):
    if mod == "jarvis":
        return "centro"
    for k, _, rx in AREAS:
        if re.match(rx, mod):
            return k
    return "otros"


def _py_files(repo):
    for base in (repo, os.path.join(repo, "nucleo")):
        try:
            names = sorted(os.listdir(base))
        except OSError:
            continue
        for f in names:
            if f.endswith(".py") and f != "__init__.py":
                yield os.path.join(base, f)


def build(repo, version=""):
    """→ dict con areas, modules, edges, stats. Solo lee el código; no lo ejecuta."""
    trees, mods, defs = {}, {}, defaultdict(set)
    for path in _py_files(repo):
        mod = os.path.basename(path)[:-3]
        try:
            with open(path, encoding="utf-8") as fh:
                src = fh.read()
            tree = ast.parse(src)
        except (OSError, SyntaxError, UnicodeDecodeError):
            continue
        trees[mod] = tree
        fns = [n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        for n in fns:
            defs[n].add(mod)
        mods[mod] = {"id": mod, "area": area(mod), "fn": len(fns), "lines": src.count("\n") + 1,
                     "file": os.path.relpath(path, repo).replace(os.sep, "/")}
    unique = {n: next(iter(m)) for n, m in defs.items() if len(m) == 1}
    edges = Counter()
    for mod, tree in trees.items():
        for n in ast.walk(tree):
            tgt = None
            if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name):
                if n.value.id == "J" and n.attr in unique:
                    tgt = unique[n.attr]
                elif n.value.id in mods and n.value.id != mod:
                    tgt = n.value.id
            elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and mod == "jarvis" and n.func.id in unique:
                tgt = unique[n.func.id]
            if tgt and tgt != mod:
                edges[(mod, tgt)] += 1
    used = Counter()
    for (_, b), w in edges.items():
        used[b] += w
    for k, m in mods.items():
        m["used"] = used[k]
    return {"version": version,
            "areas": [{"id": k, "name": n} for k, n, _ in AREAS] + [{"id": "centro", "name": "Centro"}, {"id": "otros", "name": "Otros"}],
            "modules": list(mods.values()),
            "edges": [[a, b, w] for (a, b), w in edges.items()],
            "stats": {"modules": len(mods), "functions": sum(m["fn"] for m in mods.values()),
                      "lines": sum(m["lines"] for m in mods.values()), "calls": sum(edges.values())}}


def short_name(modname):
    """«nucleo.horario» → «horario»; «jarvis» → «jarvis»; lo de fuera (flask, threading…) → ''."""
    if not modname:
        return ""
    if modname.startswith("nucleo."):
        return modname[7:]
    return "jarvis" if modname == "__main__" else modname


def trace(frame, known, limit=40):
    """Las piezas de Jarvis en la cadena de llamadas, de la de afuera a la de adentro, sin repetir."""
    out, n = [], 0
    while frame is not None and n < limit:
        name = short_name(frame.f_globals.get("__name__", ""))
        if name in known and (not out or out[-1] != name):
            out.append(name)
        frame, n = frame.f_back, n + 1
    seen, chain = set(), []
    for m in reversed(out):
        if m not in seen:
            seen.add(m)
            chain.append(m)
    return chain


def save(data, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))


__all__ = ["AREAS", "area", "build", "short_name", "trace", "save"]
