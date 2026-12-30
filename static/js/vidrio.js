/* J.A.R.V.I.S. 12.151 — lo que se mueve en el estilo de cristal: la luz que sigue al ratón sobre cada lámina y el relleno
   de las barras deslizantes. Un solo oyente por ventana y un cuadro por movimiento, para que no pese. */
(() => {
  "use strict";
  const S = ".card, .box, .panel, .sum, .prj, .dev, .ctl, .glass, .who, .sgroup, .tile, .qa, .cap, .ov-hero, .hero, .c";
  let last = null, ev = null;
  document.addEventListener("pointermove", (e) => {
    if (e.pointerType === "touch") return;
    if (!ev) requestAnimationFrame(() => {
      const el = ev.target.closest && ev.target.closest(S), x = ev.clientX, y = ev.clientY; ev = null;
      if (last && last !== el) { last.style.removeProperty("--mx"); last.style.removeProperty("--my"); }
      last = el;
      if (!el) return;
      const r = el.getBoundingClientRect();
      el.style.setProperty("--mx", `${x - r.left}px`); el.style.setProperty("--my", `${y - r.top}px`);
    });
    ev = e;
  }, { passive: true });
  const fill = (r) => { const a = Number(r.min || 0), b = Number(r.max || 100); r.style.setProperty("--p", `${b > a ? Math.max(0, Math.min(100, ((r.value - a) / (b - a)) * 100)) : 0}%`); };
  const all = () => document.querySelectorAll("input[type=range]").forEach(fill);
  document.addEventListener("input", (e) => { if (e.target.type === "range") fill(e.target); });
  window.vidrioBarras = all;                       // Ajustes la llama al cargar los valores
  const yo = document.currentScript;               // 12.157: el menú del clic derecho, en todas las ventanas
  if (yo) { const c = document.createElement("script"); c.src = yo.src.replace("vidrio.js", "cristal.js"); document.head.append(c); }      // 12.159
  if (yo) { const m = document.createElement("script"); m.src = yo.src.replace("vidrio.js", "menu157.js"); document.head.append(m); }
  addEventListener("load", () => { all(); setTimeout(all, 1200); });
})();
