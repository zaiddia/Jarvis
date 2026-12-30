/* J.A.R.V.I.S. 12.159 — cristal líquido. Pone detrás de la ventana tu fondo de escritorio difuminado y lo deja quieto cuando la mueves, dobla la
   luz en el borde de las barras (lente) y baja el nivel solo si el equipo va lento. Los estilos están en templates/_liquido.css. */
(() => {
  "use strict";
  const H = document.documentElement, qs = (s) => [...document.querySelectorAll(s)];
  if (window.cristal159 || !["127.0.0.1", "localhost"].includes(location.hostname)) return;
  const LENTES = "#shell .bar, #shell .xtabs, #shell .win-btns, .page-foot, .pidx, .dock, .ntc, .pal, dialog, #toast";
  let info = null, capa = null, foto = null, px = null, py = null, suave = false, svg = null, n = 0;
  const lento = () => { try { return localStorage.getItem("crz-lento") === "1"; } catch { return false; } };

  function pon() {
    if (capa) return;
    capa = document.createElement("div"); capa.className = "crz"; capa.setAttribute("aria-hidden", "true"); foto = document.createElement("i"); capa.append(foto);
    (document.getElementById("shell") || document.body).prepend(capa);
  }
  function mueve(fuerza) {
    if (!capa || !info.fondo || document.hidden) return;
    const x = window.screenX, y = window.screenY; if (!fuerza && x === px && y === py) return;
    px = x; py = y;
    const r = capa.getBoundingClientRect(), bx = Math.max(0, (outerWidth - innerWidth) / 2), by = Math.max(0, outerHeight - innerHeight - bx), W = screen.width, A = screen.height;
    const m = (v, t) => ((v % t) + t) % t;                       // en una segunda pantalla vuelve a empezar, como hace Windows
    foto.style.backgroundSize = `${W}px ${A}px`; foto.style.backgroundRepeat = "repeat";
    foto.style.backgroundPosition = `${-m(x + bx + r.left, W)}px ${-m(y + by + r.top, A)}px`;
  }

  /* la lente: un mapa de desplazamiento del tamaño de la pieza; en el borde la imagen de atrás se dobla, como en un vidrio grueso */
  function lente(el) {
    const w = Math.round(el.offsetWidth), h = Math.round(el.offsetHeight); if (w < 40 || h < 24 || w * h > 700000 || el.dataset.lq === w + "x" + h) return;
    el.dataset.lq = w + "x" + h;
    const R = Math.min(parseFloat(getComputedStyle(el).borderTopLeftRadius) || 0, w / 2, h / 2), B = Math.min(20, h / 2.4), c = document.createElement("canvas"); c.width = w; c.height = h;
    const g = c.getContext("2d"), im = g.createImageData(w, h), d = im.data;
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const qx = Math.abs(x + .5 - w / 2) - (w / 2 - R), qy = Math.abs(y + .5 - h / 2) - (h / 2 - R), ax = Math.max(qx, 0), ay = Math.max(qy, 0), l = Math.hypot(ax, ay);
      const dentro = R - l - Math.min(Math.max(qx, qy), 0), k = dentro < B && dentro > 0 ? (1 - dentro / B) ** 2 : 0, i = (y * w + x) * 4;
      let nx = 0, ny = 0; if (k) { if (l > 0) { nx = ax / l; ny = ay / l; } else if (qx > qy) nx = 1; else ny = 1; nx *= Math.sign(x + .5 - w / 2); ny *= Math.sign(y + .5 - h / 2); }
      d[i] = 128 - nx * k * 127; d[i + 1] = 128 - ny * k * 127; d[i + 2] = 128; d[i + 3] = 255;
    }
    g.putImageData(im, 0, 0);
    const id = el.dataset.lqid || (el.dataset.lqid = "lq" + ++n);
    if (!svg) { svg = document.createElementNS("http://www.w3.org/2000/svg", "svg"); svg.setAttribute("width", 0); svg.setAttribute("height", 0); svg.style.position = "absolute"; svg.setAttribute("aria-hidden", "true"); document.body.append(svg); }
    const old = svg.querySelector("#" + id); if (old) old.remove();
    svg.insertAdjacentHTML("beforeend", `<filter id="${id}" x="0" y="0" width="${w}" height="${h}" filterUnits="userSpaceOnUse" color-interpolation-filters="sRGB"><feImage href="${c.toDataURL()}" x="0" y="0" width="${w}" height="${h}" result="m"/><feDisplacementMap in="SourceGraphic" in2="m" scale="46" xChannelSelector="R" yChannelSelector="G"/></filter>`);
    el.style.backdropFilter = `blur(5px) url(#${id}) blur(3px) saturate(185%) brightness(1.18)`;
  }
  const quitaLentes = () => qs("[data-lq]").forEach((e) => { delete e.dataset.lq; e.style.backdropFilter = ""; });
  let ro = null;
  function lentes() {
    if (!H.classList.contains("lq") || suave) { quitaLentes(); return; }
    ro = ro || new ResizeObserver((L) => requestAnimationFrame(() => { if (!suave && H.classList.contains("lq")) L.forEach((e) => lente(e.target)); }));
    qs(LENTES).forEach((e) => ro.observe(e));
  }

  /* ¿va fluido? 50 cuadros mientras mueves el ratón; si la mitad pasa de 40 ms, queda el cristal suave en este equipo */
  function mide() {
    if (!info || info.fx !== "auto" || suave) return;
    const t = []; let a = 0;
    const f = (x) => { if (a) t.push(x - a); a = x; if (t.length < 50) return requestAnimationFrame(f); t.sort((p, q) => p - q); if (t[25] > 40 && t[49] < 1000 && !document.hidden) { try { localStorage.setItem("crz-lento", "1"); } catch { /* sin almacenamiento */ } aplica(info); } };
    requestAnimationFrame(f);
  }

  function aplica(d) {
    info = d;
    const on = d.look === "stark";
    H.classList.toggle("lq", on);
    if (!on) { if (capa) { capa.remove(); capa = null; } H.classList.remove("lq-foto", "lq-suave"); quitaLentes(); return; }
    pon();
    suave = d.fx === "suave" || (d.fx === "auto" && (lento() || (navigator.hardwareConcurrency || 8) <= 2));
    H.classList.toggle("lq-suave", suave); H.style.setProperty("--gl", d.nivel / 100);
    if (!d.fondo) { capa.classList.remove("foto"); H.classList.remove("lq-foto"); foto.style.backgroundImage = ""; }
    else if (capa.dataset.f !== d.fondo) {
      const u = `/cristal159/fondo.jpg?v=${d.fondo}`, i = new Image();
      i.onload = () => { capa.dataset.f = d.fondo; foto.style.backgroundImage = `url(${u})`; capa.classList.add("foto"); H.classList.add("lq-foto"); mueve(true); };
      i.src = u;
    } else { capa.classList.add("foto"); H.classList.add("lq-foto"); mueve(true); }
    lentes();
  }
  const pide = () => fetch("/cristal159").then((r) => r.json()).then(aplica).catch(() => {});
  window.cristal159 = { pide, aplica, lentes };
  pide();
  setInterval(mueve, 90); addEventListener("resize", () => mueve(true)); addEventListener("focus", pide); setInterval(() => document.hidden || pide(), 60000);
  addEventListener("pointermove", () => setTimeout(mide, 1500), { once: true });
  /* en Ajustes la transparencia se ve mientras mueves la barra; lo demás, al guardar */
  document.addEventListener("input", (e) => { if (e.target.dataset && e.target.dataset.key === "glass_level") H.style.setProperty("--gl", e.target.value / 100); });
  document.addEventListener("click", (e) => { if (e.target.closest && e.target.closest(".page-foot button")) setTimeout(pide, 900); });
  /* en el HUD: la luz sigue al ratón sobre las tarjetas (las otras ventanas lo hacen con vidrio.js) */
  if (document.getElementById("shell")) document.addEventListener("pointermove", (e) => { const c = e.target.closest && e.target.closest(".dcard"); if (c) { const r = c.getBoundingClientRect(); c.style.setProperty("--mx", `${e.clientX - r.left}px`); c.style.setProperty("--my", `${e.clientY - r.top}px`); } }, { passive: true });
})();
