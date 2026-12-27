/* «Ver mi PC»: la pantalla del computador en vivo, para verla y tocarla. Todo viaja en el sobre cifrado de app.js; el PIN no se guarda. */
(function () {
  "use strict";
  const Jv = window.Jv, TECLAS = [["Enter", "enter"], ["Borrar", "borrar"], ["Esc", "esc"], ["Tab", "tab"], ["↑", "arriba"], ["↓", "abajo"], ["←", "izquierda"], ["→", "derecha"], ["Copiar", "ctrl+c"], ["Pegar", "ctrl+v"], ["Deshacer", "ctrl+z"], ["Guardar", "ctrl+s"], ["Cambiar ventana", "alt+tab"], ["Escritorio", "win+d"], ["Inicio", "win"]];
  /* Del dedo a la pantalla. vista: { x, y, z } es cómo está corrida y ampliada la imagen dentro del recuadro. */
  const punto = (px, py, vi, w, h) => { const x = (px - vi.x) / (w * vi.z), y = (py - vi.y) / (h * vi.z); return x >= 0 && x <= 1 && y >= 0 && y <= 1 ? { x: +x.toFixed(4), y: +y.toFixed(4) } : null; };
  const ajusta = (vi, W, H, w, h) => { const z = Math.min(6, Math.max(1, vi.z)), eje = (p, C, c) => (c * z <= C ? (C - c * z) / 2 : Math.min(0, Math.max(C - c * z, p))); return { z, x: eje(vi.x, W, w), y: eje(vi.y, H, h) }; };
  const amplia = (vi, z, cx, cy) => { const q = Math.min(6, Math.max(1, z)), k = q / vi.z; return { z: q, x: cx - (cx - vi.x) * k, y: cy - (cy - vi.y) * k }; };
  let ses = "", act = null;

  function abre({ sobre, el, btn }) {
    if (act) return;
    const caja = el("div", ""); caja.id = "mipc"; document.body.append(caja);
    const estado = el("p", "sua", ""); estado.setAttribute("aria-live", "polite");
    const cerrar = () => { const s = ses; ses = ""; act = null; document.removeEventListener("visibilitychange", vuelve); window.removeEventListener("resize", mide); caja.remove(); if (s) sobre("/api/pc", { op: "salir", s }, 4).catch(() => {}); };
    act = { cerrar };
    let vivo = false, img = null, marco = null, puntero = null, vi = { x: 0, y: 0, z: 1 }, h = "", w0 = 16, a0 = 9, modo = "tocar", reloj = 0, pide = 0, manda = Promise.resolve();
    const caja_ = () => { const W = marco.clientWidth, H = marco.clientHeight, k = Math.min(W / w0, H / a0); return { W, H, w: w0 * k, h: a0 * k }; };
    const pinta = () => { const c = caja_(); vi = ajusta(vi, c.W, c.H, c.w, c.h); img.style.width = c.w + "px"; img.style.height = c.h + "px"; img.style.transform = `translate(${vi.x}px,${vi.y}px) scale(${vi.z})`; if (puntero.r) puntero.style.transform = `translate(${vi.x + puntero.r[0] * c.w * vi.z}px,${vi.y + puntero.r[1] * c.h * vi.z}px)`; };
    const mide = () => { if (img) pinta(); };
    const vuelve = () => { if (!document.hidden && vivo) mira(0); };
    window.addEventListener("resize", mide); document.addEventListener("visibilitychange", vuelve);
    const pedir = (x, seg) => sobre("/api/pc", Object.assign({ s: ses }, x), seg || 10).then((r) => { if (r.cerrada) { ses = ""; vivo = false; entrada(r.error); throw null; } if (r.error) throw new Error(r.error); return r; });
    const di = (e) => { if (e && act) estado.textContent = e.message; };
    /* las órdenes van en fila, para que lleguen en el orden en que tocaste */
    const haz = (x) => { manda = manda.then(() => (act && ses ? pedir(x) : null)).then(() => { if (vivo) { estado.textContent = ""; mira(80); } }).catch(di); };
    function mira(ms) { clearTimeout(reloj); reloj = setTimeout(async () => {
      if (!vivo || document.hidden) return; const yo = ++pide;
      try {
        const r = await pedir({ op: "ver", h, ancho: Math.round(Math.min(1600, caja_().w * Math.min(2, window.devicePixelRatio || 1) * Math.min(2, vi.z))) });
        if (yo !== pide || !act) return;
        marco.classList.toggle("privada", !!r.privada);
        if (r.privada) { estado.textContent = "Hay una ventana privada delante (claves, banco o pagos). Eso se hace en el PC."; h = ""; }
        else { if (estado.dataset.red || /privada/.test(estado.textContent)) { estado.textContent = ""; delete estado.dataset.red; } if (r.img) { h = r.h; w0 = r.w; a0 = r.a; img.src = "data:image/jpeg;base64," + r.img; } puntero.r = r.r; pinta(); }
        mira(350);
      } catch (e) { if (e && act && yo === pide) { estado.textContent = "Se cortó la conexión. Reintentando…"; estado.dataset.red = "1"; mira(2500); } }
    }, ms); }

    function entrada(aviso) {
      const i = el("input"); i.type = "password"; i.inputMode = "numeric"; i.autocomplete = "off"; i.id = "mipc-pin";
      const ok = btn("Ver mi PC", entra, "p"); estado.textContent = aviso || "";
      async function entra() { if (!i.value) return; ok.disabled = true; estado.textContent = "Conectando…"; const pin = i.value; i.value = "";
        try { const r = await sobre("/api/pc", { op: "entrar", pin }, 12); if (!act) return; if (!r.ok) { estado.textContent = r.error; ok.disabled = false; i.focus(); return; } ses = r.s; estado.textContent = ""; pantalla(); } catch (e) { if (act) { estado.textContent = e.message; ok.disabled = false; } } }
      i.addEventListener("keydown", (e) => { if (e.key === "Enter") entra(); });
      caja.className = "pin"; caja.replaceChildren(el("h2", "", "Ver mi PC"), el("p", "", "Escribe el PIN de Jarvis. Verás la pantalla del computador y podrás manejarla; allá sale un aviso."), el("label", "", "PIN", i), estado, el("div", "bs", ok, btn("Volver", cerrar))); i.focus();
    }

    function pantalla() {
      marco = el("div", ""); marco.id = "mipc-marco"; img = el("img"); img.alt = "Pantalla del computador"; img.draggable = false; puntero = el("i", ""); marco.append(img, puntero);
      const texto = el("input"); texto.type = "text"; texto.placeholder = "Escribir en el PC"; texto.setAttribute("aria-label", "Escribir en el PC"); texto.autocapitalize = "off";
      const manda1 = () => { if (texto.value) { haz({ op: "texto", t: texto.value }); texto.value = ""; } else haz({ op: "tecla", k: "enter" }); };
      texto.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); manda1(); } });
      const arr = btn("Arrastrar", () => { modo = modo === "tocar" ? "arrastrar" : "tocar"; arr.classList.toggle("p", modo !== "tocar"); arr.setAttribute("aria-pressed", modo !== "tocar"); });
      const centro = () => { const c = caja_(); return punto(c.W / 2, c.H / 2, vi, c.w, c.h) || { x: .5, y: .5 }; };
      caja.className = ""; caja.replaceChildren(marco, estado, el("div", "tira", arr, btn("Subir", () => haz(Object.assign({ op: "toque", tipo: "rueda", n: 500 }, centro()))), btn("Bajar", () => haz(Object.assign({ op: "toque", tipo: "rueda", n: -500 }, centro()))), ...TECLAS.map(([t, k]) => btn(t, () => haz({ op: "tecla", k })))),
        el("div", "fila", texto, btn("Enviar", manda1, "p"), btn("Cerrar", cerrar)));
      gestos(); vivo = true; h = ""; mira(0);
    }

    function gestos() {
      const ds = new Map(); let ini = null, movio = false, largo = 0, pinza = null, toque1 = null, espera = 0;
      const pos = (e) => { const r = marco.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
      const en = (p) => { const c = caja_(); return punto(p.x, p.y, vi, c.w, c.h); };
      const toca = (tipo, p, q) => { const a = en(p), b = q && en(q); if (a && (!q || b)) haz(Object.assign({ op: "toque", tipo }, a, b ? { x2: b.x, y2: b.y } : {})); };
      const dos = () => { const [a, b] = [...ds.values()]; return { d: Math.hypot(a.x - b.x, a.y - b.y) || 1, x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }; };
      marco.addEventListener("pointerdown", (e) => { e.preventDefault(); if (document.activeElement) document.activeElement.blur(); marco.setPointerCapture(e.pointerId); const p = pos(e); ds.set(e.pointerId, p); clearTimeout(largo);
        if (ds.size === 1) { ini = p; movio = false; if (modo === "tocar") largo = setTimeout(() => { movio = true; toca("derecho", ini); if (navigator.vibrate) navigator.vibrate(20); }, 550); } else if (ds.size === 2) { movio = true; pinza = dos(); } });
      marco.addEventListener("pointermove", (e) => { if (!ds.has(e.pointerId)) return; const antes = ds.get(e.pointerId), p = pos(e); ds.set(e.pointerId, p);
        if (ds.size === 2 && pinza) { const q = dos(); vi = amplia(vi, vi.z * q.d / pinza.d, pinza.x, pinza.y); vi.x += q.x - pinza.x; vi.y += q.y - pinza.y; pinza = q; pinta(); return; }
        if (!movio && Math.hypot(p.x - ini.x, p.y - ini.y) > 10) { movio = true; clearTimeout(largo); }
        if (movio && modo === "tocar" && ds.size === 1) { vi.x += p.x - antes.x; vi.y += p.y - antes.y; pinta(); } });
      const fin = (e) => { if (!ds.has(e.pointerId)) return; const p = pos(e), uno = ds.size === 1; ds.delete(e.pointerId); clearTimeout(largo); if (ds.size < 2) { const era = pinza; pinza = null; if (era) return; } if (e.type === "pointercancel" || !uno) return;
        if (movio) { if (modo === "arrastrar" && ini) toca("arrastre", ini, p); return; }
        if (toque1 && Math.hypot(toque1.x - p.x, toque1.y - p.y) < 30) { clearTimeout(espera); toque1 = null; toca("doble", p); return; }
        toque1 = p; espera = setTimeout(() => { toque1 = null; toca("clic", p); }, 260); };
      marco.addEventListener("pointerup", fin); marco.addEventListener("pointercancel", fin);
    }
    entrada();
  }
  Jv.mipc = { abre, abierto: () => !!act, cierra: () => act && act.cerrar(), punto, ajusta, amplia };
})();
