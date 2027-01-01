/* J.A.R.V.I.S. 12.161 — los chats: cada tema en su conversación. Buscar, fijar, renombrar, borrar, y qué puede recordar cada uno. */
window.chats161 = (socket, pinta, aviso, lugar) => {
  "use strict";
  const box = document.getElementById("chats161"), bt = document.getElementById("btn-chats"), rot = document.getElementById("btn-chats-t"); if (!box || !bt) return {};
  const E = (t, c, x) => { const n = document.createElement(t); if (c) n.className = c; if (t === "button") n.type = "button"; if (x != null) n.textContent = x; return n; };
  const B = (x, f, c) => { const b = E("button", c, x); b.addEventListener("click", (e) => { e.stopPropagation(); f(b); }); return b; };
  let cur = { id: "", titulo: "", memoria: true, privado: false }, t = 0, edita = "";
  const q = E("input", "c161-q"); q.type = "search"; q.placeholder = "Buscar en todos los chats"; q.setAttribute("aria-label", "Buscar en todos los chats");
  const lista = E("div", "c161-l"), este = E("div", "c161-e");
  const arriba = E("div", "c161-a"); arriba.append(B("Chat nuevo", () => haz("nuevo", {}, true), "c161-n"), B("Chat privado", () => haz("privado", {}, true)));
  box.append(arriba, este, q, lista);
  function rotulo() { rot.textContent = cur.privado ? "Privado" : cur.titulo || "Chats"; bt.classList.toggle("priv", !!cur.privado); bt.title = (cur.privado ? "Chat privado: no se guarda" : cur.titulo ? `Chat: ${cur.titulo}` : "Tus chats") + " (Ctrl+H)"; }
  function haz(a, x, cierra) { socket.emit("chats161", Object.assign({ a, q: q.value }, x), (r) => { if (!r) return; if (!r.ok) { aviso(r.msg); if (!r.chats.length) return; } cur = r.cur; rotulo(); if (cierra && r.ok) ocultar(); else dibuja(r.chats); }); }
  function dia(s) { const d = new Date(s * 1000), h = new Date(), n = Math.round((new Date(h.toDateString()) - new Date(d.toDateString())) / 864e5); return n <= 0 ? d.toLocaleTimeString("es-CO", { hour: "numeric", minute: "2-digit" }) : n === 1 ? "ayer" : n < 7 ? d.toLocaleDateString("es-CO", { weekday: "long" }) : d.toLocaleDateString("es-CO", { day: "numeric", month: "short" }); }
  function dibuja(l) {
    este.replaceChildren();
    if (cur.privado) este.append(E("p", "", "Estás en un chat privado: no se guarda ni se usa para aprender. Al abrir otro, se borra."));
    else { const la = E("label", "c161-m"), i = E("input"); i.type = "checkbox"; i.checked = cur.memoria; i.addEventListener("change", () => haz("memoria", { id: cur.id, on: i.checked })); la.append(i, E("span", "", "En este chat, usar lo que Jarvis sabe de ti")); este.append(la); }
    lista.replaceChildren(); if (!l.length) lista.append(E("p", "c161-v", q.value ? "Ningún chat habla de eso." : "Aquí quedan tus conversaciones. Empieza a escribir y esta será la primera."));
    l.forEach((c) => {
      const f = E("div", "c161-i" + (c.id === cur.id ? " on" : ""));
      if (edita === c.id) { const i = E("input"); i.value = c.titulo; i.maxLength = 60; i.setAttribute("aria-label", "Nombre del chat"); const ya = () => { if (edita !== c.id) return; edita = ""; haz("nombra", { id: c.id, titulo: i.value }); }; i.addEventListener("keydown", (e) => { e.stopPropagation(); if (e.key === "Enter") ya(); if (e.key === "Escape") { edita = ""; dibuja(l); } }); i.addEventListener("blur", ya); f.append(i); lista.append(f); setTimeout(() => { i.focus(); i.select(); }); return; }
      const b = B("", () => haz("abre", { id: c.id }, true), "c161-b"); b.append(E("b", "", c.titulo || "Conversación"), E("small", "", c.pista || dia(c.t) + (c.memoria ? "" : ", sin memoria"))); if (c.id === cur.id) b.setAttribute("aria-current", "true");
      const fi = B("★", () => haz("fija", { id: c.id, on: !c.fijado }), "c161-x" + (c.fijado ? " si" : "")); fi.title = c.fijado ? "Soltar" : "Fijar arriba"; fi.setAttribute("aria-label", fi.title); fi.setAttribute("aria-pressed", !!c.fijado);
      const no = B("✎", () => { edita = c.id; dibuja(l); }, "c161-x"); no.title = "Cambiar el nombre"; no.setAttribute("aria-label", no.title);
      const bo = B("✕", (x) => { if (x.dataset.s) return haz("borra", { id: c.id }); x.dataset.s = 1; x.textContent = "¿Borrar?"; x.classList.add("mal"); setTimeout(() => { x.dataset.s = ""; x.textContent = "✕"; x.classList.remove("mal"); }, 3500); }, "c161-x"); bo.title = "Borrar este chat"; bo.setAttribute("aria-label", bo.title);
      f.append(b, fi, no, bo); lista.append(f);
    });
  }
  function abre() { lugar(); edita = ""; q.value = ""; box.hidden = false; bt.setAttribute("aria-expanded", "true"); haz(""); setTimeout(() => q.focus({ preventScroll: true }), 30); }
  function ocultar() { box.hidden = true; bt.setAttribute("aria-expanded", "false"); }
  const cambia = () => box.hidden ? abre() : ocultar();
  bt.addEventListener("click", (e) => { e.stopPropagation(); cambia(); }); box.addEventListener("click", (e) => e.stopPropagation()); document.addEventListener("click", () => { if (!box.hidden) ocultar(); });
  q.addEventListener("input", () => { clearTimeout(t); t = setTimeout(() => haz(""), 220); });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !box.hidden) { ocultar(); bt.focus(); } if (!(e.ctrlKey || e.metaKey) || e.altKey || e.shiftKey) return;
    const k = e.key.toLowerCase(); if (k === "h") { e.preventDefault(); cambia(); } else if (k === "n") { e.preventDefault(); haz("nuevo", {}, true); }
  });
  socket.on("chat161", (c) => { cur = c; rotulo(); if (!box.hidden) haz(""); });
  socket.on("chat_load", (c) => { cur = c; rotulo(); pinta(c.msgs || []); });
  socket.on("chats161_abre", () => { if (box.hidden) abre(); });
  socket.on("connect", () => haz("")); rotulo();
  return { nuevo: () => haz("nuevo", {}, true) };
};
