/* J.A.R.V.I.S. 12.159 — la pista de qué usar: una línea encima de donde escribes, solo cuando hay algo mejor para ese trabajo. */
window.guia159 = (socket, run, aviso) => {
  "use strict";
  const input = document.getElementById("input"), bar = document.getElementById("bar"); if (!input || !bar) return;
  const box = document.createElement("div"); box.className = "guia159"; box.hidden = true; box.setAttribute("role", "status"); bar.before(box);
  let t = 0, fin = 0, visto = "", cerrada = "";
  const quita = () => { box.hidden = true; clearTimeout(fin); };
  const b = (txt, fn, cl) => { const x = document.createElement("button"); x.type = "button"; x.textContent = txt; if (cl) x.className = cl; x.addEventListener("click", fn); return x; };
  function pon(c, texto, dicho) {
    if (!c || !c.k || cerrada === c.k) return quita();
    box.replaceChildren();
    const s = document.createElement("span"); s.append(`Para ${c.para} `);
    if (c.ia) { const f = document.createElement("b"); f.textContent = c.ia.nombre; s.append("te conviene ", f); } else s.replaceChildren(`Para ${c.para}, prueba:`);
    box.append(s);
    if (c.ia) box.append(b(dicho ? `Repetir con ${c.ia.nombre}` : "Usarla esta vez", () => { quita(); if (!dicho) input.value = ""; socket.emit("consejo159_usa", { texto, ia: c.ia.id }, (r) => { if (r && !r.ok) aviso(r.msg); }); }));
    if (c.util) box.append(b(c.util.t, () => { quita(); if (!dicho && c.util.orden.includes(":")) input.value = ""; run(c.util.orden); }));
    const x = b("✕", () => { quita(); cerrada = c.k; socket.emit("consejo159_no", { k: c.k }, (r) => { if (r && r.msg) aviso(r.msg); }); }, "x"); x.title = "Ahora no"; x.setAttribute("aria-label", "Cerrar la sugerencia"); box.append(x);
    box.hidden = false; clearTimeout(fin);
    if (dicho) fin = setTimeout(quita, 14000);
  }
  input.addEventListener("input", () => {
    clearTimeout(t); const v = input.value.trim(); if (v.length < 12) { visto = ""; cerrada = v ? cerrada : ""; return quita(); }
    t = setTimeout(() => { if (v === visto) return; visto = v; socket.emit("consejo159", { texto: v }, (c) => { if (input.value.trim() === v) pon(c, v); }); }, 650);
  });
  bar.addEventListener("submit", () => { clearTimeout(t); visto = ""; quita(); });
  /* 12.160: «¿Te lo recuerdo?»: contaste algo con fecha; no se guarda nada hasta que toques una opción */
  socket.on("recuerda160", (p) => {
    if (!p || !p.que) return quita();
    box.replaceChildren(); const s = document.createElement("span"), q = document.createElement("b"); q.textContent = p.que; s.append("¿Te lo recuerdo? ", q, ` (${p.cuando})`); box.append(s);
    p.opciones.forEach((o) => box.append(b(o.t, () => { quita(); run(o.orden); })));
    const x = b("✕", () => { quita(); socket.emit("consejo159_no", { k: "recordar" }, (r) => { if (r && r.msg) aviso(r.msg); }); }, "x"); x.title = "No hace falta"; x.setAttribute("aria-label", "No recordar"); box.append(x);
    box.hidden = false; clearTimeout(fin); fin = setTimeout(quita, 30000);
  });
  socket.on("consejo159", (c) => { if (!input.value.trim()) pon(c, c.texto, true); });
};
