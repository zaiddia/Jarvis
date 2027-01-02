const test = require("node:test"), A = require("node:assert"), path = require("node:path"), R = path.join(__dirname, "../app/src/main/assets/js/");
globalThis.Jv = globalThis.Jv || {}; require(R + "texto.js"); require(R + "chats.js"); const C = globalThis.Jv.chats, D = 864e5, H = Date.now();
const ch = (id, t, x) => Object.assign({ id, titulo: id, fijado: false, t: H - t * D, msgs: [{ t: "hola " + id, yo: 1, ts: H - t * D }] }, x || {});

test("los títulos salen de lo primero que pidió", () => { A.equal(C.titulo("Hola Jarvis, ¿cómo hago el informe de la feria?"), "Cómo hago el informe de la feria"); A.equal(C.titulo("¿?"), "Conversación"); });
test("se guarda sin fotos, y lo privado no se guarda", () => {
  const m = [{ t: "Mira esto", yo: 1, ts: 5, img: "data:x" }, { t: "Listo", ts: 9 }], a = C.archiva(C.nuevo(), m); A.equal(a.t, 9); A.equal(a.msgs[0].img, undefined); A.equal(m[0].img, "data:x"); A.equal(a.titulo, "Mira esto");
  A.equal(C.archiva(C.nuevo(true), m), null); A.equal(C.archiva(C.nuevo(), [{ t: "Bienvenida" }]), null); A.equal(C.archiva(C.nuevo(), [{ t: "Ana perdió", yo: 1, priv: 1, ts: 1 }]).titulo, "Datos de mis cursos");
});
test("cuánto duran", () => {
  const l = [ch("a", 1), ch("b", 100), ch("c", 400, { fijado: true })]; let r = C.limpia(l, 90, H); A.deepEqual(r.l.map((x) => x.id), ["c", "a"]); A.equal(r.quito, 1); r = C.limpia(l, 0, H); A.equal(r.l.length, 3);
  const p = ch("p", 40, { fijado: true, msgs: [{ t: "Ana sacó 2.1", priv: 1, ts: H - 40 * D }, { t: "Gracias", yo: 1, ts: H - 40 * D }] }); r = C.limpia([p], 0, H); A.ok(!JSON.stringify(r).includes("Ana")); A.equal(r.l[0].msgs[1].t, "Gracias"); A.ok(p.msgs[0].t.includes("Ana"));
  A.equal(C.limpia(Array.from({ length: 260 }, (_, i) => ch("x" + i, i / 100)), 0, H).l.length, 200);
});
test("buscar y hallar", () => {
  const l = [ch("Paseo a Buga", 3, { msgs: [{ t: "Primero el permiso de los padres", ts: 1 }] }), ch("Trámites de la secretaría", 1)]; A.equal(C.busca(l, "permiso padres")[0].titulo, "Paseo a Buga"); A.ok(C.busca(l, "permiso")[0].pista); A.equal(C.halla(l, "tramites").titulo, "Trámites de la secretaría"); A.equal(C.halla(l, "cocina"), null);
});
test("lo que se dice", () => {
  for (const [t, k] of [["nueva conversación", "nuevo"], ["Abre un chat nuevo", "nuevo"], ["otro chat", "nuevo"], ["chat privado", "privado"], ["mis chats", "lista"], ["borra esta conversación", "borra"], ["borra todos los chats", "todo"], ["abre el chat del paseo", "abre"]]) A.equal((C.dice(t) || [])[0], k, t);
  for (const t of ["abre el chat de WhatsApp", "¿de qué se trata la charla de mañana?", "hola", "llama a Pedro"]) A.equal(C.dice(t), null, t);
  A.ok(C.toca([{ yo: 1, t: "x", ts: H - D }], H)); A.ok(!C.toca([{ yo: 1, t: "x", ts: H - 36e5 }], H)); A.ok(!C.toca([], H));
});
