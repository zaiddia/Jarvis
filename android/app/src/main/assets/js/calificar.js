/* 2.5: calificar hojas de respuesta con la cámara, la copia en el PC, el widget, el ayudante del teclado y los encargos en otras aplicaciones. */
(function () {
  "use strict";
  const Jv = window.Jv, O = Jv.omr, nat = (a, x) => Jv.nat(a, x), A = () => Jv.app, d = () => Jv.app.d(), E = (...x) => A().el(...x), B = (...x) => A().btn(...x), f1 = (n) => Jv.aula.f1(n);
  const exs = () => d().examenes, hojas = (ex) => ex.hojas = ex.hojas || {}, orden = () => Object.values(exs()).sort((a, b) => b.t - a.t);
  const suCurso = (ex) => { const k = Jv.aula.curso(String(ex.curso).split(" · ")[0]); return Object.keys(d().cursos).find((c) => c === ex.curso || (k && Jv.aula.curso(c) === k)) || ""; };
  const quedan = (ex) => Object.keys(hojas(ex)).length;

  // ---------------------------------------------------------------- guardar una hoja
  /** Queda en la evaluación y, si es de uno de tus cursos, en sus notas. → {nombre, nota, ok, total, mal} */
  function anota(ex, est, resp, nombre, clave) {
    const r = O.calificar(ex, est, resp); nombre = nombre || ex.estudiantes[est] || ""; const k = clave || (est ? String(est) : "s" + Jv.nuevoId());
    hojas(ex)[k] = { est, resp, nota: r.nota, ok: r.ok, nombre, t: Date.now(), env: false };
    const c = suCurso(ex), al = c && d().cursos[c].est.find((e) => Jv.norm(e) === Jv.norm(nombre)); if (al) { const n = d().cursos[c].notas; n[ex.titulo] = n[ex.titulo] || {}; n[ex.titulo][al] = r.nota; }
    ex.t = Date.now(); A().guardar(); manda(); return Object.assign({ nombre, anotada: !!al, k }, r);
  }

  // ---------------------------------------------------------------- con el PC
  let va = false, reloj = 0; function manda() { clearTimeout(reloj); reloj = setTimeout(() => conPc().catch(() => {}), 2500); }
  /** Lo que se hizo aquí va al PC, y las evaluaciones del PC vienen con su clave. */
  async function conPc() {
    if (va || !A().pc.ok || A().pc.via === "internet") return false; va = true;
    try {
      const nu = orden().filter((e) => e.mia && !e.pc).map((e) => ({ code: e.code, titulo: e.titulo, curso: e.curso, clave: e.clave, n_opt: e.n_opt, estudiantes: e.estudiantes })), rs = []; orden().forEach((e) => Object.entries(hojas(e)).forEach(([k, h]) => { if (!h.env && rs.length < 300) rs.push([e, k, h, h.t]); }));
      const r = await A().sobre("/api/examenes", { nuevas: nu, resultados: rs.map(([e, , h]) => ({ code: e.code, student: h.est, nombre: h.nombre, answers: h.resp })) }, 30); if (!r.ok) throw new Error(r.motivo);
      const mal = new Set((r.malas || []).map((m) => m.code)); nu.forEach((n) => { if (!mal.has(n.code)) exs()[n.code].pc = 1; }); rs.forEach(([e, , h, t]) => { if (!mal.has(e.code) && h.t === t) h.env = true; });
      r.examenes.forEach((p) => { const e = exs()[p.code]; if (mal.has(p.code)) return; if (!e) { if (!p.cerrado && !d().quitadas.includes(p.code)) exs()[p.code] = { code: p.code, titulo: p.titulo, curso: p.curso, clave: p.clave, n_opt: p.n_opt, estudiantes: p.estudiantes, versiones: p.versiones, vmap: p.vmap, hojas: {}, t: Date.now(), pc: 1 }; } else if (!e.mia) Object.assign(e, { clave: p.clave, n_opt: p.n_opt, estudiantes: p.estudiantes, versiones: p.versiones, vmap: p.vmap, cerrado: p.cerrado }); });
      const l = orden(); l.slice(60).forEach((e) => { if (Object.values(hojas(e)).every((h) => h.env)) delete exs()[e.code]; }); A().guardar(); return true;
    } finally { va = false; }
  }

  // ---------------------------------------------------------------- en la pestaña Aula
  function seccion() {
    const l = orden(), y = [E("h2", "", "Evaluaciones"), E("p", "sua", "Hojas de respuesta que se califican con la cámara, sin internet. Sirven las que haces aquí y las de Jarvis en el PC.")];
    y.push(E("div", "bs", l.length ? B("Calificar con la cámara", () => camara(), "p") : null, B("Nueva evaluación", () => nueva(), l.length ? "" : "p")));
    if (l.length) y.push(E("div", "c", ...l.slice(0, 12).map((e) => E("div", "f", E("span", "", e.titulo, E("small", "", `${e.curso}, ${e.clave.length} preguntas. ${quedan(e) ? `${quedan(e)} de ${Object.keys(e.estudiantes).length || "?"} calificadas` : "Sin calificar"}`)), B("Ver", () => ver(e))))));
    return y;
  }
  function nueva() {
    const cs = Object.keys(d().cursos); if (!cs.length) return A().dialogo("Nueva evaluación", [E("p", "", "Primero crea un curso con la lista de estudiantes: cada hoja sale con su nombre.")]);
    const s = E("select"); cs.forEach((c) => { const o = E("option", "", c); o.value = c; o.selected = c === d().cursoActivo; s.append(o); }); const [l1, t] = A().campo("Nombre", "text", "", { placeholder: "Quiz de fracciones", maxLength: 60 }), [l2, k] = A().campo("Respuestas correctas, en orden", "textarea", "", { rows: 3, placeholder: "A C B D A…", autocapitalize: "characters" }), cu = E("p", "sua", "Hasta 50 preguntas."), er = E("p", "mal");
    const n = E("select"); [3, 4, 5, 2].forEach((i) => { const o = E("option", "", `${i} (A a ${O.LET[i - 1]})`); o.value = i; o.selected = i === 4; n.append(o); }); k.addEventListener("input", () => { er.textContent = ""; const c = O.clave(k.value); cu.textContent = c.length ? `${c.length} preguntas.` : "Hasta 50 preguntas."; });
    A().dialogo("Nueva evaluación", [E("label", "", "Curso", s), l1, l2, cu, E("label", "", "Opciones por pregunta", n), er, E("div", "bs", B("Crear y hacer las hojas", async () => {
      const c = O.clave(k.value); if (!t.value.trim()) { er.textContent = "Ponle un nombre."; return; } if (c.length < 2) { er.textContent = "Escribe las respuestas correctas, por ejemplo: A C B D."; return; } const f = c.findIndex((x) => x < 0 || x >= +n.value); if (f >= 0) { er.textContent = c[f] < 0 ? `Falta la respuesta de la pregunta ${f + 1}.` : `La pregunta ${f + 1} dice ${O.LET[c[f]]}, pero solo hay opciones hasta la ${O.LET[+n.value - 1]}.`; return; }
      let code; do { code = 100 + Math.floor(Math.random() * 16284); } while (exs()[code]); const ex = exs()[code] = { code, titulo: t.value.trim(), curso: s.value, clave: c, n_opt: +n.value, estudiantes: Object.fromEntries(d().cursos[s.value].est.slice(0, 120).map((e, i) => [i + 1, e])), hojas: {}, t: Date.now(), mia: 1 };
      await A().guardar(); manda(); A().irA("aula"); ver(ex); imprime(ex, er); }, "p"))]);
  }
  async function imprime(ex) { try { const n = `Hojas ${ex.titulo} ${ex.curso}`.replace(/[^\p{L}\p{N} ._-]/gu, "").slice(0, 70), x = await nat("archivo", { nombre: n + ".pdf", tipo: "application/pdf", b64: Jv.docs.b64(O.hojas(ex)), abrir: true }); aviso(`Las hojas quedaron en ${x.donde}. Imprímelas en tamaño A4, sin ajustar.`); } catch (e) { aviso(e.message); } }
  const aviso = (t) => { const p = A().$("#ev-aviso"); if (p) p.textContent = t; };
  function ver(ex) {
    const hs = Object.entries(hojas(ex)).sort((a, b) => (a[1].est || 999) - (b[1].est || 999)), faltan = Object.entries(ex.estudiantes).filter(([k]) => !hojas(ex)[k]).map((x) => x[1]), p = E("p", "sua"); p.id = "ev-aviso"; const y = [E("p", "sua", `${ex.curso}, ${ex.clave.length} preguntas, código ${ex.code}.`), E("div", "bs", B("Calificar", () => camara(ex), "p"), B("Hojas para imprimir", () => imprime(ex)), hs.length ? B("Excel (CSV)", async () => { try { aviso(await nat("descargar", { nombre: `Notas ${ex.titulo} ${ex.curso}.csv`.replace(/[\\/:*?"<>|]/g, " "), tipo: "text/csv", texto: csv(ex) })); } catch (e) { aviso(e.message); } }) : null), p];
    if (hs.length) {
      const pr = hs.reduce((a, [, h]) => a + h.nota, 0) / hs.length; y.push(E("h3", "", `Promedio ${f1(pr)}`), E("div", "c", ...hs.map(([k, h]) => E("div", "f", E("span", "", h.nombre || "Sin nombre", E("small", "", `${h.ok} de ${ex.clave.length}`)), B(f1(h.nota), () => corrige(ex, k), h.nota < 3 ? "falta" : "")))));
      if (faltan.length) y.push(E("p", "sua", `Faltan ${faltan.length}: ${faltan.slice(0, 12).join(", ")}${faltan.length > 12 ? "…" : ""}.`));
      const di = O.analisis(ex).filter((x) => x.pct < 60).sort((a, b) => a.pct - b.pct).slice(0, 6); if (hs.length > 2 && di.length) y.push(E("h3", "", "Lo que más les costó"), E("div", "c", ...di.map((x) => E("div", "f", E("span", "", `Pregunta ${x.q + 1}`, E("small", "", x.error >= 0 ? `La correcta es ${O.LET[x.k]}; muchos marcaron ${O.LET[x.error]}` : `La correcta es ${O.LET[x.k]}`)), E("span", "", x.pct + " %")))));
      if (!suCurso(ex)) y.push(E("p", "sua", `Las notas no pasan a un curso porque no tienes «${ex.curso}» en el celular.`));
    }
    y.push(E("div", "bs", B("Quitar evaluación", () => A().pregunta(`¿Quitar «${ex.titulo}» del celular?${ex.pc ? " En el PC se conserva." : ""} Las notas que ya están en el curso se quedan.`, "Quitar", () => { delete exs()[ex.code]; d().quitadas = [ex.code].concat(d().quitadas).slice(0, 100); A().guardar(); A().irA("aula"); }), "mal")));
    A().dialogo(ex.titulo, y);
  }
  const csv = (ex) => { const q = (s) => { s = String(s); if (/^[=+\-@]/.test(s)) s = "'" + s; return /[;"\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; }; return "\uFEFF" + [["Estudiante", "Aciertos", "Nota", ...ex.clave.map((_, i) => i + 1)]].concat(Object.values(hojas(ex)).sort((a, b) => (a.est || 999) - (b.est || 999)).map((h) => [h.nombre, h.ok, f1(h.nota), ...h.resp.map((a) => a === "multi" ? "doble" : a === null ? "" : O.LET[a])])).map((r) => r.map(q).join(";")).join("\r\n"); };
  /** Las respuestas leídas, una por una: se tocan para corregirlas. */
  function corrige(ex, k, vuelve) {
    const h = hojas(ex)[k], resp = h.resp.slice(), cl = O.claveDe(ex, h.est), no = E("strong"), di = E("div", "malla"), pinta = () => { const r = O.calificar(ex, h.est, resp); no.textContent = `${f1(r.nota)}, ${r.ok} de ${r.total}`; di.replaceChildren(...resp.map((a, i) => E("div", "fq" + (a === cl[i] ? " ok" : ""), E("span", "", String(i + 1)), ...Array.from({ length: ex.n_opt }, (_, o) => { const b = E("button", (a === o ? "on" : "") + (cl[i] === o ? " cl" : ""), O.LET[o]); b.type = "button"; b.setAttribute("aria-label", `Pregunta ${i + 1}, ${O.LET[o]}`); b.setAttribute("aria-pressed", a === o); b.addEventListener("click", () => { resp[i] = a === o ? null : o; pinta(); }); return b; }), a === "multi" ? E("small", "", "doble") : a === null ? E("small", "", "vacía") : null))); }; pinta();
    A().dialogo(h.nombre || "Sin nombre", [no, E("p", "sua", "La correcta tiene el borde de color. Toca una letra para cambiar lo que leí."), di, E("div", "bs", B("Guardar", () => { anota(ex, h.est, resp, h.nombre, k); A().cierra(); (vuelve || ver)(ex); }, "p"), B("Borrar esta hoja", () => A().pregunta(`¿Borrar la hoja de ${h.nombre || "sin nombre"}?`, "Borrar", () => { delete hojas(ex)[k]; A().guardar(); ver(ex); }), "mal"))]);
  }

  // ---------------------------------------------------------------- la cámara
  /** Pasa las hojas una por una frente a la cámara: cada una se lee, se califica y se anota sola. */
  async function camara(solo) {
    if (Jv.nuevo.vivo.on) { A().dialogo("Calificar", [E("p", "", "Termina primero la conversación en vivo.")]); return; } if (!orden().length) return nueva(); A().cierra(); await nat("ojos", { on: true }); let flujo;
    try { flujo = await navigator.mediaDevices.getUserMedia({ audio: false, video: { facingMode: "environment", width: { ideal: 1920 }, height: { ideal: 1440 } } }); } catch (e) { nat("ojos", { on: false }).catch(() => {}); throw new Error(e.name === "NotAllowedError" ? "No tengo permiso para usar la cámara." : "No pude abrir la cámara: puede estar en uso."); }
    const v = E("video"), capa = E("canvas"), es = E("p", "est", "Pon la hoja completa en la cámara"), re = E("div", "res"), ca = E("div", "calif", v, capa, es), c = document.createElement("canvas"), x = c.getContext("2d", { willReadFrequently: true }), pista = flujo.getVideoTracks()[0]; es.setAttribute("role", "status"); v.playsInline = true; v.muted = true; v.srcObject = flujo; v.play().catch(() => {});
    let fin = false, ant = "", listas = new Map(), espera = false, n = 0, mal = 0, ult = solo || null, luz = false; const para = () => { if (fin) return; fin = true; flujo.getTracks().forEach((t) => t.stop()); nat("ojos", { on: false }).catch(() => {}); if (ult && n) ver(ult); else if (A().vista() === "aula") A().irA("aula"); };
    const cuantas = E("span", "sua", "Ninguna todavía"), bl = (pista.getCapabilities ? pista.getCapabilities() : {}).torch ? B("Luz", () => { luz = !luz; pista.applyConstraints({ advanced: [{ torch: luz }] }).catch(() => {}); }) : null;
    A().dialogo(solo ? "Calificar " + solo.titulo : "Calificar", [ca, re, E("div", "bs", cuantas, bl)], para); const busca = (code) => exs()[code] || null;
    const dibuja = (q, ok) => { capa.width = c.width; capa.height = c.height; if (!q) return; const g = capa.getContext("2d"); g.lineWidth = c.width / 110; g.strokeStyle = ok ? "#6fe3a5" : getComputedStyle(document.documentElement).getPropertyValue("--ac"); g.beginPath(); q.forEach((p, i) => i ? g.lineTo(p.x, p.y) : g.moveTo(p.x, p.y)); g.closePath(); g.stroke(); };
    const lista = (ex, r, nombre, clave) => { ult = ex; n++; const k = anota(ex, r.est, r.resp, nombre, clave), du = r.duda.map((i) => i + 1); cuantas.textContent = n === 1 ? "1 hoja" : `${n} hojas`; nat("pip").catch(() => {}); if (navigator.vibrate) navigator.vibrate(40);
      re.replaceChildren(E("div", "c" + (k.nota < 3 ? " baja" : ""), E("div", "f", E("strong", "", k.nombre || "Sin nombre"), E("strong", "nt", f1(k.nota))), E("p", "sua", `${k.ok} de ${k.total}.${k.mal.length ? " Falló: " + k.mal.map((i) => i + 1).join(", ") + "." : " Todo bien."}`), du.length ? E("p", "ojo", `Mira bien la ${du.join(", la ")}: no quedó clara.`) : null, k.anotada ? null : E("p", "sua", "No está en la lista del curso: la nota queda solo aquí."), E("div", "bs", B("Corregir", () => { para2(); corrige(ex, k.k, (e) => camara(e)); }))));
      es.textContent = "Listo. Pasa la siguiente"; }, para2 = () => { n = 0; para(); };
    const quien = (ex, r) => { espera = true; const s = E("select"), o0 = E("option", "", "Escoge"); o0.value = ""; s.append(o0); Object.values(ex.estudiantes).filter((e, i) => !hojas(ex)[Object.keys(ex.estudiantes)[i]]).forEach((e) => { const o = E("option", "", e); o.value = e; s.append(o); }); const [l, i] = A().campo("O escribe el nombre", "text", ""); es.textContent = "¿De quién es esta hoja?"; const sigue = () => { espera = false; ant = ""; re.replaceChildren(); es.textContent = "Pasa la siguiente"; };
      re.replaceChildren(E("div", "c", E("strong", "", "Esta hoja no trae nombre"), E("label", "", "¿De quién es?", s), l, E("div", "bs", B("Guardar", () => { const q = s.value || i.value.trim(); if (!q) return; const u = Object.keys(ex.estudiantes).find((z) => Jv.norm(ex.estudiantes[z]) === Jv.norm(q)); espera = false; lista(ex, Object.assign({}, r, { est: ex.versiones ? r.est : +u || 0 }), q, u || ""); }, "p"), B("Saltar", sigue)))); };
    (function mira() {
      if (fin) return; if (v.videoWidth && !espera) {
        const k = Math.min(1, 1920 / Math.max(v.videoWidth, v.videoHeight)); c.width = Math.round(v.videoWidth * k); c.height = Math.round(v.videoHeight * k); x.drawImage(v, 0, 0, c.width, c.height); const r = O.leer(O.grises(x.getImageData(0, 0, c.width, c.height).data, c.width, c.height), busca);
        if (r.err) { dibuja(null); ant = ""; if (++mal > 5) es.textContent = { esquinas: "Que se vean los cuatro cuadros negros", codigo: "Acércate un poco y evita las sombras", ajena: `Esa hoja es de otra evaluación (código ${r.code})` }[r.err]; }
        else { mal = 0; const h = [r.code, r.est, r.resp].join("|"), ex = busca(r.code), ya = r.code + "|" + r.est, igual = r.est && listas.get(ya); dibuja(r.esq, h === ant);
          if (igual === h) es.textContent = "Ya está. Pasa la siguiente"; else if (h !== ant) { ant = h; es.textContent = "Quieta un momento…"; } else if (r.est && ex.estudiantes[r.est]) { listas.set(ya, h); lista(ex, r); } else if (listas.get("s|" + h)) es.textContent = "Ya está. Pasa la siguiente"; else { listas.set("s|" + h, 1); quien(ex, r); } }
      } setTimeout(mira, 130); })();
  }

  // ---------------------------------------------------------------- la copia en el PC
  const C = () => d().copia, destino = () => ({ base: d().pc.base, bases: d().pc.bases || [] });
  const todo = () => JSON.stringify({ v: 1, t: Date.now(), datos: Object.assign({}, d(), { chat: d().inf.priv ? [] : d().chat, inf: d().inf.priv ? Jv.chats.nuevo() : d().inf, pc: { base: "" }, sync: {} }), chats: Jv.caras.guardados }); let copiando = false;
  async function copia() { if (copiando) return; copiando = true; try { if (!d().sync.equipo) d().sync.equipo = "cel-" + Jv.nuevoId() + Jv.nuevoId(); await nat("copiaSube", Object.assign(destino(), { equipo: d().sync.equipo, json: todo() })); C().t = Date.now(); C().err = ""; } catch (e) { C().err = e.message; throw e; } finally { C().i = Date.now(); copiando = false; A().guardar(); } }
  /** Una vez al día, cuando el PC está cerca y nadie está conversando. */
  function sola() { const c = C(); if (c.on && A().pc.ok && A().pc.via !== "internet" && !Jv.nuevo.vivo.on && Date.now() - c.t > 864e5 && Date.now() - (c.i || 0) > 36e5) copia().catch(() => {}); }
  const cuando = (t) => new Date(t).toLocaleDateString("es-CO", { day: "numeric", month: "long", hour: "numeric", minute: "2-digit" });
  function enPc() {
    const c = C(), i = E("input"), m = E("p", c.err ? "mal" : "sua", c.err || (c.t ? `Última copia: ${cuando(c.t)}` : "Todavía no hay copia.")); i.type = "checkbox"; i.checked = c.on; i.addEventListener("change", () => { c.on = i.checked; A().guardar(); sola(); });
    return [E("h2", "", "Copia de este celular"), E("label", "sw", "Guardar una copia en el PC cada día", i), E("p", "sua", "Conversaciones, memoria, cursos y ajustes. Queda cifrada en el PC y solo la abre tu usuario de Windows. Las claves de la IA y del correo no van."), m,
      E("div", "bs", B("Guardar copia ahora", async (e) => { e.target.disabled = true; m.className = "sua"; m.textContent = "Guardando…"; await copia().catch(() => {}); A().irA("pc"); }), B("Recuperar", recupera))];
  }
  async function recupera() {
    let l; try { const r = await A().sobre("/api/copia", { accion: "lista" }, 15); if (!r.ok) throw new Error(r.motivo); l = r.copias; } catch (e) { A().dialogo("Copias", [E("p", "mal", /126/.test(e.message) ? "Actualiza Jarvis en el PC a la 12.163 o más nueva." : e.message)]); return; }
    A().dialogo("Copias en el PC", l.length ? [E("p", "sua", "Al recuperar una, reemplaza lo que hay ahora en este celular."), E("div", "c", ...l.map((x) => E("div", "f", E("span", "", cuando(x.t * 1000), E("small", "", `${x.modelo || "Celular"}${x.equipo === d().sync.equipo ? ", este celular" : ""}`)), B("Recuperar", () => A().pregunta(`¿Reemplazar lo que hay en este celular por la copia del ${cuando(x.t * 1000)}?`, "Reemplazar", async () => { A().dialogo("Recuperando", [E("p", "", "Un momento…")]); try { const j = JSON.parse(await nat("copiaBaja", Object.assign(destino(), { id: x.id }))); if (!j || !j.datos || !j.datos.ajustes) throw new Error("Esa copia está dañada."); await A().repone(j.datos, Array.isArray(j.chats) ? j.chats : []); A().dialogo("Listo", [E("p", "", "Recuperé la copia. Pega de nuevo las claves de la IA y del correo en Ajustes: por seguridad no viajan en la copia.")]); } catch (e) { A().dialogo("No se pudo", [E("p", "mal", e.message)]); } })))))] : [E("p", "", "Todavía no hay copias en este PC.")]);
  }

  // ---------------------------------------------------------------- el widget
  let vHuella = "", vReloj = 0; function ventana() { clearTimeout(vReloj); vReloj = setTimeout(() => { const x = { horario: d().horario, pend: d().notas.filter((n) => !n.hecho).sort((a, b) => (a.fecha || "9") + (a.hora || "") < (b.fecha || "9") + (b.hora || "") ? -1 : 1).slice(0, 12).map((n) => ({ t: n.texto.slice(0, 90), f: n.fecha || "" })) }, h = JSON.stringify(x); if (h === vHuella) return; vHuella = h; nat("ventana", x).catch(() => { vHuella = ""; }); }, 1500); }

  // ---------------------------------------------------------------- el teclado
  async function teclado(x) { let r; try { r = JSON.parse(x); const e = Jv.pluma.escondite(d()), t = Jv.pluma.limpia(await A().ia([{ rol: "user", texto: Jv.pluma.pide(r.que, e.esconde(r.texto)) }], Jv.pluma.SIS, 1800)); await nat("tecladoDa", { id: r.id, texto: e.devuelve(t) }); } catch (e) { if (r) nat("tecladoDa", { id: r.id, error: e.message }).catch(() => {}); } }

  // ---------------------------------------------------------------- encargos en otras aplicaciones
  let resp = null, parado = false, ocupado = false; function evento(x) { if (x === "para") parado = true; if (resp) { const f = resp; resp = null; f(x === "si"); } }
  async function encargo(app, tarea) {
    if (!await nat("manos", { haz: "listas" })) return "Para manejar otras aplicaciones, enciende «Manejar otras aplicaciones» en Ajustes › Poderes del teléfono."; if (ocupado) return "Ya estoy con otro encargo."; if (!Object.keys(A().claves()).some((k) => k.startsWith("clave_"))) return "Para eso necesito una IA. Pega tu clave en Ajustes.";
    const l = Jv.mejores(app, await A().ctx().nat("apps"), (a) => a.nombre); if (!l.length) return `No encuentro «${app}» en el celular.`; const a = l[0];
    return { confirma: `Voy a usar ${a.nombre} para: ${tarea}. Los textos de esa pantalla van a tu IA, sin los nombres de tus estudiantes. Te pregunto antes de enviar, comprar o borrar. ¿Empiezo?`, si: async () => {
      ocupado = true; parado = false; try { return await Jv.manos.hilo({ tarea, app: a.nombre, paquete: a.paquete, nat, ia: A().ia, d: d(), para: () => parado, duerme: (ms) => new Promise((ok) => setTimeout(ok, ms)),
        pregunta: async (t) => { await nat("manos", { haz: "avisa", texto: t, siNo: true }); const r = await new Promise((ok) => { const z = setTimeout(() => { resp = null; ok(false); }, 90000); resp = (b) => { clearTimeout(z); ok(b); }; }); if (!parado) await nat("manos", { haz: "avisa", texto: "Jarvis está manejando " + a.nombre }).catch(() => {}); return r; } }); } finally { ocupado = false; resp = null; } } };
  }
  Jv.encargo = encargo;
  Jv.calif = { seccion, camara, nueva, ver, conPc, anota, copia, sola, enPc, ventana, teclado, evento, encargo };
})();
