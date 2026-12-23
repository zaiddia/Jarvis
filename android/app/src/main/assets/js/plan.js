/* El plan del día: la misma cuenta que hace Jarvis en el PC (sin IA). */
(function (G) {
  "use strict";
  const Jv = G.Jv;
  const MARGEN = 1.15, DIAS = 21;
  const BASE = [[/califi|revisar (?:examen|taller|evaluac|trabajo)/, 60], [/reunion|comision|comite/, 60], [/planear|preparar|disenar|elaborar/, 45], [/informe|proyecto|presentacion/, 60],
    [/llamar|enviar|mandar|correo|responder|confirmar|avisar/, 10], [/pagar|comprar|recoger|imprimir|llevar/, 20]];
  const ws = (t) => Jv.norm(t).split(" ").filter((w) => w.length > 3).map((w) => w.slice(0, 6));
  function estimar(d, n) {
    if (n.min) return n.min;
    const a = ws(n.texto), cerca = (d.hist || []).filter((h) => { const c = h.w.filter((w) => a.includes(w)).length; return c >= Math.max(1, Math.round(0.5 * Math.min(a.length, h.w.length))); }).map((h) => h.min).slice(-7).sort((x, y) => x - y);
    if (a.length && cerca.length) return Math.max(5, cerca[cerca.length >> 1]);
    const b = BASE.find(([rx]) => rx.test(Jv.norm(n.texto)));
    return b ? b[1] : 30;
  }
  function libres(f, ahora, ini, fin, ocupado) {
    let cur = Jv.deIso(f, ini); const end = Jv.deIso(f, fin), out = [];
    if (ahora > cur) cur = ahora;
    ocupado.slice().sort((a, b) => a[0] - b[0]).forEach(([a, b]) => { if (b <= cur || a >= end) return; if (a - cur >= 6e5) out.push([cur, a]); if (b > cur) cur = b; });
    if (end - cur >= 6e5) out.push([cur, end]);
    return out;
  }
  /** tareas: [{id, texto, vence, min}] · ocupadoDe(fecha) → [[Date, Date]] · noAntes: {id: fecha} */
  function planear(ahora, tareas, ocupadoDe, ini, fin, noAntes) {
    noAntes = noAntes || {};
    const ratos = [];
    for (let i = 0; i < DIAS; i++) { const f = Jv.iso(Jv.mas(ahora, i)); libres(f, ahora, ini, fin, ocupadoDe(f)).forEach((r) => ratos.push(r)); }
    const clave = (t) => t.vence ? Jv.deIso(t.vence, fin).getTime() - t.min * MARGEN * 6e4 : Infinity;
    const bloques = [], tarde = [];
    tareas.map((t, i) => [clave(t), i, t]).sort((a, b) => a[0] === b[0] ? a[1] - b[1] : a[0] - b[0]).forEach(([, , t]) => {
      let falta = Math.max(5, t.min * MARGEN), ultimo = null;
      for (const r of ratos) {
        if (falta < 1) break;
        if (noAntes[t.id] && Jv.iso(r[0]) < noAntes[t.id]) continue;
        const hay = (r[1] - r[0]) / 6e4;
        if (hay < 5 || hay < Math.min(falta, 15)) continue;
        const b = new Date(r[0].getTime() + Math.min(falta, hay) * 6e4);
        bloques.push({ id: t.id, texto: t.texto, a: r[0], b }); falta -= Math.min(falta, hay); r[0] = ultimo = b;
      }
      if (t.vence && (falta >= 1 || Jv.iso(ultimo) > t.vence)) tarde.push({ id: t.id, texto: t.texto, vence: t.vence });
    });
    bloques.sort((a, b) => a.a - b.a);
    return { bloques, tarde };
  }
  const redondo = (d) => new Date(Math.round(d.getTime() / 3e5) * 3e5);
  const h = (d) => { const x = redondo(d); return Jv.hora12(Jv.dos(x.getHours()) + ":" + Jv.dos(x.getMinutes())); };
  function riesgos(p, ahora) {
    return p.tarde.length ? "Ojo, no te alcanza para: " + p.tarde.slice(0, 4).map((x) => `${x.texto} (vence ${Jv.diaTxt(x.vence, ahora)})`).join("; ") + "." : "Sí te alcanza: todo queda antes de su fecha.";
  }
  function hablar(p, ahora) {
    const hoy = p.bloques.filter((b) => Jv.iso(b.a) === Jv.iso(ahora)), px = p.bloques[0];
    return (hoy.length ? "Hoy: " + hoy.slice(0, 6).map((b) => `${h(b.a)}, ${b.texto}`).join("; ") + "." : "Hoy no te queda tiempo libre para pendientes." + (px ? ` Lo próximo: ${Jv.diaTxt(Jv.iso(px.a), ahora)}, ${px.texto}.` : "")) +
      (p.tarde.length ? " " + riesgos(p, ahora) : "");
  }
  Jv.plan = { estimar, planear, hablar, riesgos, ws, h };
})(typeof window !== "undefined" ? window : globalThis);
