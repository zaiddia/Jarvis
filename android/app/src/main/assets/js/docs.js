/* Hacer archivos en el celular: Word, PowerPoint y PDF, sin servicios de afuera. Jv.docs.hacer(tipo, {titulo, subtitulo, secciones}) → bytes */
(function (G) {
  "use strict";
  const Jv = G.Jv, X = (t) => String(t === null || t === undefined ? "" : t).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const utf = (t) => new TextEncoder().encode(t), CAB = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>';
  let T = null;
  function crc(b) { if (!T) { T = new Uint32Array(256); for (let i = 0; i < 256; i++) { let c = i; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; T[i] = c >>> 0; } } let c = 0xffffffff; for (let i = 0; i < b.length; i++) c = T[(c ^ b[i]) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; }
  function zip(fs) {
    const p = [], d = []; let pos = 0, tam = 0;
    const n = (v, k) => { const o = []; for (let i = 0; i < k; i++) o.push((v >>> (8 * i)) & 255); return o; };
    fs.forEach(([nom, t]) => { const b = typeof t === "string" ? utf(t) : t, q = utf(nom), h = n(20, 2).concat(n(0x800, 2), n(0, 2), n(0, 2), n(0x5c21, 2), n(crc(b), 4), n(b.length, 4), n(b.length, 4), n(q.length, 2), n(0, 2));
      const a = Uint8Array.from([0x50, 0x4b, 3, 4].concat(h)); p.push(a, q, b); const c = Uint8Array.from([0x50, 0x4b, 1, 2].concat(n(20, 2), h, n(0, 2), n(0, 2), n(0, 2), n(0, 4), n(pos, 4))); d.push(c, q); tam += c.length + q.length; pos += a.length + q.length + b.length; });
    return une(p.concat(d, [Uint8Array.from([0x50, 0x4b, 5, 6, 0, 0, 0, 0].concat(n(fs.length, 2), n(fs.length, 2), n(tam, 4), n(pos, 4), [0, 0]))]));
  }
  function une(l) { const o = new Uint8Array(l.reduce((s, x) => s + x.length, 0)); let i = 0; l.forEach((x) => { o.set(x, i); i += x.length; }); return o; }
  const REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships", PK = "http://schemas.openxmlformats.org/package/2006/";
  const rels = (l) => `${CAB}<Relationships xmlns="${PK}relationships">${l.map(([id, t, a]) => `<Relationship Id="${id}" Type="${REL}/${t}" Target="${a}"/>`).join("")}</Relationships>`;
  const tipos = (l) => `${CAB}<Types xmlns="${PK}content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>${l.map(([p, t]) => `<Override PartName="${p}" ContentType="application/vnd.openxmlformats-officedocument.${t}+xml"/>`).join("")}</Types>`;

  // ------------------------------------------------------------------ Word
  function word(d) {
    const p = (t, e, x) => `<w:p><w:pPr>${e ? `<w:pStyle w:val="${e}"/>` : ""}${x || ""}</w:pPr><w:r><w:t xml:space="preserve">${X(t)}</w:t></w:r></w:p>`, c = [p(d.titulo, "Title")];
    if (d.subtitulo) c.push(p(d.subtitulo, "Subtitle"));
    d.secciones.forEach((s) => { if (s.titulo) c.push(p(s.titulo, "Heading1")); (s.parrafos || []).forEach((t) => c.push(p(t))); (s.puntos || []).forEach((t) => c.push(p(t, "ListBullet"))); });
    const W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"', st = (id, n, r, q, b) => `<w:style w:type="paragraph" w:styleId="${id}"><w:name w:val="${n}"/>${b || '<w:basedOn w:val="Normal"/><w:next w:val="Normal"/>'}<w:qFormat/><w:pPr>${q}</w:pPr><w:rPr>${r}</w:rPr></w:style>`, f = (s, col) => `<w:b/><w:color w:val="${col}"/><w:sz w:val="${s}"/>`;
    return zip([["[Content_Types].xml", tipos([["/word/document.xml", "wordprocessingml.document.main"], ["/word/styles.xml", "wordprocessingml.styles"], ["/word/numbering.xml", "wordprocessingml.numbering"]])], ["_rels/.rels", rels([["rId1", "officeDocument", "word/document.xml"]])],
      ["word/_rels/document.xml.rels", rels([["rId1", "styles", "styles.xml"], ["rId2", "numbering", "numbering.xml"]])],
      ["word/document.xml", `${CAB}<w:document ${W}><w:body>${c.join("")}<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:body></w:document>`],
      ["word/styles.xml", `${CAB}<w:styles ${W}><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/><w:sz w:val="23"/><w:lang w:val="es-CO"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="140" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>${st("Title", "Title", f(48, "0B3A55"), '<w:spacing w:after="60" w:line="240" w:lineRule="auto"/>')}${st("Subtitle", "Subtitle", '<w:color w:val="5A6B7D"/><w:sz w:val="26"/>', '<w:spacing w:after="320"/>')}${st("Heading1", "heading 1", f(30, "14638C"), '<w:keepNext/><w:spacing w:before="320" w:after="100"/><w:outlineLvl w:val="0"/>')}${st("ListBullet", "List Bullet", "", '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr><w:spacing w:after="70"/>')}</w:styles>`],
      ["word/numbering.xml", `${CAB}<w:numbering ${W}><w:abstractNum w:abstractNumId="0"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="567" w:hanging="283"/></w:pPr></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>`]]);
  }

  // ------------------------------------------------------------------ PowerPoint (13,33 × 7,5 pulgadas)
  const E = (pul) => Math.round(pul * 914400), PNS = `xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="${REL}" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"`;
  const GRU = '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>';
  const fondo = (c) => `<p:bg><p:bgPr><a:solidFill><a:srgbClr val="${c}"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>`;
  const forma = (i, x, y, w, h, c) => `<p:sp><p:nvSpPr><p:cNvPr id="${i}" name="Forma ${i}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="${E(x)}" y="${E(y)}"/><a:ext cx="${E(w)}" cy="${E(h)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="${c}"/></a:solidFill><a:ln><a:noFill/></a:ln></p:spPr><p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="es-CO"/></a:p></p:txBody></p:sp>`;
  const caja = (i, tipo, x, y, w, h, ps, ancla) => `<p:sp><p:nvSpPr><p:cNvPr id="${i}" name="${tipo ? "Título" : "Texto"} ${i}"/><p:cNvSpPr txBox="${tipo ? 0 : 1}"/><p:nvPr>${tipo ? `<p:ph type="${tipo}"/>` : ""}</p:nvPr></p:nvSpPr><p:spPr><a:xfrm><a:off x="${E(x)}" y="${E(y)}"/><a:ext cx="${E(w)}" cy="${E(h)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr><p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" anchor="${ancla || "t"}"><a:normAutofit/></a:bodyPr><a:lstStyle/>${ps}</p:txBody></p:sp>`;
  const par = (t, tam, c, o) => { o = o || {}; return `<a:p><a:pPr algn="l"${o.v ? ' marL="342900" indent="-342900"' : ' marL="0" indent="0"'}><a:lnSpc><a:spcPct val="${o.l || 105}000"/></a:lnSpc><a:spcBef><a:spcPts val="0"/></a:spcBef><a:spcAft><a:spcPts val="${o.d === undefined ? 1200 : o.d}"/></a:spcAft>${o.v ? '<a:buClr><a:srgbClr val="1497D4"/></a:buClr><a:buFont typeface="Arial"/><a:buChar char="•"/>' : "<a:buNone/>"}</a:pPr><a:r><a:rPr lang="es-CO" sz="${tam}00"${o.b ? ' b="1"' : ""} dirty="0"><a:solidFill><a:srgbClr val="${c}"/></a:solidFill><a:latin typeface="Calibri"/></a:rPr><a:t>${X(t)}</a:t></a:r></a:p>`; };
  /** Cada sección, en las diapositivas que necesite para que la letra siga siendo grande. */
  function laminas(d) {
    const o = [];
    d.secciones.forEach((s) => { let l = [], n = 0; const todo = (s.puntos && s.puntos.length ? s.puntos : s.parrafos || []).map(String), va = () => { if (l.length) o.push({ t: s.titulo || d.titulo, l, v: todo.length > 1 }); l = []; n = 0; };
      todo.forEach((t) => { const r = Math.ceil(t.length / 72) + .4; if (l.length && (n + r > 8.5 || l.length >= 6)) va(); l.push(t); n += r; }); va(); });
    return o;
  }
  function pptx(d) {
    const ls = laminas(d), sl = [`${fondo("0B2233")}<p:spTree>${GRU}${forma(2, 0.9, 3.05, 1.1, .07, "35B6F2")}${caja(3, "ctrTitle", .9, 1.1, 11.4, 1.8, par(d.titulo, d.titulo.length > 60 ? 36 : 46, "FFFFFF", { b: 1, l: 92, d: 0 }), "b")}${caja(4, "", .9, 3.4, 11, 1.2, par(d.subtitulo || "", 22, "A9C7DA", { d: 0 }))}</p:spTree>`]
      .concat(ls.map((s) => { const larga = s.l.join("").length, tam = s.l.length <= 3 && larga < 260 ? 28 : larga < 520 ? 24 : 20;
        return `${fondo("FFFFFF")}<p:spTree>${GRU}${forma(2, 0, 0, .22, 7.5, "1497D4")}${caja(3, "title", .9, .55, 11.5, 1, par(s.t, s.t.length > 48 ? 30 : 36, "0B2233", { b: 1, l: 92, d: 0 }), "b")}${caja(4, "", .9, 1.95, 11.3, 4.9, s.l.map((t) => par(t, tam, "26343F", { v: s.v })).join(""))}</p:spTree>`; }));
    const n = sl.length, R = [...Array(n).keys()], base = (raiz, x) => `${CAB}<p:${raiz} ${PNS}>${x}</p:${raiz}>`, vacio = `<p:cSld><p:spTree>${GRU}</p:spTree></p:cSld>`, mapa = '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>';
    const col = (k, v) => `<a:${k}><a:srgbClr val="${v}"/></a:${k}>`, rell = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>', lin = `<a:ln w="9525">${rell}</a:ln>`, ef = "<a:effectStyle><a:effectLst/></a:effectStyle>";
    return zip([["[Content_Types].xml", tipos([["/ppt/presentation.xml", "presentationml.presentation.main"], ["/ppt/slideMasters/slideMaster1.xml", "presentationml.slideMaster"], ["/ppt/slideLayouts/slideLayout1.xml", "presentationml.slideLayout"], ["/ppt/theme/theme1.xml", "theme"]].concat(R.map((i) => [`/ppt/slides/slide${i + 1}.xml`, "presentationml.slide"])))],
      ["_rels/.rels", rels([["rId1", "officeDocument", "ppt/presentation.xml"]])],
      ["ppt/presentation.xml", base("presentation", `<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst><p:sldIdLst>${R.map((i) => `<p:sldId id="${256 + i}" r:id="rId${i + 3}"/>`).join("")}</p:sldIdLst><p:sldSz cx="${E(13.333)}" cy="${E(7.5)}"/><p:notesSz cx="6858000" cy="9144000"/>`)],
      ["ppt/_rels/presentation.xml.rels", rels([["rId1", "slideMaster", "slideMasters/slideMaster1.xml"], ["rId2", "theme", "theme/theme1.xml"]].concat(R.map((i) => [`rId${i + 3}`, "slide", `slides/slide${i + 1}.xml`])))],
      ["ppt/slideMasters/slideMaster1.xml", base("sldMaster", `${vacio}${mapa}<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>`)], ["ppt/slideMasters/_rels/slideMaster1.xml.rels", rels([["rId1", "slideLayout", "../slideLayouts/slideLayout1.xml"], ["rId2", "theme", "../theme/theme1.xml"]])],
      ["ppt/slideLayouts/slideLayout1.xml", base("sldLayout", vacio + "<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>")], ["ppt/slideLayouts/_rels/slideLayout1.xml.rels", rels([["rId1", "slideMaster", "../slideMasters/slideMaster1.xml"]])],
      ["ppt/theme/theme1.xml", `${CAB}<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Jarvis"><a:themeElements><a:clrScheme name="Jarvis">${col("dk1", "0B2233")}${col("lt1", "FFFFFF")}${col("dk2", "14638C")}${col("lt2", "EAF4FA")}${col("accent1", "1497D4")}${col("accent2", "35B6F2")}${col("accent3", "7BD88F")}${col("accent4", "FFB74D")}${col("accent5", "FF8A80")}${col("accent6", "8C7AE6")}${col("hlink", "1497D4")}${col("folHlink", "14638C")}</a:clrScheme><a:fontScheme name="Jarvis"><a:majorFont><a:latin typeface="Calibri"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont><a:minorFont><a:latin typeface="Calibri"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont></a:fontScheme><a:fmtScheme name="Jarvis"><a:fillStyleLst>${rell.repeat(3)}</a:fillStyleLst><a:lnStyleLst>${lin.repeat(3)}</a:lnStyleLst><a:effectStyleLst>${ef.repeat(3)}</a:effectStyleLst><a:bgFillStyleLst>${rell.repeat(3)}</a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>`]]
      .concat(...sl.map((s, i) => [[`ppt/slides/slide${i + 1}.xml`, base("sld", `<p:cSld>${s}</p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>`)], [`ppt/slides/_rels/slide${i + 1}.xml.rels`, rels([["rId1", "slideLayout", "../slideLayouts/slideLayout1.xml"]])]])));
  }

  // ------------------------------------------------------------------ PDF con las letras Helvetica que todo lector trae
  const AN = "278 278 355 556 556 889 667 191 333 333 389 584 278 333 278 278 556 556 556 556 556 556 556 556 556 556 278 278 584 584 584 556 1015 667 667 722 722 667 611 778 722 278 500 667 556 833 722 778 667 778 722 667 611 722 667 944 667 667 611 278 278 278 469 556 333 556 556 500 556 556 278 556 556 222 222 500 222 833 556 556 556 556 333 500 278 556 500 722 500 500 500 334 260 334 584".split(" ").map(Number);
  const AB = "278 333 474 556 556 889 722 238 333 333 389 584 278 333 278 278 556 556 556 556 556 556 556 556 556 556 333 333 584 584 584 611 975 722 722 722 722 667 611 778 722 278 556 722 611 833 722 778 667 778 722 667 611 722 667 944 667 667 611 333 278 333 584 556 333 556 611 556 611 556 333 611 611 278 278 556 278 889 611 611 611 611 389 556 333 611 556 778 556 556 500 389 280 389 584".split(" ").map(Number);
  const WIN = { "€": 128, "…": 133, "‘": 145, "’": 146, "“": 147, "”": 148, "•": 149, "–": 150, "—": 151, "™": 153 }, CAMBIA = { "−": "-", "≤": "<=", "≥": ">=", "→": "->", "≈": "~", "✓": "-", "√": "raíz de ", "π": "pi", "\u00a0": " ", "\u2009": " ", "\u200b": "" };
  const limpia = (t) => String(t).replace(/[^\u0000-\u00ff]/g, (c) => WIN[c] ? c : CAMBIA[c] !== undefined ? CAMBIA[c] : (c.normalize("NFD")[0].charCodeAt(0) < 256 ? c.normalize("NFD")[0] : ""));
  const cod = (c) => WIN[c] || c.charCodeAt(0);
  const ancho = (t, tam, b) => { let s = 0; for (const c of t) { let k = c.normalize("NFD")[0].charCodeAt(0); if (c === "•") s += 350; else if (c === "—" || c === "…") s += 1000; else if (c === "¿") s += 611; else if (c === "¡") s += 333; else s += k >= 32 && k < 127 ? (b ? AB : AN)[k - 32] : 556; } return s * tam / 1000; };
  function pdf(d) {
    const AL = 792, MI = 64, W = 612 - MI * 2, pags = []; let o = [], y = AL - 72;
    const nueva = () => { pags.push(o); o = []; y = AL - 64; }, esc = (t) => { let s = ""; for (const c of t) { const k = cod(c); s += k === 40 || k === 41 || k === 92 ? "\\" + String.fromCharCode(k) : k < 32 || k > 126 ? "\\" + k.toString(8).padStart(3, "0") : String.fromCharCode(k); } return s; };
    const parte = (t, tam, b, w) => { const r = []; limpia(t).split("\n").forEach((q) => { let l = ""; q.split(/\s+/).filter(Boolean).forEach((p) => { while (ancho(p, tam, b) > w) { let k = p.length - 1; while (k > 1 && ancho(p.slice(0, k), tam, b) > w) k--; if (l) { r.push(l); l = ""; } r.push(p.slice(0, k)); p = p.slice(k); } const z = l ? l + " " + p : p; if (ancho(z, tam, b) > w) { r.push(l); l = p; } else l = z; }); r.push(l); }); return r; };
    const pone = (t, tam, c, x) => { x = x || {}; const sg = x.sg || 0, ls = parte(t, tam, x.b, W - sg), alto = tam * 1.38; if (x.junto && y - ls.length * alto < 64 + 50) nueva(); ls.forEach((l, i) => { if (y - alto < 64) nueva(); y -= alto; if (x.v && !i) o.push(`BT /F1 ${tam} Tf 0.08 0.59 0.83 rg ${MI + 4} ${y.toFixed(1)} Td (\\225) Tj ET`); o.push(`BT /F${x.b ? 2 : 1} ${tam} Tf ${c} rg ${MI + sg} ${y.toFixed(1)} Td (${esc(l)}) Tj ET`); }); y -= x.d || 0; };
    pone(d.titulo, 24, "0.04 0.23 0.33", { b: 1, d: 4 }); if (d.subtitulo) pone(d.subtitulo, 12.5, "0.35 0.42 0.49", { d: 6 });
    o.push(`0.08 0.59 0.83 rg ${MI} ${(y - 6).toFixed(1)} 64 3 re f`); y -= 20;
    d.secciones.forEach((s) => { if (s.titulo) { y -= 8; pone(s.titulo, 15, "0.08 0.39 0.55", { b: 1, d: 4, junto: 1 }); } (s.parrafos || []).forEach((t) => pone(t, 11.5, "0.13 0.17 0.21", { d: 7 })); (s.puntos || []).forEach((t) => pone(t, 11.5, "0.13 0.17 0.21", { v: 1, sg: 18, d: 4 })); });
    nueva();
    const N = pags.length, ob = [`<</Type/Catalog/Pages 2 0 R/Lang(es-CO)>>`, `<</Type/Pages/Count ${N}/Kids[${pags.map((_, i) => `${5 + i * 2} 0 R`).join(" ")}]>>`, "<</Type/Font/Subtype/Type1/BaseFont/Helvetica/Encoding/WinAnsiEncoding>>", "<</Type/Font/Subtype/Type1/BaseFont/Helvetica-Bold/Encoding/WinAnsiEncoding>>"];
    pags.forEach((p, i) => { const t = p.concat(N > 1 ? [`BT /F1 9 Tf 0.5 0.55 0.6 rg ${(612 - MI - ancho(`${i + 1} de ${N}`, 9)).toFixed(1)} 36 Td (${i + 1} de ${N}) Tj ET`] : []).join("\n"); ob.push(`<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Resources<</Font<</F1 3 0 R/F2 4 0 R>>>>/Contents ${6 + i * 2} 0 R>>`, `<</Length ${t.length}>>\nstream\n${t}\nendstream`); });
    ob.push(`<</Title(${esc(limpia(d.titulo))})/Producer(Jarvis)>>`);
    let s = "%PDF-1.4\n"; const ps = []; ob.forEach((x, i) => { ps.push(s.length); s += `${i + 1} 0 obj\n${x}\nendobj\n`; });
    const xr = s.length; s += `xref\n0 ${ob.length + 1}\n0000000000 65535 f \n${ps.map((p) => String(p).padStart(10, "0") + " 00000 n \n").join("")}trailer\n<</Size ${ob.length + 1}/Root 1 0 R/Info ${ob.length} 0 R>>\nstartxref\n${xr}\n%%EOF`;
    return Uint8Array.from(s, (c) => c.charCodeAt(0));
  }

  const TIPOS = { pdf: [pdf, "pdf", "application/pdf", "el PDF"], word: [word, "docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "el documento de Word"], presentacion: [pptx, "pptx", "application/vnd.openxmlformats-officedocument.presentationml.presentation", "la presentación"] };
  const tipo = (t) => { t = Jv.norm(t); return /pdf/.test(t) ? "pdf" : /presentacion|diapositivas?|power ?point|pptx/.test(t) ? "presentacion" : "word"; };
  const pregunta = (k, tema) => `Prepara el contenido de ${TIPOS[k][3]} sobre: ${tema}\nResponde SOLO JSON: {"titulo": "", "subtitulo": "", "secciones": [{"titulo": "", "parrafos": [""], "puntos": [""]}]}\n` + (k === "presentacion" ? "Entre 6 y 9 secciones; cada una es una diapositiva con «puntos» (3 a 5, de máximo 18 palabras) y sin «parrafos»." : "Entre 4 y 7 secciones, con párrafos completos y bien desarrollados; usa «puntos» solo cuando de verdad sea una lista.") + " Español de Colombia, correcto y concreto, sin markdown. No inventes cifras, citas, nombres ni fuentes: si falta un dato del usuario, déjalo entre corchetes.";
  function leer(x) {
    const m = /\{[\s\S]*\}/.exec(String(x)); let d; try { d = JSON.parse(m[0]); } catch (e) { return null; }
    const s = (q, n) => String(q === undefined || q === null ? "" : typeof q === "object" ? q.texto || "" : q).replace(/\*\*|__|^#+\s*/g, "").trim().slice(0, n), l = (q, n) => (Array.isArray(q) ? q : q ? [q] : []).map((z) => s(z, n)).filter(Boolean);
    const r = { titulo: s(d.titulo, 140), subtitulo: s(d.subtitulo, 200), secciones: (Array.isArray(d.secciones) ? d.secciones : []).slice(0, 30).map((q) => ({ titulo: s(q && q.titulo, 140), parrafos: l(q && q.parrafos, 4000), puntos: l(q && q.puntos, 800) })).filter((q) => q.parrafos.length || q.puntos.length) };
    return r.titulo && r.secciones.length ? r : null;
  }
  const b64 = (b) => { let s = ""; for (let i = 0; i < b.length; i += 24576) s += btoa(String.fromCharCode.apply(null, b.subarray(i, i + 24576))); return s; };      // 24576 es múltiplo de 3: los pedazos se pueden pegar
  Jv.docs = { TIPOS, tipo, pregunta, leer, hacer: (k, d) => TIPOS[k][0](d), b64, laminas, zip };
})(typeof window !== "undefined" ? window : globalThis);
