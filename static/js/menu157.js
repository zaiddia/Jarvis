/* J.A.R.V.I.S. 12.157 — el menú del clic derecho: copiar, cortar, pegar y seleccionar todo. La ventana propia (WebView2) viene sin
   menú; en un navegador normal se deja el del navegador. */
(() => {
  "use strict";
  if (window.menu157 || !(window.pywebview || (window.chrome && window.chrome.webview))) return;
  window.menu157 = true;
  const pide = (d) => fetch("/portapapeles", { method: "POST", headers: { "Content-Type": "application/json", "X-Jarvis": "1" }, body: JSON.stringify(d) }).then((r) => r.json());
  const TXT = /^(text|search|url|tel|email|password|number|)$/i;
  const campo = (n) => { const e = n.closest && n.closest("input, textarea, [contenteditable=''], [contenteditable=true]"); return e && !e.disabled && (e.tagName !== "INPUT" || TXT.test(e.getAttribute("type") || "")) ? e : null; };
  const css = document.createElement("style");
  css.textContent = `#menu157{position:fixed;z-index:2147483000;min-width:190px;margin:0;padding:6px;border-radius:12px;background:#111a2b;border:1px solid rgba(160,190,240,.28);box-shadow:0 18px 50px rgba(0,0,0,.55);font:14px/1.3 "Segoe UI Variable Text","Segoe UI",system-ui,sans-serif;text-shadow:none;-webkit-app-region:no-drag}
#menu157 button{display:flex;justify-content:space-between;gap:26px;width:100%;margin:0;padding:8px 11px;border:0;border-radius:8px;background:none;box-shadow:none;color:#eaf1ff;font:inherit;text-align:left;letter-spacing:normal;text-transform:none;cursor:default}
#menu157 button:hover,#menu157 button:focus-visible{background:rgba(120,165,255,.24);outline:0;filter:none;transform:none}#menu157 button:disabled{opacity:.42;background:none}#menu157 span{opacity:.6}
#menu157 p{margin:0;padding:8px 11px;max-width:240px;color:#ffcf87}`;
  document.head.append(css);
  let m = null;
  const cierra = () => { if (m) { m.remove(); m = null; } };
  const avisa = (t) => { if (!m) return; m.textContent = ""; const p = document.createElement("p"); p.setAttribute("role", "status"); p.textContent = t; m.append(p); setTimeout(cierra, 3200); };
  const copia = async (t) => { try { await navigator.clipboard.writeText(t); return true; } catch (_) { try { return (await pide({ copiar: t })).ok; } catch (e) { return false; } } };
  function mete(c, t) {                                 // como si se escribiera: se puede deshacer con Ctrl+Z y la página se entera
    c.focus();
    if (document.execCommand("insertText", false, t)) return;
    if ("value" in c) { const a = c.selectionStart ?? c.value.length, b = c.selectionEnd ?? a; c.setRangeText(t, a, b, "end"); c.dispatchEvent(new Event("input", { bubbles: true })); }
  }
  async function pega(c) {
    let r; try { r = await pide({ imagen: true }); } catch (_) { return avisa("No pude leer el portapapeles. Prueba con Ctrl+V."); }
    if (!r.ok) return avisa(r.msg);
    if (r.texto && c.id === "input" && c.maxLength > 0 && r.texto.length > c.maxLength) {      // el chat lo recibe como archivo, completo
      const d = new DataTransfer(); d.setData("text/plain", r.texto); cierra(); c.dispatchEvent(new ClipboardEvent("paste", { clipboardData: d, bubbles: true, cancelable: true })); return;
    }
    if (r.texto) { cierra(); return mete(c, c.tagName === "INPUT" ? r.texto.replace(/\s*[\r\n]+\s*/g, " ") : r.texto); }
    if (r.imagen) {                                     // una captura: igual que con Ctrl+V
      const b = await (await fetch(r.imagen)).blob(), d = new DataTransfer(); d.items.add(new File([b], "captura.png", { type: "image/png" })); cierra(); c.focus();
      c.dispatchEvent(new ClipboardEvent("paste", { clipboardData: d, bubbles: true, cancelable: true })); return;
    }
    avisa("No hay nada copiado.");
  }
  document.addEventListener("contextmenu", (e) => {
    if (e.defaultPrevented) return;
    cierra();
    if (e.target.closest("#menu157")) return e.preventDefault();
    const c = campo(e.target), sel = String(window.getSelection() || ""), L = [];
    if (c) {
      const val = "value" in c, a = val ? c.selectionStart : 0, b = val ? c.selectionEnd : 0, oculto = c.type === "password";
      const parte = val ? (a === null ? sel : c.value.slice(a, b)) : sel, fijo = !!c.readOnly;
      if (document.activeElement !== c) { c.focus(); if (val && a !== null) c.setSelectionRange(a, b); }
      L.push(["Cortar", "Ctrl+X", parte && !oculto && !fijo && (async () => { if (await copia(parte)) { c.focus(); document.execCommand("delete"); } cierra(); })],
             ["Copiar", "Ctrl+C", parte && !oculto && (async () => { await copia(parte); cierra(); })],
             ["Pegar", "Ctrl+V", !fijo && (() => pega(c))],
             ["Seleccionar todo", "Ctrl+A", (val ? c.value : c.textContent) && (() => { cierra(); c.focus(); val ? c.select() : window.getSelection().selectAllChildren(c); })]);
    } else {
      const g = e.target.closest(".msg, .log-line, pre, .c, .card"), a = e.target.closest("a[href]"), cuerpo = g && (g.querySelector(".msg-body") || g).innerText.trim();
      if (sel.trim()) L.push(["Copiar", "Ctrl+C", async () => { await copia(sel); cierra(); }]);
      if (a && /^https?:/.test(a.href)) L.push(["Copiar enlace", "", async () => { await copia(a.href); cierra(); }]);
      if (cuerpo) L.push([g.classList.contains("msg") ? "Copiar todo el mensaje" : "Copiar todo este cuadro", "", async () => { await copia(cuerpo); cierra(); }]);
      const inp = document.getElementById("input");
      if (inp && g && g.classList.contains("msg")) L.push(["Pegar en el chat", "", () => pega(inp)]);
    }
    if (!L.length) return;
    e.preventDefault();
    m = document.createElement("div"); m.id = "menu157"; m.setAttribute("role", "menu");
    L.forEach(([t, k, fn]) => { const b = document.createElement("button"), s = document.createElement("span"); b.type = "button"; b.setAttribute("role", "menuitem"); b.textContent = t; s.textContent = k; b.append(s); b.disabled = !fn; if (fn) b.addEventListener("click", (x) => { x.stopPropagation(); fn(); }); m.append(b); });
    m.addEventListener("mousedown", (x) => x.preventDefault());     // que no se pierda lo seleccionado
    document.body.append(m);
    m.style.left = Math.max(4, Math.min(e.clientX, innerWidth - m.offsetWidth - 6)) + "px"; m.style.top = Math.max(4, Math.min(e.clientY, innerHeight - m.offsetHeight - 6)) + "px";
  });
  document.addEventListener("pointerdown", (e) => { if (m && !m.contains(e.target)) cierra(); }, true);
  document.addEventListener("keydown", (e) => {
    if (!m) return;
    if (e.key === "Escape") { e.stopPropagation(); cierra(); }
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); const bs = [...m.querySelectorAll("button:not(:disabled)")], i = bs.indexOf(document.activeElement); if (bs.length) bs[(i + (e.key === "ArrowDown" ? 1 : -1) + bs.length) % bs.length].focus(); }
  }, true);
  addEventListener("blur", cierra); addEventListener("resize", cierra); document.addEventListener("scroll", (e) => { if (m && !m.contains(e.target)) cierra(); }, true);
})();
