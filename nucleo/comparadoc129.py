"""12.129: sube dos documentos y di «compara estos dos documentos»: un Word con lo que se quitó en rojo y lo nuevo en verde.

Compara sin IA, así que nada sale de tu PC. La lógica está en comparadoc.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import os

import adjuntos
import comparadoc as CD
import conversiones
from nucleo import J

_EXCEL129 = (".xlsx", ".xlsm")


def _hojas129(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    try:
        return {ws.title: [list(f) for f in ws.iter_rows(max_row=5000, max_col=80, values_only=True)] for ws in wb.worksheets}
    finally:
        wb.close()


def cd129_run(a, b):
    """a: el de antes; b: el de ahora. Avisa y → ruta del informe o ''."""
    if J.Document is None:
        J.notify("Para el informe necesito python-docx: ejecuta instalar.bat.", "COMPARAR")
        return ""
    from docx.shared import RGBColor
    ext = [os.path.splitext(x["nombre"])[1].lower() for x in (a, b)]
    doc = J.Document()
    doc.add_heading("Qué cambió", 1)
    doc.add_paragraph(f"Antes: {a['nombre']}\nAhora: {b['nombre']}")
    if all(e in _EXCEL129 for e in ext):
        cs = CD.hojas(_hojas129(a["ruta"]), _hojas129(b["ruta"]))
        res = f"{len(cs)} diferencia{'s' if len(cs) != 1 else ''}" + (" (muestro las primeras 400)" if len(cs) == 400 else "")
        if cs:
            tb = doc.add_table(rows=1, cols=4)
            tb.style = "Table Grid"
            for c, h in zip(tb.rows[0].cells, ("Hoja", "Celda", "Antes", "Ahora")):
                c.text = h
            for f in cs:
                for c, v in zip(tb.add_row().cells, f):
                    c.text = str(v)
    else:
        txt = []
        for it in (a, b):
            s = adjuntos.text_of(it, 2_000_000)
            if it["tipo"] == "imagen" or adjuntos.is_scanned(it, s):
                J.notify(f"«{it['nombre']}» es una foto o un escaneo: primero sácale el texto («saca el texto») y compara los dos textos.", "COMPARAR")
                return ""
            txt.append(s)
        cs = CD.comparar(*txt)
        res = CD.resumen(cs)
        if cs:
            doc.add_paragraph("En rojo tachado, lo que se quitó. En verde, lo nuevo. ★ marca los cambios con números o fechas.")
        for c in cs:
            p = doc.add_paragraph()
            r = p.add_run(("★ " if c["dato"] else "") + c["tipo"].capitalize() + ": ")
            r.bold = True
            for k, s in c["partes"]:
                r = p.add_run(s + " ")
                if k == "quita":
                    r.font.strike, r.font.color.rgb = True, RGBColor(0xB3, 0x26, 0x1E)
                elif k == "pone":
                    r.font.color.rgb = RGBColor(0x1B, 0x7F, 0x3B)
    if not cs:
        J.notify(f"«{a['nombre']}» y «{b['nombre']}» dicen lo mismo.", "COMPARAR")
        return ""
    dst = conversiones._out(os.path.join(J.settings["output_dir"], "Comparaciones"), f"Cambios - {os.path.splitext(b['nombre'])[0]}", "docx")
    doc.save(dst)
    J.generated_files.add(dst)
    J.notify(f"Comparé «{a['nombre']}» con «{b['nombre']}»: {res}. El informe quedó en Comparaciones: {os.path.basename(dst)}.", "COMPARAR")
    return dst


def comparadoc129_voice(text, t):
    if not CD.pide(t):
        return False
    its = [i for i in adjuntos.recent(3600, 12) if i["tipo"] not in adjuntos.MEDIA]
    its.sort(key=lambda i: i["t"])
    if len(its) < 2:
        J.reply("Sube los dos documentos con el clip, primero el de antes y después el de ahora, y di «compara estos dos documentos».", "COMPARAR")
        return True
    a, b = its[-2:]
    J.reply(f"Comparo «{a['nombre']}» (antes) con «{b['nombre']}» (ahora)…", "COMPARAR")
    J.start_job("Comparando documentos", lambda: cd129_run(a, b), "comparar")
    return True


__all__ = ["cd129_run", "comparadoc129_voice"]
