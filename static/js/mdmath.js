/* 11.8: formato de las respuestas de Jarvis (HUD y proyector): negritas, listas, tablas y fórmulas $…$ con KaTeX.
   Todo el texto se escapa antes; solo se inserta el HTML que genera KaTeX (con trust: false). */
(() => {
  "use strict";
  const SEG = /\$\$([\s\S]+?)\$\$|\\\[([\s\S]+?)\\\]|\\\(([\s\S]+?)\\\)|(?<![\\\w$])\$(?!\s)([^$\n]{1,400}?)(?<!\s)\$(?![\w$])/g;
  function esc(s) { return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }
  function tex(src, display) {
    if (window.katex) {
      try { return window.katex.renderToString(src, { throwOnError: false, displayMode: !!display, trust: false, strict: "ignore", output: "html" }); }
      catch (e) { /* cae al texto */ }
    }
    return `<code class="mathraw">${esc(src)}</code>`;
  }
  function inline(s) {
    return s.replace(/`([^`]+)`/g, "<code>$1</code>").replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>")
      .replace(/(^|[\s(«])\*([^*\n]+)\*(?=[\s.,;:!?)»]|$)/g, "$1<i>$2</i>").replace(/(^|[\s(«])_([^_\n]+)_(?=[\s.,;:!?)»]|$)/g, "$1<i>$2</i>")
      .replace(/(\b[a-zA-Z0-9)])\^(\d{1,2}|n)\b/g, "$1<sup>$2</sup>")                 // x^2 sin $…$: igual se ve bien
      .replace(/\bsqrt\(/g, "√(")
      .replace(/\[([^\]\n]{1,80})\]\((https?:\/\/[^\s)]+)\)/g, '<a class="mdlink" href="$2" title="$2">$1</a>');                       // 12.31: [Medio](https://…): la fuente de una noticia
  }
  // 12.81: respuestas con dibujo. La IA solo manda datos (```visual {json}```); aquí se dibujan con plantilla propia
  // y todo el texto se escapa: no se ejecuta nada de la IA.
  const VIS = /```visual\s*([\s\S]*?)```/gi;
  const ACC = "#4fc3f7";
  function str(x, n) { return String(x == null ? "" : x).replace(/\s+/g, " ").trim().slice(0, n); }
  function visual(body) {
    let d;
    try { d = JSON.parse(String(body).trim()); } catch (e) { return ""; }
    if (!d || typeof d !== "object") return "";
    const tipo = str(d.tipo, 20).toLowerCase().replace(/ /g, "_").replace("línea", "linea");
    const title = str(d.titulo, 80) ? `<div style="font-weight:600;margin:0 0 6px">${esc(str(d.titulo, 80))}</div>` : "";
    const box = (inner) => `<div class="mdvis" style="border:1px solid rgba(79,195,247,.35);border-radius:12px;padding:10px 12px;margin:8px 0">${title}${inner}</div>`;
    if (tipo === "barras") {
      const rows = (Array.isArray(d.datos) ? d.datos : []).map((it) => Array.isArray(it) ? it : [it && (it.nombre || it.etiqueta), it && it.valor])
        .map(([a, b]) => [str(a, 40), Number(String(b).replace(",", "."))]).filter(([a, b]) => a && Number.isFinite(b)).slice(0, 12);
      if (rows.length < 2) return "";
      const max = Math.max(...rows.map(([, b]) => Math.abs(b))) || 1, u = str(d.unidad, 14);
      return box(rows.map(([a, b]) => `<div style="display:flex;align-items:center;gap:8px;margin:3px 0">
<span style="flex:0 0 32%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap" title="${esc(a)}">${esc(a)}</span>
<span style="flex:1;background:rgba(127,127,127,.15);border-radius:6px;height:14px"><span style="display:block;height:14px;border-radius:6px;background:${ACC};width:${Math.max(2, Math.round(Math.abs(b) / max * 100))}%"></span></span>
<span style="flex:0 0 auto;min-width:3.5em;text-align:right">${esc(b.toLocaleString("es-CO"))}${u ? " " + esc(u) : ""}</span></div>`).join(""));
    }
    if (tipo === "linea_tiempo") {
      const ev = (Array.isArray(d.eventos) ? d.eventos : []).map((it) => Array.isArray(it) ? it : [it && it.fecha, it && (it.texto || it.evento)])
        .map(([a, b]) => [str(a, 24), str(b, 140)]).filter(([a, b]) => a && b).slice(0, 12);
      if (ev.length < 2) return "";
      return box(`<div style="border-left:2px solid ${ACC};margin-left:6px;padding-left:12px">` + ev.map(([a, b]) =>
        `<div style="position:relative;margin:6px 0"><span style="position:absolute;left:-18px;top:5px;width:10px;height:10px;border-radius:50%;background:${ACC}"></span>
<b>${esc(a)}</b> · ${esc(b)}</div>`).join("") + "</div>");
    }
    if (tipo === "pasos") {
      const ps = (Array.isArray(d.pasos) ? d.pasos : []).map((p) => str(p, 180)).filter(Boolean).slice(0, 8);
      if (ps.length < 2) return "";
      return box(ps.map((p, i) => `<div style="display:flex;gap:10px;align-items:flex-start;margin:5px 0">
<span style="flex:0 0 24px;height:24px;border-radius:50%;background:${ACC};color:#0e1116;font-weight:700;text-align:center;line-height:24px">${i + 1}</span>
<span>${esc(p)}</span></div>`).join(""));
    }
    return "";
  }
  function md(text) {
    const maths = [], vis = [];
    let src = String(text || "").replace(VIS, (m, body) => { vis.push(visual(body)); return `\n\u0001${vis.length - 1}\u0001\n`; })
      .replace(/```visual[\s\S]*$/i, "");                                       // un bloque sin cerrar no se muestra
    src = src.replace(SEG, (m, a, b, c, d) => {
      const f = a ?? b ?? c ?? d, display = a != null || b != null;
      maths.push(tex(f.trim(), display));
      return `\u0000${maths.length - 1}\u0000`;
    });
    const lines = esc(src).split("\n");
    let out = "", list = "", i = 0;
    const close = () => { if (list) { out += `</${list}>`; list = ""; } };
    const isRow = (ln) => /^\s*\|.*\|\s*$/.test(ln);
    while (i < lines.length) {
      const ln = lines[i];
      let m;
      if (isRow(ln) && i + 1 < lines.length && /^\s*\|[\s:|-]+\|\s*$/.test(lines[i + 1])) {      // tabla
        close();
        const cells = (r) => r.trim().replace(/^\||\|$/g, "").split("|").map((c) => inline(c.trim()));
        out += "<div class=\"mdt\"><table><thead><tr>" + cells(ln).map((c) => `<th>${c}</th>`).join("") + "</tr></thead><tbody>";
        i += 2;
        while (i < lines.length && isRow(lines[i])) { out += "<tr>" + cells(lines[i]).map((c) => `<td>${c}</td>`).join("") + "</tr>"; i++; }
        out += "</tbody></table></div>";
        continue;
      }
      if ((m = ln.match(/^\s*\u0001(\d+)\u0001\s*$/))) { close(); out += vis[Number(m[1])] || ""; i++; continue; }
      if ((m = ln.match(/^\s*(?:[-•*]|·)\s+(.*)$/))) { if (list !== "ul") { close(); out += "<ul>"; list = "ul"; } out += `<li>${inline(m[1])}</li>`; }
      else if ((m = ln.match(/^\s*\d+[.)]\s+(.*)$/))) { if (list !== "ol") { close(); out += "<ol>"; list = "ol"; } out += `<li>${inline(m[1])}</li>`; }
      else if ((m = ln.match(/^\s*#{1,4}\s+(.*)$/))) { close(); out += `<p class="mdh">${inline(m[1])}</p>`; }
      else { close(); out += ln.trim() ? `<p>${inline(ln)}</p>` : ""; }
      i++;
    }
    close();
    return out.replace(/\u0000(\d+)\u0000/g, (m, k) => maths[Number(k)] || "");
  }
  function plain(text) { return String(text || "").replace(VIS, "").replace(SEG, (m, a, b, c, d) => (a ?? b ?? c ?? d)); }
  function graphable(text) {
    const t = plain(text).replace(/\\cdot/g, "*").replace(/[{}\\]/g, "");
    const m = t.match(/\b(?:y|f\s*\(\s*x\s*\))\s*=\s*([0-9x+\-*/^().,²³√ ]*x[0-9x+\-*/^().,²³√ ]*)/);
    return m && m[1].trim().length >= 2 ? "y = " + m[1].trim().replace(/[.,]$/, "") : "";
  }
  window.JMD = { md, esc, plain, graphable, hasMath: (t) => { SEG.lastIndex = 0; return SEG.test(String(t || "")); } };
})();
