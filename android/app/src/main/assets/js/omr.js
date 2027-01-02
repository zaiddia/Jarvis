/* Hojas de respuesta en el celular: leerlas de una imagen, calificarlas y dibujarlas para imprimir. Las mismas medidas de omr.py (Jarvis del PC),
   así que sirven las hojas hechas en cualquiera de los dos. Sin internet, sin IA y sin librerías. Lógica pura: se prueba con node. */
(function (G) {
  "use strict";
  const Jv = G.Jv, W = 1240, H = 1754, F = 70, M = 60, LET = "ABCDE", MAXQ = 50;
  const ESQ = [[M + F / 2, M + F / 2], [W - M - F / 2, M + F / 2], [W - M - F / 2, H - M - F / 2], [M + F / 2, H - M - F / 2]];
  const IDY = 430, IDX = 190, IDC = 30, IDG = 8, IDN = 24, GY = 560, RH = 44, PC = 25, CX = [150, 680], R = 15, DX = 62, X0 = 90;
  const centro = (q, o) => [CX[Math.floor(q / PC)] + X0 + o * DX, GY + (q % PC) * RH + RH / 2];
  function bits(code, est) { const b = []; code = (code & 0x3FFF) || 1; est &= 0x7F; for (let i = 13; i >= 0; i--) b.push(code >> i & 1); for (let i = 6; i >= 0; i--) b.push(est >> i & 1); const c = b.reduce((a, x) => a + x, 0) % 8; return b.concat([c >> 2 & 1, c >> 1 & 1, c & 1]); }
  function deBits(b) { const n = (a, z) => b.slice(a, z).reduce((x, y) => x * 2 + y, 0), code = n(0, 14); return code && b.slice(0, 21).reduce((a, x) => a + x, 0) % 8 === n(21, 24) ? { code, est: n(14, 21) } : null; }

  // ------------------------------------------------------------------ imagen: {g: grises, w, h}
  function grises(px, w, h) { const g = new Uint8Array(w * h); for (let i = 0, j = 0; i < g.length; i++, j += 4) g[i] = (px[j] * 77 + px[j + 1] * 150 + px[j + 2] * 29) >> 8; return { g, w, h }; }
  function chica(im, max) {
    const k = Math.max(im.w, im.h) / max; if (k <= 1) return { im, k: 1 }; const w = Math.floor(im.w / k), h = Math.floor(im.h / k), g = new Uint8Array(w * h);
    for (let y = 0; y < h; y++) { const y0 = Math.floor(y * k), y1 = Math.max(y0 + 1, Math.floor((y + 1) * k)); for (let x = 0; x < w; x++) { const x0 = Math.floor(x * k), x1 = Math.max(x0 + 1, Math.floor((x + 1) * k)); let s = 0; for (let b = y0; b < y1; b++) for (let a = x0; a < x1; a++) s += im.g[b * im.w + a]; g[y * w + x] = s / ((y1 - y0) * (x1 - x0)); } }
    return { im: { g, w, h }, k };
  }
  function integral(im) { const { g, w, h } = im, S = new Uint32Array((w + 1) * (h + 1)); for (let y = 0; y < h; y++) { let f = 0; for (let x = 0; x < w; x++) { f += g[y * w + x]; S[(y + 1) * (w + 1) + x + 1] = S[y * (w + 1) + x + 1] + f; } } return S; }
  const media = (S, w, h, x, y, r) => { const a = Math.max(0, x - r), b = Math.max(0, y - r), c = Math.min(w, x + r + 1), d = Math.min(h, y + r + 1), L = w + 1; return (S[d * L + c] - S[b * L + c] - S[d * L + a] + S[b * L + a]) / ((c - a) * (d - b)); };

  /** Manchas negras macizas y cuadradas (también giradas): candidatas a ser los cuadros de las esquinas. */
  function manchas(im) {
    const { g, w, h } = im, S = integral(im), r = Math.round(Math.max(w, h) / 9), N = w * h, o = new Uint8Array(N), pila = new Int32Array(N), l = [];
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) o[y * w + x] = g[y * w + x] < media(S, w, h, x, y, r) * .62 ? 1 : 0;
    for (let i = 0; i < N; i++) {
      if (!o[i]) continue; let n = 0, t = 0, sx = 0, sy = 0, xx = 0, yy = 0, xy = 0; pila[t++] = i; o[i] = 0;
      while (t) { const p = pila[--t], x = p % w, y = (p - x) / w; n++; sx += x; sy += y; xx += x * x; yy += y * y; xy += x * y; if (x && o[p - 1]) { o[p - 1] = 0; pila[t++] = p - 1; } if (x < w - 1 && o[p + 1]) { o[p + 1] = 0; pila[t++] = p + 1; } if (y && o[p - w]) { o[p - w] = 0; pila[t++] = p - w; } if (y < h - 1 && o[p + w]) { o[p + w] = 0; pila[t++] = p + w; } }
      if (n < N * .0003 || n > N * .02) continue; const cx = sx / n, cy = sy / n, a = xx / n - cx * cx + 1 / 12, b = yy / n - cy * cy + 1 / 12, c = xy / n - cx * cy, det = a * b - c * c, q = Math.sqrt(Math.max(0, (a - b) * (a - b) / 4 + c * c)), m = (a + b) / 2;
      if (det <= 0 || (m + q) / Math.max(1e-6, m - q) > 3.4) continue; const lleno = n / (12 * Math.sqrt(det)); if (lleno < .88 || lleno > 1.1) continue;      /* un cuadrado o rombo macizo da 1 */
      l.push({ x: cx, y: cy, n });
    }
    return l.sort((a, b) => b.n - a.n).slice(0, 14);
  }
  const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
  /** Los grupos de cuatro que más se parecen a las esquinas de una hoja, del mejor al peor. */
  function cuartetos(l) {
    const r = [], n = l.length;
    for (let a = 0; a < n; a++) for (let b = a + 1; b < n; b++) for (let c = b + 1; c < n; c++) for (let d = c + 1; d < n; d++) {
      const q = [l[a], l[b], l[c], l[d]], mx = q[0].n, mn = q[3].n; if (mn < mx * .3) continue; const gx = (q[0].x + q[1].x + q[2].x + q[3].x) / 4, gy = (q[0].y + q[1].y + q[2].y + q[3].y) / 4; q.sort((p, s) => Math.atan2(p.y - gy, p.x - gx) - Math.atan2(s.y - gy, s.x - gx));
      const k = [0, 1, 2, 3].map((i) => dist(q[i], q[(i + 1) % 4])), p = (k[0] + k[2]) / 2, s = (k[1] + k[3]) / 2; if (Math.min(k[0], k[2]) < Math.max(k[0], k[2]) * .6 || Math.min(k[1], k[3]) < Math.max(k[1], k[3]) * .6) continue;
      const as = Math.min(p, s) / Math.max(p, s); if (as < .45 || as > .9) continue; const lado = Math.sqrt((mx + mn) / 2), es = Math.max(p, s) / lado; if (es < 14 || es > 38) continue;      /* el largo de la hoja mide unos 22 cuadros */
      let cruz = 0; for (let i = 0; i < 4; i++) { const A = q[i], B = q[(i + 1) % 4], C = q[(i + 2) % 4]; cruz += Math.sign((B.x - A.x) * (C.y - B.y) - (B.y - A.y) * (C.x - B.x)); } if (Math.abs(cruz) !== 4) continue;
      r.push({ q, mal: Math.abs(as - .6585) * 2 + Math.abs(es - 22.5) / 30 + (1 - mn / mx) + Math.abs(k[0] - k[2]) / p + Math.abs(k[1] - k[3]) / s });
    }
    return r.sort((a, b) => a.mal - b.mal).slice(0, 5).map((x) => x.q);
  }
  /** La transformación que lleva la hoja plana a la foto. */
  function homografia(de, a) {
    const m = []; for (let i = 0; i < 4; i++) { const [x, y] = de[i], u = a[i].x, v = a[i].y; m.push([x, y, 1, 0, 0, 0, -u * x, -u * y, u], [0, 0, 0, x, y, 1, -v * x, -v * y, v]); }
    for (let c = 0; c < 8; c++) { let p = c; for (let f = c + 1; f < 8; f++) if (Math.abs(m[f][c]) > Math.abs(m[p][c])) p = f; [m[c], m[p]] = [m[p], m[c]]; if (Math.abs(m[c][c]) < 1e-9) return null; for (let f = 0; f < 8; f++) if (f !== c) { const k = m[f][c] / m[c][c]; for (let j = c; j < 9; j++) m[f][j] -= k * m[c][j]; } }
    return m.map((f, i) => f[8] / f[i]).concat(1);
  }
  /** Endereza solo lo que hace falta (del código hacia abajo) y lo pasa a tinta / papel. */
  function plana(im, h, y0, y1) {
    const al = y1 - y0, s = new Uint8Array(W * al), { g, w } = im, hh = im.h;
    for (let y = 0; y < al; y++) for (let x = 0; x < W; x++) { const Y = y + y0, d = h[6] * x + h[7] * Y + 1, u = (h[0] * x + h[1] * Y + h[2]) / d, v = (h[3] * x + h[4] * Y + h[5]) / d, a = Math.floor(u), b = Math.floor(v); if (a < 0 || b < 0 || a >= w - 1 || b >= hh - 1) { s[y * W + x] = 255; continue; } const p = b * w + a, fx = u - a, fy = v - b; s[y * W + x] = (g[p] * (1 - fx) + g[p + 1] * fx) * (1 - fy) + (g[p + w] * (1 - fx) + g[p + w + 1] * fx) * fy; }
    const S = integral({ g: s, w: W, h: al }), t = new Uint8Array(W * al); for (let y = 1; y < al - 1; y++) for (let x = 1; x < W - 1; x++) { const p = y * W + x, v = (s[p] * 4 + 2 * (s[p - 1] + s[p + 1] + s[p - W] + s[p + W]) + s[p - W - 1] + s[p - W + 1] + s[p + W - 1] + s[p + W + 1]) / 16; t[p] = v < media(S, W, al, x, y, 20) - 12 ? 1 : 0; }
    return { t, y0, s, S };
  }
  const caja = (b, x0, y0, x1, y1) => { let n = 0, c = 0; for (let y = y0 - b.y0; y < y1 - b.y0; y++) for (let x = x0; x < x1; x++) { n += b.t[y * W + x]; c++; } return n / c; };
  function tinta(b, cx, cy, r) { let n = 0, c = 0; for (let y = -r; y <= r; y++) for (let x = -r; x <= r; x++) if (x * x + y * y <= r * r) { n += b.t[(cy - b.y0 + y) * W + cx + x]; c++; } return n / c; }

  /** Qué tan oscuro está frente al papel de alrededor (0 a 1): una letra impresa oscurece poco; una burbuja rellena, mucho. */
  function oscuro(b, cx, cy, r) { let n = 0, c = 0, p = 0; for (let y = -r; y <= r; y++) for (let x = -r; x <= r; x++) if (x * x + y * y <= r * r) { n += b.s[(cy - b.y0 + y) * W + cx + x]; c++; } for (const [x, y] of [[-31, 0], [31, 0], [0, -21], [0, 21], [-31, -21], [31, 21], [-31, 21], [31, -21]]) p = Math.max(p, b.s[(cy - b.y0 + y) * W + cx + x]); return Math.max(0, 1 - n / c / Math.max(40, p)); }
  const pct = (l, k) => l.slice().sort((a, b) => a - b)[Math.floor((l.length - 1) * k)];

  /** Lee una hoja. examen(code) → {clave, n_opt} o null si no es de las tuyas. → {code, est, resp, duda: [preguntas poco claras]} | {err, esq} */
  function leer(im, examen) {
    const c = chica(im, 1000), l = manchas(c.im); if (l.length < 4) return { err: "esquinas" }; const qs = cuartetos(l); if (!qs.length) return { err: "esquinas" }; let ajena = null;
    for (const q of qs) for (let g = 0; g < 4; g++) {
      const p = [0, 1, 2, 3].map((i) => { const z = q[(i + g) % 4]; return { x: (z.x + .5) * c.k - .5, y: (z.y + .5) * c.k - .5 }; }), h = homografia(ESQ, p); if (!h) continue;
      const b = plana(im, h, IDY - 30, IDY + IDC + 30), v = []; let claro = true; for (let i = 0; i < IDN; i++) { const x = IDX + i * (IDC + IDG), t = caja(b, x + 6, IDY + 6, x + IDC - 5, IDY + IDC - 5); v.push(t > .5 ? 1 : 0); if (t > .3 && t < .7) claro = false; }
      const id = claro ? deBits(v) : null; if (!id) continue; const ex = examen(id.code); if (!ex) { ajena = ajena || id.code; continue; }
      const n = ex.clave.length, f = plana(im, h, GY - 30, GY + Math.min(PC, n) * RH + 30), resp = [], duda = [];
      const osc = Array.from({ length: n }, (_, i) => Array.from({ length: ex.n_opt }, (__, o) => { const [x, y] = centro(i, o); return oscuro(f, x, y, R - 4); })), todo = pct(osc.flat(), ex.n_opt > 2 ? .4 : .25), base = Array.from({ length: ex.n_opt }, (_, o) => Math.min(pct(osc.map((a) => a[o]), .4), todo + .07));
      for (let i = 0; i < n; i++) { const t = []; for (let o = 0; o < ex.n_opt; o++) { const [x, y] = centro(i, o); t.push(Math.min(tinta(f, x, y, R - 4), .42 * (osc[i][o] - base[o]) / .17)); } const or = t.map((_, k) => k).sort((a, z) => t[z] - t[a]), a = t[or[0]], z = t[or[1]];
        resp.push(a < .42 ? null : z >= .42 && a - z < .25 ? "multi" : or[0]); if ((a > .3 && a < .55) || (a >= .42 && z > .3 && a - z < .4)) duda.push(i); }
      return { code: id.code, est: id.est, resp, duda, esq: p };
    }
    return ajena ? { err: "ajena", code: ajena } : { err: "codigo" };
  }

  // ------------------------------------------------------------------ calificar
  const version = (ex, est) => { if (!(ex.versiones || []).length) return null; const v = (ex.vmap || {})[est] || "A"; return ex.versiones.find((x) => x.v === v) || ex.versiones[0]; };
  /** La clave en el orden que tiene la hoja de ese estudiante. */
  const claveDe = (ex, est) => { const v = version(ex, est); return v ? v.orden.map((q, j) => Math.max(0, v.ops[j].indexOf(ex.clave[q]))) : ex.clave; };
  function calificar(ex, est, resp) { const k = claveDe(ex, est), ok = k.filter((x, i) => resp[i] === x).length; return { ok, total: k.length, nota: Math.round((1 + 4 * ok / k.length) * 10) / 10, mal: k.map((x, i) => resp[i] === x ? -1 : i).filter((i) => i >= 0) }; }
  /** «a b c d», «1a 2c», «ACBD…» → [0, 1, 2, 3] */
  function clave(t) { t = Jv.norm(t); const p = [...t.matchAll(/\b(\d{1,2})\s*[-.):]?\s*([a-e])\b/g)]; if (p.length) { const o = []; p.forEach((m) => { if (+m[1] > 0 && +m[1] <= MAXQ) o[+m[1] - 1] = LET.toLowerCase().indexOf(m[2]); }); return Array.from(o, (x) => x === undefined ? -1 : x); } const s = t.replace(/[^a-z]/g, ""); return /^[a-e]+$/.test(s) ? [...s].slice(0, MAXQ).map((c) => c.charCodeAt(0) - 97) : []; }
  /** Por pregunta: cuántos acertaron y el error más común (en el orden original). */
  function analisis(ex) {
    const rs = Object.entries(ex.hojas || {}).filter(([, r]) => r.resp), o = ex.clave.map((k, q) => ({ q, k, bien: 0, n: rs.length, c: Array(ex.n_opt).fill(0) }));
    rs.forEach(([, r]) => { const v = version(ex, r.est); r.resp.forEach((a, j) => { const q = v ? v.orden[j] : j, x = o[q]; if (!x || typeof a !== "number") return; const b = v ? v.ops[j][a] : a; if (b === x.k) x.bien++; x.c[b]++; }); });
    return o.map((x) => { let e = -1; x.c.forEach((n, i) => { if (i !== x.k && n > 0 && (e < 0 || n > x.c[e])) e = i; }); return { q: x.q, k: x.k, pct: x.n ? Math.round(100 * x.bien / x.n) : 0, error: e }; });
  }

  // ------------------------------------------------------------------ dibujar para imprimir
  /** Un PDF con una hoja por estudiante (en el orden de la lista) y tres en blanco. */
  function hojas(ex) {
    const A4 = [595.28, 841.89], k = A4[1] / H, esc = (t) => { let s = ""; for (const c of String(t)) { let n = c.charCodeAt(0); if (n > 255) n = { "–": 150, "—": 151, "“": 147, "”": 148, "’": 146 }[c] || 63; s += n === 40 || n === 41 || n === 92 ? "\\" + String.fromCharCode(n) : n < 32 || n > 126 ? "\\" + n.toString(8).padStart(3, "0") : String.fromCharCode(n); } return s; };
    const rect = (x0, y0, x1, y1, op) => `${x0} ${H - y1} ${x1 - x0} ${y1 - y0} re ${op}`, txt = (x, y, tam, t, b) => `BT /F${b ? 2 : 1} ${tam} Tf ${x} ${H - y} Td (${esc(t)}) Tj ET`;
    const circ = (x, y, r) => { const c = r * .5523; y = H - y; return `${x + r} ${y} m ${x + r} ${y + c} ${x + c} ${y + r} ${x} ${y + r} c ${x - c} ${y + r} ${x - r} ${y + c} ${x - r} ${y} c ${x - r} ${y - c} ${x - c} ${y - r} ${x} ${y - r} c ${x + c} ${y - r} ${x + r} ${y - c} ${x + r} ${y} c S`; };
    const pag = (est, nom) => {
      const o = [`${k} 0 0 ${k} ${((A4[0] - W * k) / 2).toFixed(2)} 0 cm 0 g 0 G 2 w`]; ESQ.forEach(([x, y]) => o.push(rect(x - F / 2, y - F / 2, x + F / 2, y + F / 2, "f")));
      o.push(txt(160, 88, 22, (ex.colegio || "Hoja de respuestas").slice(0, 60)), txt(160, 128, 34, ex.titulo.slice(0, 44), 1), txt(150, 258, 30, "Estudiante: " + (nom ? nom.slice(0, 50) : "_______________________________"), 1), txt(150, 307, 22, `Curso: ${ex.curso}${est ? "     N.º " + String(est).padStart(2, "0") : ""}`),
        txt(150, 352, 21, "Rellena por completo un solo círculo por pregunta, con lápiz o lapicero oscuro. No dobles la hoja."), txt(150, 384, 21, "Para calificar: que se vean los 4 cuadros negros, con buena luz."));
      bits(ex.code, est).forEach((b, i) => { const x = IDX + i * (IDC + IDG); o.push(rect(x, IDY, x + IDC, IDY + IDC, b ? "B" : "S")); }); o.push(txt(IDX, IDY + IDC + 22, 16, `Código ${String(ex.code).padStart(5, "0")}-${String(est).padStart(2, "0")}`));
      ex.clave.forEach((_, q) => { const [x, y] = centro(q, 0); o.push(txt(x - X0 + (q < 9 ? 14 : 4), y + 7, 18, String(q + 1), 1)); for (let i = 0; i < ex.n_opt; i++) o.push(circ(x + i * DX, y, R), ".45 g " + txt(x + i * DX - 6, y + 6.5, 17, LET[i], 1) + " 0 g"); });
      return o.join("\n");
    };
    const ps = Object.entries(ex.estudiantes).map(([n, e]) => [+n, e]).sort((a, b) => a[0] - b[0]).concat([[0, ""], [0, ""], [0, ""]]).map(([n, e]) => pag(n, e));
    const ob = ["<</Type/Catalog/Pages 2 0 R/Lang(es-CO)>>", `<</Type/Pages/Count ${ps.length}/Kids[${ps.map((_, i) => `${5 + i * 2} 0 R`).join(" ")}]>>`, "<</Type/Font/Subtype/Type1/BaseFont/Helvetica/Encoding/WinAnsiEncoding>>", "<</Type/Font/Subtype/Type1/BaseFont/Helvetica-Bold/Encoding/WinAnsiEncoding>>"];
    ps.forEach((p, i) => ob.push(`<</Type/Page/Parent 2 0 R/MediaBox[0 0 ${A4[0]} ${A4[1]}]/Resources<</Font<</F1 3 0 R/F2 4 0 R>>>>/Contents ${6 + i * 2} 0 R>>`, `<</Length ${p.length}>>\nstream\n${p}\nendstream`));
    let s = "%PDF-1.4\n"; const at = []; ob.forEach((x, i) => { at.push(s.length); s += `${i + 1} 0 obj\n${x}\nendobj\n`; }); const xr = s.length; s += `xref\n0 ${ob.length + 1}\n0000000000 65535 f \n${at.map((p) => String(p).padStart(10, "0") + " 00000 n \n").join("")}trailer\n<</Size ${ob.length + 1}/Root 1 0 R>>\nstartxref\n${xr}\n%%EOF`;
    return Uint8Array.from(s, (c) => c.charCodeAt(0));
  }
  Jv.omr = { W, H, LET, MAXQ, bits, deBits, grises, leer, claveDe, calificar, clave, analisis, hojas, version };
})(typeof window !== "undefined" ? window : globalThis);
