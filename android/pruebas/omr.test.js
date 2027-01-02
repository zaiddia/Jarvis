/* Leer hojas de respuesta: se dibuja una, se tuerce como en una foto y se lee. */
const { test } = require("node:test"), A = require("node:assert"), fs = require("fs"), path = require("path"), JS = path.join(__dirname, "../app/src/main/assets/js/");
for (const f of ["texto", "omr"]) (0, eval)(fs.readFileSync(JS + f + ".js", "utf8"));
const O = globalThis.Jv.omr, { W, H } = O;
function hoja(code, est, marcas, no, tono) {
  const g = new Uint8Array(W * H).fill(250), caja = (x0, y0, x1, y1, t) => { for (let y = y0; y < y1; y++) g.fill(t, y * W + x0, y * W + x1); };
  for (const [x, y] of [[95, 95], [1145, 95], [1145, 1659], [95, 1659]]) caja(x - 35, y - 35, x + 35, y + 35, 5);
  O.bits(code, est).forEach((b, i) => { const x = 190 + i * 38; caja(x, 430, x + 30, 460, 5); if (!b) caja(x + 2, 432, x + 28, 458, 250); });
  marcas.forEach((m, q) => { for (let o = 0; o < no; o++) { const cx = [150, 680][Math.floor(q / 25)] + 90 + o * 62, cy = 560 + (q % 25) * 44 + 22; for (let y = -15; y <= 15; y++) for (let x = -15; x <= 15; x++) { const r = Math.hypot(x, y); if (r <= 15 && (r > 13 || [].concat(m).includes(o))) g[(cy + y) * W + cx + x] = r > 13 ? 0 : tono || 40; } for (let y = -6; y <= 6; y++) for (let x = -4; x <= 4; x += 3) g[(cy + y) * W + cx + x] = Math.min(g[(cy + y) * W + cx + x], 110); } });
  return { g, w: W, h: H };
}
function foto(im, gr, esc, w, h) { const g = new Uint8Array(w * h).fill(120), c = Math.cos(gr * Math.PI / 180) * esc, s = Math.sin(gr * Math.PI / 180) * esc; for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const z = 1 + (x - w / 2) / w * .08, a = (x - w / 2) / z, b = (y - h / 2) / z, d = c * c + s * s, u = Math.round((a * c + b * s) / d + W / 2), v = Math.round((b * c - a * s) / d + H / 2); if (u >= 0 && v >= 0 && u < W && v < H) g[y * w + x] = im.g[v * W + u] * (.6 + .4 * x / w); } return { g, w, h }; }
const EX = { code: 4321, titulo: "Quiz de ñandúes (1)", curso: "7A", clave: [0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3], n_opt: 4, estudiantes: { 1: "Ana Ruiz", 2: "Juan Pérez" } }, de = (c) => c === EX.code ? EX : null;
const M = [0, 1, 2, 3, 0, 1, 2, 0, null, [0, 1], 2, 3], R = [0, 1, 2, 3, 0, 1, 2, 0, null, "multi", 2, 3];

test("lee la hoja derecha, torcida, de lado y al revés", () => { const im = hoja(4321, 2, M, 4); for (const [g, e] of [[0, .82], [9, .72], [-12, .7], [90, .58], [180, .8], [-84, .56]]) { const r = O.leer(foto(im, g, e, 1100, 1500), de); A.deepEqual([r.err, r.code, r.est, r.resp], [undefined, 4321, 2, R], `giro ${g}`); } });
test("lápiz claro, y todos marcando la misma letra", () => { A.deepEqual(O.leer(foto(hoja(4321, 1, M, 4, 150), 4, .8, 1100, 1500), de).resp, R); A.deepEqual(O.leer(foto(hoja(4321, 1, Array(12).fill(0), 4), 0, .8, 1100, 1500), de).resp, Array(12).fill(0)); });
test("no inventa: sin hoja, tapada o de otra evaluación", () => { A.equal(O.leer({ g: new Uint8Array(6e5).fill(200), w: 1000, h: 600 }, de).err, "esquinas"); const t = foto(hoja(4321, 1, M, 4), 0, .8, 1100, 1500); for (let y = 0; y < 500; y++) t.g.fill(120, y * 1100, y * 1100 + 500); A.ok(O.leer(t, de).err); const o = O.leer(foto(hoja(99, 1, M, 4), 0, .8, 1100, 1500), de); A.deepEqual([o.err, o.code], ["ajena", 99]); });
test("califica, también por versiones", () => {
  A.deepEqual(O.calificar(EX, 2, R), { ok: 9, total: 12, nota: 4, mal: [7, 8, 9] }); const v = Object.assign({}, EX, { clave: [0, 1, 2], versiones: [{ v: "A", orden: [0, 1, 2], ops: [[0, 1, 2], [0, 1, 2], [0, 1, 2]] }, { v: "B", orden: [2, 0, 1], ops: [[2, 1, 0], [1, 0, 2], [0, 1, 2]] }], vmap: { 1: "A", 2: "B" } });
  A.deepEqual(O.claveDe(v, 2), [0, 1, 1]); A.equal(O.calificar(v, 2, [0, 1, 1]).nota, 5); v.hojas = { 1: { est: 1, resp: [0, 1, 0] }, 2: { est: 2, resp: [0, 1, 0] } }; A.deepEqual(O.analisis(v).map((x) => [x.pct, x.error]), [[100, -1], [50, 0], [50, 0]]);
});
test("la clave escrita de varias maneras", () => { for (const t of ["a c b", "1a 2c 3b", "1. A, 2) C, 3-B", "ACB"]) A.deepEqual(O.clave(t), [0, 2, 1], t); A.deepEqual(O.clave("quiz"), []); A.deepEqual(O.clave("1a 3b"), [0, -1, 1]); });
test("el PDF trae una hoja por estudiante y tres en blanco", () => { const p = Buffer.from(O.hojas(EX)); A.equal(p.subarray(0, 5).toString(), "%PDF-"); A.equal((p.toString("latin1").match(/\/Type\/Page\//g) || []).length, 5); if (process.env.SALIDA) fs.writeFileSync(process.env.SALIDA, p); });
