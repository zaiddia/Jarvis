"""12.158 (lógica pura): números sobre los botones de la ventana: «numera los botones», «clic en el 2», «escribe hola en el 5»; y el círculo
de «¿dónde está…?». No usa IA."""
import re

import manos as MN

MAX = 99
UNI = {w: i for i, w in enumerate("cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciseis diecisiete dieciocho diecinueve veinte veintiuno veintidos "
                                  "veintitres veinticuatro veinticinco veintiseis veintisiete veintiocho veintinueve".split())}
UNI.update(un=1, una=1, primero=1, primer=1, segundo=2, tercero=3)
DEC = {"treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60, "setenta": 70, "ochenta": 80, "noventa": 90}


def numero(s):
    """«17», «diecisiete», «treinta y dos» → int o None"""
    s = MN.norm(s)
    if s.isdigit():
        return int(s)
    if s in UNI:
        return UNI[s]
    m = re.match(r"^(\w+)(?: y (\w+))?$", s)
    if m and m.group(1) in DEC and (not m.group(2) or 1 <= UNI.get(m.group(2), 0) <= 9):
        return DEC[m.group(1)] + UNI.get(m.group(2) or "cero", 0)
    return None


_J = r"^(?:jarvis )?(?:por favor )?"
_ON = re.compile(_J + r"(?:numera|numerame|enumera|enumerame)(?: (?:los |las |la |esta |mi )?(?:botones|controles|enlaces|opciones|pantalla|ventana|programa))?$|" + _J +
                 r"(?:muestra|muestrame|pon|ponme|ponle|activa|quiero)(?: los| unos)? numeros(?: (?:a|en|de|sobre) (?:los |la |esta |cada )?(?:botones|boton|pantalla|ventana|controles))?$")
_OFF = re.compile(_J + r"(?:quita|quitame|esconde|oculta|borra|apaga|desactiva|cierra)(?: los)? numeros(?: de .+)?$|" + _J + r"sin numeros$")
_N = r"(?:el |la |al |en |numero |boton |opcion )*(?P<n>\d{1,2}|\w+(?: y \w+)?)"
_CLIC = re.compile(_J + rf"(?:(?P<d>doble clic|clic derecho)|(?:haz |hazle |da |dale )?(?:clic|click)|pulsa|presiona|oprime|toca|abre|selecciona|marca)? ?{_N}$")
_ESC = re.compile(r"^\s*(?:jarvis[, ]+)?(?:escribe|pon|digita)\s+[«\"“]?(.+?)[»\"”]?\s+en\s+(?:el\s+|la\s+)?(?:n[uú]mero\s+|campo\s+|casilla\s+)*(\d{1,2}|\w+(?:\s+y\s+\w+)?)\s*[.!]?\s*$", re.I)


def orden(texto, puestos):
    """→ ("on",) · ("off",) · ("clic" | "doble" | "derecho", n) · ("escribe", texto, n) · None. Los números sueltos solo cuentan si se están viendo."""
    n = MN.norm(texto)
    if _ON.match(n):
        return ("on",)
    if not puestos:
        return None
    if _OFF.match(n):
        return ("off",)
    m = _ESC.match(str(texto))
    if m and numero(m.group(2)) is not None:
        return "escribe", m.group(1).strip(), numero(m.group(2))
    m = _CLIC.match(n)
    if m and numero(m.group("n")) is not None:
        return {"doble clic": "doble", "clic derecho": "derecho"}.get(m.group("d") or "", "clic"), numero(m.group("n"))
    return None


def escoge(items, area=None):
    """Los que se numeran: activos, sin repetidos ni cajas gigantes, de arriba abajo y de izquierda a derecha."""
    out, vistos = [], set()
    tope = area[2] * area[3] * 0.5 if area else 0
    for i in items:
        k = (i["x"] // 4, i["y"] // 4, i["w"] // 6, i["h"] // 6)
        if not i.get("activo", True) or k in vistos or tope and i["w"] * i["h"] > tope and i["tipo"] != "campo":
            continue
        if area and not (area[0] <= i["x"] + i["w"] // 2 < area[0] + area[2] and area[1] <= i["y"] + i["h"] // 2 < area[1] + area[3]):
            continue
        vistos.add(k)
        out.append(i)
    return sorted(out, key=lambda i: (round((i["y"] + i["h"] / 2) / 14), i["x"]))[:MAX]


def dibuja(items, area, escala=1.0):
    """Una etiqueta por control, en una lámina transparente del tamaño de la ventana (area: x, y, ancho, alto). → RGBA"""
    from PIL import Image, ImageDraw
    from graficas import _font
    s = max(1.0, min(3.0, escala))
    f = _font(int(13 * s), bold=True)
    im = Image.new("RGBA", (int(area[2]), int(area[3])), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    puestas, alto = [], int(18 * s)
    for n, i in enumerate(items, 1):
        t = str(n)
        an = int(d.textlength(t, font=f) + 9 * s)
        x, y = i["x"] - area[0], i["y"] - area[1]
        for px, py in ((x, y), (x + i["w"] - an, y), (x, y + i["h"] - alto), (x + i["w"] - an, y + i["h"] - alto), (x, y - alto), (x + an, y)):      # la primera esquina libre
            px, py = max(0, min(px, area[2] - an)), max(0, min(py, area[3] - alto))
            if all(px >= a + c or a >= px + an or py >= b + e or b >= py + alto for a, b, c, e in puestas):
                break
        puestas.append((px, py, an, alto))
        d.rounded_rectangle((px, py, px + an - 1, py + alto - 1), radius=int(4 * s), fill=(255, 214, 64, 245), outline=(30, 22, 0, 255), width=max(1, int(s)))
        d.text((px + an / 2, py + alto / 2), t, font=f, fill=(24, 18, 0, 255), anchor="mm")
    return im


def circulo(w, h, texto, abajo=True, escala=1.0):
    """Un óvalo rojo alrededor del control, con el texto. → (imagen, dx, dy), como guiado.marco."""
    from PIL import Image, ImageDraw
    from graficas import _font
    s = max(1.0, min(3.0, escala))
    f = _font(int(16 * s), bold=True)
    texto = str(texto)[:60]
    mx, my = int(max(16 * s, w * 0.21)), int(max(14 * s, h * 0.3))
    cw, ch = w + 2 * mx, h + 2 * my
    tw = int(ImageDraw.Draw(Image.new("L", (4, 4))).textlength(texto, font=f) + 24 * s) if texto else 0
    th = int(32 * s) if texto else 0
    W, H = max(cw, tw), ch + th + (int(6 * s) if th else 0)
    im = Image.new("RGBA", (int(W), int(H)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    top = 0 if abajo or not th else th + int(6 * s)
    d.ellipse((1, top + 1, cw - 2, top + ch - 2), outline=(255, 255, 255, 240), width=int(8 * s))
    d.ellipse((1 + 2 * s, top + 1 + 2 * s, cw - 2 - 2 * s, top + ch - 2 - 2 * s), outline=(229, 57, 53, 255), width=int(4 * s))
    if texto:
        y0 = H - th if abajo else 0
        d.rounded_rectangle((0, y0, tw - 1, y0 + th - 1), radius=int(9 * s), fill=(198, 40, 40, 245))
        d.text((12 * s, y0 + th / 2), texto, font=f, fill=(255, 255, 255, 255), anchor="lm")
    return im, mx, top + my


# ---------------------------------------------------------------- «¿dónde está el botón de imprimir?»
_DONDE = re.compile(_J + r"(?:(?:muestrame|ensename|senalame|marcame|dime|encierra|encierrame)(?: en (?:la )?pantalla)? )?(?:en )?(?:donde (?:esta|queda|encuentro|veo) )?"
                    r"(?:el |la |los |un )?(?:boton|opcion|menu|pestana|icono|casilla|campo|enlace|control)(?: (?:de|del|para|que dice))?(?: la| el)? (?P<x>.{2,60})$")
_PIDE_DONDE = re.compile(r"\b(?:donde|muestrame|ensename|senalame|marcame|encierra|encierrame)\b")


def donde(texto):
    """→ el nombre del botón que buscas, o "" """
    n = MN.norm(texto)
    m = _DONDE.match(n) if _PIDE_DONDE.search(n) else None
    return m.group("x").strip() if m else ""


def limpia_meta(meta):
    """«poner negrita» → «negrita»: lo que suele decir el botón."""
    return re.sub(r"^(?:(?:poner|cambiar|abrir|usar|hacer|activar|insertar|agregar|ver|el|la|los|las|un|una|de|del|en|boton|opcion|menu|para) )+", "", MN.norm(meta)).strip()


__all__ = ["MAX", "numero", "orden", "escoge", "dibuja", "circulo", "donde", "limpia_meta"]
