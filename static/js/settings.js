/* J.A.R.V.I.S. — ventana de ajustes */
(() => {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const form = $("#form");

  let meta = null;
  let saved = {};
  let dirty = false;
  const clears = new Set();          // claves de API que se borrarán al guardar

  function toast(msg, kind = "info", ms = 3800) {
    const t = document.createElement("div");
    t.className = `toast ${kind}`;
    t.textContent = msg;
    $("#toasts").appendChild(t);
    setTimeout(() => { t.classList.add("out"); setTimeout(() => t.remove(), 320); }, ms);
  }
  function setTheme(name) { document.documentElement.dataset.theme = name || "cyan"; }
  function setDirty(v) {
    dirty = v; $("#dirty").textContent = v ? "Cambios sin guardar" : "";
    $("#savebar").classList.toggle("show", !!v); $("#btn-discard").hidden = !v;          // 12.17: la barra aparece solo con cambios
    if (!v) $$(".field.changed").forEach((f) => f.classList.remove("changed"));
  }

  const fields = () => $$("[data-key]", form);

  function syncRange(input) {
    const out = input.parentElement.querySelector("output");
    if (!out) return;
    const v = Number(input.value);
    const unit = input.dataset.unit || "";
    if (input.dataset.signed) out.textContent = `${v > 0 ? "+" : ""}${v}${unit}`;
    else if (input.step && input.step.includes(".")) out.textContent = v.toFixed(1);
    else out.textContent = `${v}${unit}`;
  }
  function ensureOption(select, value, label) {
    if (![...select.options].some((o) => o.value === String(value))) select.add(new Option(label || String(value), value));
  }

  function fillVoices(list, selected) {
    const sel = $("#f-voice");
    sel.innerHTML = "";
    list.forEach(([id, label]) => sel.add(new Option(label, id)));
    ensureOption(sel, selected, selected);
    sel.value = selected;
  }
  function fillSwatches(themes, selected) {
    const g = (a, b, c) => `linear-gradient(120deg, ${a}, ${b} 62%, ${c})`;
    const colors = { cyan: g("#22e1ff", "#8b6cff", "#ff4fc8"), ambar: g("#ffbe46", "#ff7a5c", "#ff4fa0"), rojo: g("#ff5c6e", "#ff9650", "#c85aff"), verde: g("#34f0a5", "#28beff", "#b4f04a"),
      violeta: g("#b08cff", "#5aaaff", "#ff5ad2"), azul: g("#5aa0ff", "#8a6eff", "#3ce6ff"), magenta: g("#ff64cd", "#966eff", "#ffaa50"), hielo: g("#bee6ff", "#82aaff", "#c8aaff") };
    const box = $("#swatches");
    box.innerHTML = "";
    themes.forEach(([id, label]) => {
      const lab = document.createElement("label");
      lab.className = "swatch";
      lab.innerHTML = `<input type="radio" name="theme" value="${id}" data-key="theme"><b></b><span></span>`;
      $("b", lab).style.background = colors[id] || "#888";
      $("span", lab).textContent = label;
      $("input", lab).checked = id === selected;
      box.appendChild(lab);
    });
  }
  function fillPositions(list) {
    const sel = $("#f-position");
    sel.innerHTML = "";
    list.forEach(([id, label]) => sel.add(new Option(label, id)));
  }
  function fillSkills(list) {
    const ul = $("#skills-list");
    ul.innerHTML = "";
    list.forEach((s) => {
      const li = document.createElement("li");
      const b = document.createElement("b");
      b.textContent = (s.dangerous ? "⚠ " : "") + s.name.replace(/_/g, " ");
      const sp = document.createElement("span");
      sp.textContent = s.desc;
      li.append(b, sp);
      ul.appendChild(li);
    });
  }

  function showProvider(p) {
    $$("[data-provider]").forEach((n) => { n.hidden = n.dataset.provider !== p; });
    $("#ai-status").textContent = "Sin comprobar.";
    $("#ai-status").className = "status";
    $("#models-list").innerHTML = "";
  }

  /* 12.149: «Claves de IA». Cada clave tiene un campo principal (data-key) y copias en otras secciones (data-mirror) que se escriben juntas. */
  function renderKeys(s) {
    if (!s) return;
    $$("[data-kst]").forEach((c) => {
      const k = c.dataset.kst, main = $(`[data-key="${k}"]`), nueva = main && main.value.trim();
      const st = clears.has(k) && !nueva ? ["warn", "Se borrará al guardar"] : nueva ? ["warn", "Sin guardar"] : s[`${k}_set`] ? ["ok", "Guardada"] : ["", "Falta"];
      c.className = "kchip " + st[0]; c.textContent = st[1];
    });
    const info = $("#video-service-info"), sel = $("#f-video-service");
    if (info && sel) {
      const pid = { agnes: "agnes", grok: "xai", gemini: "gemini" }[sel.value];
      const falta = pid && !s[`${pid}_api_key_set`] && !$(`[data-key="${pid}_api_key"]`).value.trim();
      info.textContent = falta ? "Le falta la clave: ponla aquí abajo." : pid ? "Tiene su clave. Jarvis te dice el precio y pregunta antes de empezar." : "No necesita clave: Jarvis te pasa cada escena, recoge los clips que descargas y arma la película.";
      info.className = "status" + (falta ? " err" : " ok");
    }
    const g = $("#video-spent"), v = s.gemini_video_spent || {}, d = new Date(), mes = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
    if (g) g.textContent = `Este mes llevas ${(v.mes === mes ? Number(v.usd) || 0 : 0).toFixed(2).replace(".", ",")} dólares, como máximo.`;
  }

  function populate(s) {
    fields().forEach((f) => {
      const k = f.dataset.key;
      if (!(k in s)) return;
      if (f.type === "checkbox") f.checked = !!s[k];
      else if (f.type === "radio") f.checked = f.value === s[k];
      else if (f.hasAttribute("data-secret")) f.value = "";
      else if (f.tagName === "SELECT") { ensureOption(f, s[k]); f.value = String(s[k]); }
      else f.value = s[k];
      if (f.type === "range") syncRange(f);
    });
    $$("[data-mirror]").forEach((f) => { f.value = ""; f.placeholder = s[`${f.dataset.mirror}_set`] ? "•••••••• guardada (escribe para cambiarla)" : (f.dataset.hint || ""); });
    $$("[data-secret]").forEach((f) => {
      f.value = "";
      f.placeholder = s[`${f.dataset.key}_set`] ? "•••••••• guardada (escribe para cambiarla)" : (f.dataset.hint || "");
    });
    showProvider(s.ai_provider);
    showTtsBackend(s.tts_backend);
    setTimeout(() => renderOverview(s), 0);                                              // 12.17: el panel Resumen
    showSttBackend(s.stt_backend);
    setTheme(s.theme);
    document.documentElement.dataset.look = s.look || "stark";
    setDirty(false);
    clears.clear();
    if (window.vidrioBarras) window.vidrioBarras();
    $$("[data-kmsg]").forEach((m) => { m.textContent = ""; });
    renderKeys(s);
  }

  function showSttBackend(bk) {
    $$("[data-stt]").forEach((n) => { n.hidden = n.dataset.stt !== bk; });
    if (meta) {
      const rs = $("#refine-status");
      const m = meta.stt_refine_mode;
      rs.className = "status" + (m === "off" ? "" : " ok");
      rs.textContent = m === "gemini" ? "Ahora: Gemini transcribe las frases dirigidas a Jarvis."
        : m === "whisper" ? "Ahora: Whisper (en tu equipo) transcribe las frases dirigidas a Jarvis."
        : "Ahora: sin 2ª etapa. Para activarla, guarda tu clave de Gemini en «Claves de IA» o instala Whisper.";
      const st = $("#whisper-status");
      st.className = "status" + (meta.whisper_installed ? " ok" : " err");
      st.textContent = meta.whisper_installed
        ? "Whisper listo. La primera vez descarga el modelo (necesita internet esa vez)."
        : "Whisper no está instalado. En instalar.bat se incluye; o: pip install faster-whisper.";
    }
  }

  function renderUpdate(u, msg, ok) {
    if (!u) return;
    const st = $("#update-status"), notes = $("#update-notes");
    const info = u.info;
    let text = `Tienes la versión ${u.version}.`;
    if (u.frozen) text += " Esta copia es el .exe compilado: para actualizar, actualiza la carpeta del código y vuelve a compilar.";
    else if (info && info.newer) text += ` Hay una nueva: la ${info.version}${info.date ? " (" + info.date + ")" : ""}.`;
    else if (info) text += " Es la última publicada.";
    else if (!u.repo) text += " Escribe arriba el repositorio y guarda para poder buscar versiones nuevas.";
    if (msg) text = msg;
    st.textContent = text;
    st.className = "status" + (ok === false ? " err" : (info && info.newer) || ok ? " ok" : "");
    notes.hidden = !(info && info.newer && info.notes);
    if (info && info.notes) notes.textContent = `Novedades de la ${info.version}:\n${info.notes}`;
    $("#btn-update-apply").hidden = !(info && info.newer) || u.frozen || u.busy;
    $("#btn-update-apply").textContent = info && info.newer ? `Actualizar a la ${info.version}` : "Actualizar ahora";
    const rb = $("#btn-update-rollback");
    rb.hidden = !u.backup;
    if (u.backup) rb.textContent = `Deshacer la última actualización (volver a la ${u.backup.from})`;
  }

  function showLiveProvider(p) {
    $$("[data-livep]").forEach((n) => { n.hidden = n.dataset.livep !== p; });
    const L = (meta && meta.live_info) || {};
    const st = $("#oa-live-status");
    if (st) {
      const k = L.keys && L.keys.openai;
      st.className = "status" + (k ? " ok" : " err");
      st.textContent = k ? "Usa tu clave de ChatGPT guardada." : "Falta la clave de ChatGPT: guárdala en «Claves de IA».";
    }
  }

  function renderTelegram(msg, ok) {
    const T = (meta && meta.tg_info) || {};
    const st = $("#tg-status");
    if (!st) return;
    let text, cls = "";
    if (msg) { text = msg; cls = ok ? " ok" : " err"; }
    else if (!T.token) { text = "Pega el token del bot y guarda para empezar."; }
    else if (!T.remote) { text = "Activa «Controlar Jarvis desde el celular» para que obedezca tus mensajes."; }
    else if (T.ok) { text = "Conectado: escríbele a tu bot desde el celular."; cls = " ok"; }
    else if (T.error) { text = "Revisando la conexión… " + T.error; cls = " err"; }
    else { text = "Activado. Si no responde, pulsa Probar."; }
    st.textContent = text; st.className = "status" + cls;
  }

  function renderLive(msg, ok) {
    const L = (meta && meta.live_info) || {};
    const st = $("#live-status");
    let text, cls;
    if (msg) { text = msg; cls = ok ? " ok" : " err"; }
    else if (L.mode === "vivo") { text = "Ahora: conversación en vivo" + (L.model ? ` (${L.model}).` : "."); cls = " ok"; }
    else if (!L.key) { text = "Ahora: clásico. Para conversar en vivo guarda tu clave de Gemini en «Claves de IA»."; cls = ""; }
    else if (!L.ws) { text = "Ahora: clásico. Falta un componente: actualiza Jarvis o ejecuta instalar.bat."; cls = " err"; }
    else { text = "Ahora: clásico" + (L.why ? ` (${L.why}).` : "."); cls = ""; }
    st.textContent = text; st.className = "status" + cls;
  }

  function renderAiNow(a) {                                                      // 12.5: qué IA responde ahora
    const el = $("#ai-now");
    if (!el || !a) return;
    el.textContent = a.donde === "nube" ? `☁ IA en la nube: ${a.proveedor}${a.modelo ? " · " + a.modelo : ""}.`
      : a.donde === "local" ? `⌂ IA de tu equipo: ${a.modelo}${a.sin_internet ? " (sin internet)" : ""}.` : `✕ ${a.texto}.`;
    el.className = "status" + (a.donde === "ninguna" ? " err" : " ok");
  }
  function renderOffline() {
    const o = (meta && meta.offline_info) || {};
    renderAiNow(o.ahora);
    const now = $("#offline-now"), list = $("#offline-list"), btns = $("#offline-btns"), st = $("#offline-status");
    const a = o.ahora || {};
    now.textContent = o.offline ? "Ahora mismo: SIN INTERNET." : a.donde === "nube" ? `Ahora respondes con la IA en la nube (${a.proveedor}): todo funciona. Esto solo hace falta si se cae el internet.` : "";
    now.className = "status" + (o.offline ? " err" : "");
    list.textContent = ""; btns.textContent = ""; st.textContent = "";
    const item = (ok, txt) => { const li = document.createElement("li"); li.textContent = (ok ? "✓ " : "○ ") + txt; li.className = ok ? "ok" : "falta"; list.append(li); };
    item(!!o.local_model, o.ia || "");
    item(!!o.piper, o.voz || "");
    const btn = (label, what) => {
      const b = document.createElement("button"); b.type = "button"; b.className = "btn btn-ghost"; b.textContent = label;
      b.addEventListener("click", () => socket.emit("offline_setup", { what }, (r) => { st.textContent = (r && r.msg) || ""; st.className = "status" + (r && r.ok ? " ok" : " err"); }));
      btns.append(b);
    };
    if (o.ia_paso) {                                                             // 12.6: lo más fácil, sin Ollama
      const b = document.createElement("button"); b.type = "button"; b.className = "btn"; b.textContent = "Instalar la IA integrada (sin Ollama)";
      b.addEventListener("click", () => socket.emit("motor", { action: "instalar" }, (r) => { st.textContent = (r && r.msg) || ""; st.className = "status ok"; }));
      btns.append(b);
    }
    if (o.ia_paso === "componente" && !o.frozen) btn("Instalar el componente de Ollama", "componente");
    if (o.ia_paso === "instalar") btn("Instalar Ollama", "instalar");
    if (o.ia_paso === "abrir") btn("Abrir Ollama", "abrir");
    if (o.ia_paso === "modelo" || o.ia_paso === "instalar") btn("Preparar la IA sin internet", "modelo");
    if (o.voz_paso === "voz" && !o.frozen) btn("Instalar la voz sin internet", "voz");
    if (o.voz_paso === "voz" && o.frozen) item(false, "En la versión .exe la voz Piper se instala con la versión de Python de Jarvis.");
  }


  function showTtsBackend(bk) {
    $$("[data-ttsbk]").forEach((n) => { n.hidden = n.dataset.ttsbk !== bk; });
    if (meta) {
      const gs = $("#gemini-tts-status");
      gs.className = "status" + (meta.gemini_key_set ? " ok" : " err");
      gs.textContent = meta.gemini_key_set ? "Usa tu clave de Gemini guardada. Pulsa «Probar voz» para escucharla."
        : "Falta tu clave de Gemini: guárdala en «Claves de IA».";
      const st = $("#piper-status");
      if (meta.piper_installed) st.textContent = meta.piper_found ? `Voz lista: ${meta.piper_found}` : "Piper instalado, pero falta la voz. Ejecuta descargar_voz.py.";
      else st.textContent = "Piper no está instalado. En instalar.bat se incluye; o: pip install piper-tts.";
      st.className = "status" + (meta.piper_installed && meta.piper_found ? " ok" : meta.piper_installed ? " err" : " err");
    }
  }

  function collect() {
    const out = {};
    fields().forEach((f) => {
      const k = f.dataset.key;
      if (f.type === "radio") { if (f.checked) out[k] = f.value; return; }
      if (f.type === "checkbox") { out[k] = f.checked; return; }
      if (f.hasAttribute("data-secret")) { if (f.value.trim()) out[k] = f.value.trim(); return; }
      if (f.type === "range" || f.dataset.type === "number") { out[k] = Number(f.value); return; }
      out[k] = f.value;
    });
    clears.forEach((k) => { out[`${k}_clear`] = true; });
    return out;
  }

  function renderCaps() {
    const box = $("#caps");
    if (!box) return;
    box.innerHTML = "";
    (meta.capabilities || []).forEach(([cat, examples]) => {
      const card = document.createElement("div");
      card.className = "cap";
      const h = document.createElement("b");
      h.textContent = cat;
      const ul = document.createElement("ul");
      examples.forEach((ex) => {
        const li = document.createElement("li");
        li.textContent = "«" + ex + "»";
        ul.appendChild(li);
      });
      card.append(h, ul);
      box.appendChild(card);
    });
  }

  function renderAbout() {
    const rows = [
      ["Versión", meta.version],
      ["Ajustes", meta.config_path],
      ["Registro", meta.log_path],
      ["Modo", meta.portable ? "Portable (USB): todo se guarda en la memoria" : "Instalado en este equipo"],
      ["Archivo .env", meta.env_path ? `${meta.env_path} (${saved.env_keys.join(", ")})` : "No se usa"],
      ["Autoinicio", meta.autostart_supported ? "Disponible" : (meta.portable ? "Desactivado en modo USB" : "Solo en Windows")],
    ];
    const dl = $("#about");
    dl.innerHTML = "";
    rows.forEach(([k, v]) => {
      const dt = document.createElement("dt"); dt.textContent = k;
      const dd = document.createElement("dd"); dd.textContent = v;
      dl.append(dt, dd);
    });
  }

  /* ---------------- Socket ---------------- */
  const socket = io();
  socket.on("ai_now", (a) => renderAiNow(a));                                   // 12.5: qué IA responde, en vivo
  function renderMotor(m) {                                                      // 12.6: la IA integrada
    const st = $("#motor-status"), pick = $("#f-motor-pick"), tg = $("#btn-motor-toggle"), ins = $("#btn-motor-install");
    if (!st || !m) return;
    if (pick.options.length <= 1) (m.catalogo || []).forEach((c) => pick.append(new Option(`${c.nombre} · ${c.gb} GB`, c.id)));
    st.textContent = m.instalando ? (m.msg || "Instalando…") : m.modelo ? `Lista: ${m.modelo.replace(/\.gguf$/i, "")}${m.corriendo ? " · encendida" : " · apagada (se enciende sola al usarla)"}.`
      : m.recomendado ? `Sin instalar. Para este equipo se recomienda ${m.recomendado} (unos ${m.recomendado_gb} GB).` : "Sin instalar. Este equipo tiene poca memoria o poco disco para una IA local.";
    st.className = "status" + (m.modelo ? " ok" : "");
    ins.textContent = m.modelo ? "Cambiar de modelo" : "Instalar la IA integrada"; ins.disabled = !!m.instalando;
    tg.hidden = !m.modelo; tg.textContent = m.corriendo ? "Apagar" : "Encender";
    const vs = $("#motor-vision-status"), vb = $("#btn-motor-vision");                // 12.8: que vea
    if (vs && vb) {
      vs.textContent = m.ve ? "Ya ve imágenes: sin internet revisa talleres en foto y lee la pizarra." : m.modelo ? "Ahora solo entiende texto." : "Primero instala la IA integrada (o pulsa aquí y se instala con visión).";
      vs.className = "status" + (m.ve ? " ok" : "");
      vb.hidden = !!m.ve; vb.disabled = !!m.instalando;
    }
    const ts = $("#motor-tune-status"), tb = $("#btn-motor-tune");                  // 12.41: más rápida en este equipo
    if (ts && tb) {
      ts.textContent = m.ajuste || (m.viejo ? "Tu motor es anterior a junio de 2026: al ajustar se actualiza (los modelos nuevos y el adivinador lo necesitan)." : m.modelo ? "Sin ajustar todavía." : "Primero instala la IA integrada.");
      ts.className = "status" + (m.ajuste ? " ok" : "");
      tb.disabled = !m.modelo || !!m.instalando;
    }
  }
  socket.on("motor", renderMotor);
  function renderNv(r) {                                                         // 12.47: modelos gratis de NVIDIA
    const st = $("#nv-status"), list = $("#nv-list"), btn = $("#btn-nv-bench");
    if (!st || !r) return;
    btn.disabled = !!r.corriendo;
    st.textContent = r.corriendo ? (r.msg || "Probando…") : (r.resultados || []).length ? "Del más rápido al más lento:" : "Sin probar todavía.";
    list.textContent = "";
    (r.resultados || []).forEach((m) => {
      const row = document.createElement("div"); row.className = "row"; row.style.margin = "4px 0";
      const name = m.modelo.split("/").pop() + (m.proveedor === "iteracompute" ? " (IteraCompute)" : "");
      const tag = (m.modelo === r.conversar ? " · conversa" : "") + (m.modelo === r.pesados ? " · trabajos pesados" : "");
      const lab = document.createElement("span"); lab.className = "status" + (m.ok ? " ok" : " err"); lab.style.flex = "1";
      lab.textContent = `${m.ok ? "✓" : "✕"} ${name}: ${m.ok ? m.s.toFixed(1) + " s" : "no respondió"}${tag}`;
      row.appendChild(lab);
      if (m.ok) [["conversar", "Para conversar"], ["pesados", "Para trabajos pesados"]].forEach(([para, txt]) => {
        const b = document.createElement("button"); b.className = "btn btn-ghost"; b.type = "button"; b.textContent = txt;
        b.addEventListener("click", () => socket.emit("nvidia_bench", { action: "usar", modelo: m.modelo, para }, (x) => { renderNv(x); toast(x.msg, "ok"); }));
        row.appendChild(b);
      });
      list.appendChild(row);
    });
  }
  function renderMo(r) {                                    // 12.119: motores de IA local encontrados
    const st = $("#mo-status"), list = $("#mo-list");
    if (!st || !r) return;
    st.textContent = r.msg || "";
    list.textContent = "";
    (r.motores || []).forEach((m) => {
      const row = document.createElement("div"); row.className = "row"; row.style.margin = "4px 0";
      const lab = document.createElement("span"); lab.className = "status" + (m.clave ? " err" : " ok"); lab.style.flex = "1";
      lab.textContent = `${m.nombre} · puerto ${m.puerto}: ` + (m.clave ? "pide clave (póngala en «Personalizado»)" :
        (m.modelos || []).length ? (m.modelos || []).slice(0, 3).join(", ") : "sin modelos cargados");
      row.appendChild(lab);
      if (!m.clave && (m.modelos || []).length) {
        const b = document.createElement("button"); b.className = "btn btn-ghost"; b.type = "button"; b.textContent = "Usar";
        b.addEventListener("click", () => socket.emit("motores", { action: "usar", id: m.id }, (x) => { renderMo(x); toast(x.msg, x.ok ? "ok" : "err"); }));
        row.appendChild(b);
      }
      list.appendChild(row);
    });
  }
  const moBtn = $("#btn-mo-scan");
  if (moBtn) moBtn.addEventListener("click", () => { $("#mo-status").textContent = "Buscando…"; socket.emit("motores", { action: "buscar" }, renderMo); });
  socket.on("nvidia_bench", renderNv);
  socket.emit("nvidia_bench", {}, renderNv);
  $("#btn-nv-bench").addEventListener("click", () => socket.emit("nvidia_bench", { action: "probar" }, (r) => { renderNv(r); if (r.msg) $("#nv-status").textContent = r.msg; }));
  socket.emit("motor", {}, renderMotor);
  $("#btn-motor-install").addEventListener("click", () => socket.emit("motor", { action: "instalar", modelo: $("#f-motor-pick").value }, (r) => { renderMotor(r); $("#motor-status").textContent = r.msg || ""; }));
  $("#btn-motor-vision").addEventListener("click", () => socket.emit("motor", { action: "vision" }, (r) => { renderMotor(r); $("#motor-vision-status").textContent = r.msg || ""; }));
  $("#btn-motor-tune").addEventListener("click", () => socket.emit("motor", { action: "ajustar" }, (r) => { renderMotor(r); $("#motor-tune-status").textContent = r.msg || ""; }));
  $("#btn-motor-toggle").addEventListener("click", () => socket.emit("motor", { action: $("#btn-motor-toggle").textContent === "Apagar" ? "apagar" : "encender" }, (r) => { renderMotor(r); setTimeout(() => socket.emit("motor", {}, renderMotor), 8000); }));
  socket.on("connect", () => {
    socket.emit("get_settings", (res) => {
      meta = res;
      saved = res.settings;
      fillSwatches(res.themes, res.settings.theme);
      fillVoices(res.voices, res.settings.tts_voice);
      fillPositions(res.positions);
      fillSkills(res.skills);
      const wm = $("#f-whisper-model");
      wm.innerHTML = "";
      (res.whisper_models || []).forEach(([id, desc]) => wm.add(new Option(`${id} — ${desc}`, id)));
      ensureOption(wm, res.settings.whisper_model);
      wm.value = res.settings.whisper_model;
      const ov = $("#f-oa-voice"), dv = $("#f-dg-voice"), LI = res.live_info || {};
      ov.innerHTML = ""; dv.innerHTML = "";
      (LI.openai_voices || []).forEach(([id, d]) => ov.add(new Option(`${id} — ${d}`, id)));
      (LI.deepgram_voices || []).forEach(([id, d]) => dv.add(new Option(d, id)));
      const gv = $("#f-gvoice"), gm = $("#f-gmodel");
      gv.innerHTML = ""; gm.innerHTML = "";
      (res.gemini_tts_voices || []).forEach(([id, desc]) => gv.add(new Option(`${id} — ${desc}`, id)));
      (res.gemini_tts_models || []).forEach(([id, desc]) => gm.add(new Option(desc, id)));
      populate(res.settings);
      $("#f-autostart").disabled = !res.autostart_supported;
      if (!res.autostart_supported) $("#autostart-help").textContent = res.portable
        ? "Desactivado en modo USB, para no modificar el equipo donde lo uses."
        : "Disponible solo en Windows.";
      $("#alarm-status").textContent = res.alarm_found ? `Se usará: ${res.alarm_found}` : "Sin sonido: solo se oirá la voz.";
      $("#apps-status").textContent = res.app_count
        ? `${res.app_count} aplicaciones del menú Inicio listas para abrir por voz.`
        : res.apps_ready ? "No se encontraron aplicaciones (solo funciona en Windows)." : "Buscando aplicaciones del menú Inicio…";
      renderAbout();
      renderCaps();
      renderOffline();
      renderUpdate(res.update);
      renderLive();
      showLiveProvider(res.settings.live_provider);
      renderTelegram();
      renderProfile(res.profile);
      if (meta && meta.email_info) {
        const e = $("#email-status"), g = $("#email-google-status");
        if (meta.email_info.google && g) { g.textContent = "✓ Conectado con tu cuenta de Google: no necesitas contraseña de aplicación."; g.className = "status ok"; }
        else if (e && !meta.email_info.sender_ok && !meta.email_info.pass) { e.textContent = "Conecta el correo con una de las dos formas para enviar correos por voz."; e.className = "status"; }
      }
      loadBackups();
      loadMics(res.settings.mic_device);
      loadModels(false);
    });
  });
  socket.on("disconnect", () => toast("Se perdió el enlace con Jarvis.", "err"));

  /* ---------------- Interacción ---------------- */
  // 12.17: barra lateral por secciones; el título, la sección y el enlace (#ia) cambian con la pestaña
  function sectionOf(tab) { let el = tab.previousElementSibling; while (el && !el.classList.contains("snav-sec")) el = el.previousElementSibling; return el ? el.textContent : "Ajustes"; }
  const SEC = { voz: "voz", escucha: "voz", ia: "ia", claves: "ia", video: "ia", asistente: "ia", agente: "ia", aula: "trabajo", memoria: "trabajo", rutinas: "trabajo",
    cuentas: "conexion", integra: "conexion", casa: "conexion", conectores: "conexion", pc: "sistema", datos: "sistema", acerca: "sistema" };
  function goTab(id, anchor) {
    id = { integraciones: "integra" }[id] || id;
    const dest = typeof anchor === "string" ? $(anchor) : anchor;                       // 12.149: si el ajuste cambió de sección, se va a donde está
    if (dest && dest.closest(".pane")) id = dest.closest(".pane").dataset.pane;
    const t = $(`.tab[data-tab="${id}"]`);
    if (!t) return;
    $$(".tab").forEach((x) => x.classList.toggle("active", x === t));
    $$(".pane").forEach((p) => p.classList.toggle("active", p.dataset.pane === id));
    document.documentElement.dataset.sec = SEC[id] || "";                               // 12.151: el color y las luces de la sección
    $("#page-title").textContent = t.textContent.trim();
    $("#crumb").textContent = sectionOf(t);
    try { history.replaceState(null, "", "#" + id); } catch (e) { /* sin historial */ }
    form.scrollTop = 0; form.dispatchEvent(new Event("scroll"));
    if (anchor) {
      const el = typeof anchor === "string" ? $(anchor) : anchor;
      const box = el && (el.closest(".field") || el.closest(".sgroup") || el);
      if (box) setTimeout(() => { box.scrollIntoView({ behavior: "smooth", block: "center" }); box.classList.remove("flash"); void box.offsetWidth; box.classList.add("flash"); if (el.focus && el.matches("input,select,textarea")) el.focus({ preventScroll: true }); }, 60);
    }
  }
  window.jarvisGoTab = goTab;
  $$(".tab").forEach((t) => t.addEventListener("click", () => goTab(t.dataset.tab)));
  const startTab = (location.hash || "").slice(1);
  if (startTab && $(`.tab[data-tab="${startTab}"]`)) goTab(startTab);

  // 8.4: buscador de ajustes (en todas las pestañas a la vez)
  const plain = (s) => String(s || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  $$(".pane").forEach((p) => { const tab = $(`.tab[data-tab="${p.dataset.pane}"]`); if (tab) p.dataset.title = tab.textContent.trim(); });
  const noRes = document.createElement("p");
  noRes.className = "s-none"; noRes.hidden = true;
  form.prepend(noRes);
  function runSearch(q) {
    const words = plain(q).split(/\s+/).filter((w) => w.length > 1);
    const on = words.length > 0;
    form.classList.toggle("searching", on);
    $(".snav").classList.toggle("dim", on);
    let total = 0;
    $$(".pane").forEach((pane) => {
      let paneHits = 0;
      pane.querySelectorAll(":scope > .sgroup").forEach((card) => {
        const g = card.querySelector(".group");
        const gHit = on && g && words.every((w) => plain(g.textContent).includes(w));
        let hits = 0;
        [...card.children].filter((el) => !el.classList.contains("group")).forEach((el) => {
          const txt = el.textContent + " " + [...el.querySelectorAll("input,textarea")].map((i) => i.placeholder || "").join(" ");
          const hit = !on || gHit || words.every((w) => plain(txt).includes(w));
          el.classList.toggle("s-hide", on && !hit);
          if (hit) hits++;
        });
        card.classList.toggle("s-hide", on && !hits);
        paneHits += on ? hits : 0;
      });
      [...pane.children].filter((el) => !el.classList.contains("sgroup") && !el.classList.contains("pane-head")).forEach((el) => el.classList.toggle("s-hide", on));
      pane.classList.toggle("s-empty", on && !paneHits);
      const badge = $(`.tab[data-tab="${pane.dataset.pane}"] .hits`);
      if (badge) badge.textContent = on && paneHits ? paneHits : "";
      total += paneHits;
    });
    noRes.hidden = !on || total > 0;
    noRes.textContent = on ? `No encuentro ajustes con «${q}». Prueba con otra palabra (voz, telegram, clave, horario…).` : "";
    const act = $(".tab.active");
    $("#page-title").textContent = on ? `${total} resultado${total === 1 ? "" : "s"} para «${q.trim()}»` : (act ? act.textContent.trim() : "Ajustes");
    $("#crumb").textContent = on ? "Búsqueda" : (act ? sectionOf(act) : "Ajustes");
    if (on) form.scrollTop = 0;
  }
  $("#s-search").addEventListener("input", (e) => runSearch(e.target.value));
  $("#s-search").addEventListener("keydown", (e) => { if (e.key === "Escape") { e.target.value = ""; runSearch(""); } });
  $$(".tab").forEach((t) => t.addEventListener("click", () => { if ($("#s-search").value) { $("#s-search").value = ""; runSearch(""); } }));

  form.addEventListener("input", (e) => {
    const f = e.target;
    const kk = f.dataset.mirror || (f.hasAttribute("data-secret") && f.dataset.key);       // 12.149: la misma clave, igual en todas las secciones
    if (kk) {
      $$(`[data-key="${kk}"], [data-mirror="${kk}"]`).forEach((x) => { if (x !== f) x.value = f.value; });
      if (f.value.trim()) clears.delete(kk);
      setDirty(true); renderKeys(saved);
    }
    if (f.dataset.key === "video_service") renderKeys(saved);
    if (f.type === "range") syncRange(f);
    if (f.dataset.key === "theme") setTheme(f.value);
    if (f.dataset.key === "look") document.documentElement.dataset.look = f.value;       // 12.6: estilo en vivo
    if (f.dataset.key === "ai_provider") { showProvider(f.value); loadModels(false); }
    if (f.dataset.key === "tts_backend") showTtsBackend(f.value);
    if (f.dataset.key === "live_provider") showLiveProvider(f.value);
    if (f.dataset.key === "stt_backend") showSttBackend(f.value);
    if (f.dataset.key) setDirty(true);
  });
  form.addEventListener("change", (e) => { if (e.target.dataset.key) setDirty(true); });
  form.addEventListener("input", (e) => { const f = e.target.closest(".field"); if (f && e.target.dataset.key) f.classList.add("changed"); });
  form.addEventListener("change", (e) => { const f = e.target.closest(".field"); if (f && e.target.dataset.key) f.classList.add("changed"); });
  $("#btn-discard").addEventListener("click", () => { if (confirm("¿Descartar los cambios sin guardar?")) { dirty = false; location.reload(); } });
  // 12.17: atajos de la ventana
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); $("#s-search").focus(); $("#s-search").select(); }
    else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") { e.preventDefault(); if (dirty) $("#btn-save").click(); }
    else if (e.altKey && (e.key === "ArrowDown" || e.key === "ArrowUp")) {
      e.preventDefault(); const tabs = $$(".tab"); const i = tabs.findIndex((t) => t.classList.contains("active"));
      const n = tabs[(i + (e.key === "ArrowDown" ? 1 : -1) + tabs.length) % tabs.length]; goTab(n.dataset.tab);
    }
  });
  $("#btn-open-guide").addEventListener("click", () => socket.emit("open_guide_page"));

  /* ---------------- 12.17: panel Resumen ---------------- */
  function optText(sel) { const el = $(sel); return el && el.selectedIndex >= 0 ? el.options[el.selectedIndex].text.split(" — ")[0] : ""; }
  function renderOverview(s) {
    if (!s) return;
    const prov = s.ai_provider || "";
    const keyOk = prov === "ollama" || prov === "local" || !!s[`${prov}_api_key_set`] || (s.env_keys || []).some((k) => k.toLowerCase().startsWith(prov));
    const google = !!s.classroom_refresh_set;
    const vp = { agnes: "agnes", grok: "xai", gemini: "gemini" }[s.video_service], vOk = !vp || !!s[`${vp}_api_key_set`];
    const tiles = [
      { k: "ia", t: "Inteligencia artificial", st: keyOk ? "ok" : "bad", v: keyOk ? (optText("#f-provider") || prov) : "Falta la clave", go: "ia", a: "#f-provider", imp: 1 },
      { k: "video", t: "Películas con IA", st: vOk ? "ok" : "warn", v: (optText("#f-video-service") || "").split(":")[0] + (vOk ? "" : " · falta la clave"), go: "video", a: "#f-video-service" },
      { k: "mic", t: "Micrófono", st: s.mic_enabled ? "ok" : "warn", v: s.mic_enabled ? optText("#f-listen-mode") || "Escuchando" : "En pausa", go: "escucha", a: "#f-mic-enabled", imp: 1 },
      { k: "wake", t: "Palabra de activación", st: s.wake_word_enabled ? "ok" : "off", v: s.wake_word_enabled ? String(s.wake_words || "jarvis").split(",").slice(0, 3).join(", ") + (String(s.wake_words || "").split(",").length > 3 ? "…" : "") : "Apagada", go: "escucha", a: "#f-wake-words" },
      { k: "voz", t: "Voz", st: "ok", v: optText("#f-voice") || s.tts_voice || "—", go: "voz", a: "#f-voice" },
      { k: "google", t: "Cuenta de Google", st: google ? "ok" : "warn", v: google ? "Conectada" : "Sin conectar", go: "cuentas", a: "#btn-cr-connect", imp: 1 },
      { k: "correo", t: "Correo", st: google || s.email_app_password_set ? "ok" : "off", v: google ? "Con tu cuenta de Google" : s.email_app_password_set ? "Contraseña de aplicación" : "Sin configurar", go: "cuentas", a: "#btn-email-google" },
      { k: "tg", t: "Telegram", st: s.telegram_token_set && s.telegram_chat ? "ok" : "off", v: s.telegram_token_set && s.telegram_chat ? "Conectado al celular" : "Sin configurar", go: "cuentas", a: "#f-tg-token" },
      { k: "nube", t: "Copia en tu Drive", st: s.cloud_nightly && s.cloud_pass_set && google ? "ok" : s.cloud_nightly ? "warn" : "off", v: s.cloud_nightly && s.cloud_pass_set && google ? "Cada noche, cifrada" : !google ? "Falta Google" : !s.cloud_pass_set ? "Falta la clave" : "Apagada", go: "datos", a: "#f-cloud-pass", imp: 1 },
      { k: "datos", t: "Datos de estudiantes", st: s.protect_students ? "ok" : "warn", v: s.protect_students ? "Cifrados" : "Sin cifrar", go: "aula", a: "[data-key='protect_students']" },
      { k: "hud", t: "HUD", st: "ok", v: (s.hud_auto_hide ? "Píldora automática · " : "") + (optText("#f-position") || "flotante"), go: "hud", a: "[data-key='hud_auto_hide']" },
    ];
    const grid = $("#ov-grid"); if (!grid) return;
    grid.innerHTML = "";
    tiles.forEach((x) => {
      const b = document.createElement("button"); b.type = "button"; b.className = `tile ${x.st}`; b.dataset.tono = SEC[x.go] || "";
      const ic = $(`.tab[data-tab="${x.go}"] .ti`);
      b.innerHTML = `<svg class="tic" viewBox="0 0 24 24" aria-hidden="true">${ic ? ic.innerHTML : ""}</svg><span class="tdot"></span><small></small><b></b><em>${x.st === "ok" ? "Ver" : "Configurar"} →</em>`;
      b.querySelector("small").textContent = x.t; b.querySelector("b").textContent = x.v;
      b.addEventListener("click", () => goTab(x.go, x.a));
      grid.appendChild(b);
    });
    const imp = tiles.filter((x) => x.imp), good = imp.filter((x) => x.st === "ok").length;
    const score = Math.round(100 * tiles.filter((x) => x.st === "ok").length / tiles.length);
    $("#ov-score").textContent = score + "%";
    $(".ov-core").style.setProperty("--pct", score);
    $("#ov-hello").textContent = `Hola${s.address_name ? ", " + s.address_name : ""}`;
    const todo = imp.filter((x) => x.st !== "ok").map((x) => x.t.toLowerCase());
    $("#ov-summary").textContent = todo.length ? `Lo esencial está ${good} de ${imp.length}. Te falta: ${todo.join(", ")}. Pulsa una tarjeta para ir directo al ajuste.`
      : "Todo lo esencial está listo. Pulsa cualquier tarjeta para cambiarla.";
    const chips = $("#chips"); chips.innerHTML = "";
    tiles.filter((x) => ["ia", "mic", "google", "tg"].includes(x.k)).forEach((x) => {
      const c = document.createElement("button"); c.type = "button"; c.className = `chip ${x.st}`; c.title = `${x.t}: ${x.v}`;
      c.innerHTML = `<i></i>${{ ia: "IA", mic: "Mic", google: "Google", tg: "Telegram" }[x.k]}`;
      c.addEventListener("click", () => goTab(x.go, x.a)); chips.appendChild(c);
    });
  }
  $$("[data-qa]").forEach((b) => b.addEventListener("click", () => {
    const a = b.dataset.qa;
    if (a === "check") { goTab("acerca", "#btn-check"); setTimeout(() => $("#btn-check").click(), 300); }
    else if (a === "update") { goTab("acerca", "#btn-update-check"); setTimeout(() => $("#btn-update-check").click(), 300); }
    else if (a === "guide") socket.emit("open_guide_page");
    else if (a === "backup") goTab("datos");
  }));

  $("#btn-save").addEventListener("click", () => {
    const btn = $("#btn-save");
    if (!meta) { toast("Espera un momento: todavía estoy cargando tus ajustes.", "err"); return; }      // 12.149: guardar antes de cargar los borraba
    btn.disabled = true;
    socket.emit("save_settings", collect(), (res) => {
      btn.disabled = false;
      saved = res.settings;
      if (res.ok) { toast("Ajustes guardados.", "ok"); populate(saved); }
      else { toast(`Algunos ajustes no se guardaron: ${(res.errors || []).join(" · ")}`, "err", 9000); renderKeys(saved); }
      setTimeout(() => { socket.emit("mobile_info", {}, renderMobile); socket.emit("mcp_info", {}, renderMcp); }, 800);
      if (meta && meta.update) { meta.update.repo = saved.update_repo; renderUpdate(meta.update); }
    });
  });

  function closeWindow() {
    if (dirty && !confirm("Hay cambios sin guardar. ¿Cerrar de todos modos?")) return;
    setTheme(saved.theme);
    document.documentElement.dataset.look = saved.look || "stark";
    socket.emit("close_settings");
    setTimeout(() => window.close(), 150);
  }
  $("#btn-close").addEventListener("click", closeWindow);
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeWindow(); });

  let quitArmed2 = 0;
  $("#btn-quit").addEventListener("click", (e) => {
    const btn = e.currentTarget;
    if (Date.now() - quitArmed2 < 4000) { socket.emit("shutdown"); setTimeout(() => { try { window.close(); } catch (x) {} }, 600); return; }
    quitArmed2 = Date.now();
    btn.textContent = "Pulsa otra vez para salir";
    toast("¿Seguro? Pulsa «Salir» otra vez para cerrar Jarvis.", "err", 4000);
    setTimeout(() => { if (Date.now() - quitArmed2 >= 4000) { btn.innerHTML = '<svg class="i"><use href="#i-power"/></svg>Salir'; } }, 4200);
  });

  /* Voz */
  $("#btn-load-voices").addEventListener("click", () => {
    const btn = $("#btn-load-voices");
    btn.disabled = true;
    socket.emit("list_voices", (res) => {
      btn.disabled = false;
      fillVoices(res.voices, $("#f-voice").value);
      toast(res.ok ? `${res.voices.length} voces en español disponibles.` : res.error, res.ok ? "ok" : "err");
    });
  });
  $("#btn-preview").addEventListener("click", () => {
    socket.emit("preview_voice", {
      backend: $("[name=tts_backend]:checked")?.value,
      voice: $("#f-voice").value,
      tts_rate: Number($("#f-rate").value),
      tts_volume: Number($("#f-volume").value),
      tts_pitch: Number($("#f-pitch").value),
      gemini_tts_voice: $("#f-gvoice").value,
      gemini_tts_model: $("#f-gmodel").value,
      gemini_tts_style: $("#f-gstyle").value,
    }, (res) => { if (!res.ok) toast(res.error, "err"); });
  });

  /* Conversación en vivo */
  $("#btn-tg-test") && $("#btn-tg-test").addEventListener("click", () => {
    const btn = $("#btn-tg-test");
    btn.disabled = true;
    renderTelegram("Probando el bot…", true);
    socket.emit("telegram_test", (res) => { btn.disabled = false; renderTelegram(res.msg, res.ok); });
  });
  $("#btn-quake-test") && $("#btn-quake-test").addEventListener("click", () => {
    const st = $("#quake-status"); st.textContent = "Comprobando…"; st.className = "status";
    socket.emit("quake_test", (res) => { st.textContent = res.msg; st.className = "status" + (res.ok ? " ok" : " err"); });
  });
  $("#btn-email-test") && $("#btn-email-test").addEventListener("click", () => {
    const btn = $("#btn-email-test"), st = $("#email-status");
    btn.disabled = true; st.textContent = "Probando la conexión…"; st.className = "status";
    socket.emit("email_test", { address: $("#f-email-addr").value.trim(), password: $("#f-email-pass").value },
      (res) => { btn.disabled = false; st.textContent = res.msg; st.className = "status" + (res.ok ? " ok" : " err"); if (res.ok) $("#f-email-pass").value = ""; });
  });
  $("#btn-weather-test") && $("#btn-weather-test").addEventListener("click", () => {
    const btn = $("#btn-weather-test"), st = $("#weather-status");
    btn.disabled = true;
    st.textContent = "Consultando el clima…"; st.className = "status";
    socket.emit("weather_preview", { city: $("#f-weather-city").value }, (res) => {
      btn.disabled = false;
      st.textContent = res.msg; st.className = "status" + (res.ok ? " ok" : " err");
    });
  });
  $("#btn-live-test").addEventListener("click", () => {
    const btn = $("#btn-live-test");
    btn.disabled = true;
    renderLive("Conectando con Gemini Live…", true);
    socket.emit("live_test", (res) => { btn.disabled = false; renderLive(res.msg, res.ok); });
  });

  /* 12.122: comparar Gemini Live 3.8 y 4 con tu voz */
  function renderLive4(r) {
    const st = $("#live4-status"), list = $("#live4-list");
    if (!r || !st) return;
    $("#btn-live4").disabled = !!r.on; $("#btn-live4-stop").hidden = !r.on;
    st.className = "status" + (r.ok === false ? " err" : "");
    if (r.fase === "grabando") st.textContent = `Frase ${r.i + 1} de ${r.total}. Lee en voz alta: «${r.frase}»`;
    else if (r.msg) st.textContent = r.msg;
    list.textContent = "";
    if (!r.resultados) return;
    const cell = (c) => `${c[0] ? "✓" : "✕"}${c[1] != null ? " " + c[1].toFixed(1) + " s" : ""}${c[2] ? " (" + c[2] + ")" : ""}`;
    r.resultados.filas.forEach((f) => {
      const p = document.createElement("p"); p.className = "status";
      p.textContent = `${f.frase} · 3.8: ${cell(f.estable)} · 4: ${cell(f.nueva)}`; list.appendChild(p);
    });
    const v = r.resultados.recomienda ? "nueva" : "estable";
    if (v === r.version) return;
    const b = document.createElement("button"); b.type = "button"; b.className = "btn"; b.textContent = v === "nueva" ? "Usar la nueva" : "Volver a la estable";
    b.addEventListener("click", () => socket.emit("live4_compare", { action: "usar", version: v }, (x) => { $("#f-live-version").value = v; renderLive4(x); }));
    list.appendChild(b);
  }
  $("#btn-live4").addEventListener("click", () => socket.emit("live4_compare", { action: "empezar" }, renderLive4));
  $("#btn-live4-stop").addEventListener("click", () => socket.emit("live4_compare", { action: "cancelar" }, renderLive4));
  socket.on("live4_compare", renderLive4);

  /* Copias de seguridad */
  const PART_NAMES = { ajustes: "Ajustes", notas: "Notas", aula: "Cursos y asistencia", rutinas: "Rutinas", memoria: "Memoria",
                       perfil: "Lo que sé de ti", habilidades: "Habilidades", diario: "Diario",
                       tareas: "Tareas programadas", aprendizaje: "Costumbres", historial: "Historial",
                       guias: "Habilidades de la comunidad", seguimiento: "Notas de estudiantes", banco: "Banco de preguntas" };
  function bakStatus(text, cls) { const st = $("#backup-status"); st.textContent = text || ""; st.className = "status" + (cls ? " " + cls : ""); }
  function fmtDate(iso) {
    const d = new Date(iso);
    return isNaN(d) ? iso : d.toLocaleString("es-CO", { day: "numeric", month: "short", year: "numeric", hour: "numeric", minute: "2-digit" });
  }
  function renderBackups(res, openName) {
    const box = $("#backup-list");
    box.innerHTML = "";
    const items = (res && res.items) || [];
    if (!items.length) { box.innerHTML = '<p class="note">Aún no hay copias en esta carpeta.</p>'; return; }
    items.forEach((b) => {
      const row = document.createElement("div");
      row.className = "bak-row";
      const kind = { auto: "automática", antes: "antes de restaurar", manual: "" }[b.kind] || "";
      const what = b.parts.map((p) => PART_NAMES[p.part] + (p.count != null && p.part !== "memoria" ? ` (${p.count})` : "")).join(" · ");
      row.innerHTML = '<div class="bak-main"><b></b><span class="bak-tag"></span><small></small></div><button class="btn btn-ghost" type="button">Restaurar…</button>';
      row.querySelector("b").textContent = fmtDate(b.date);
      row.querySelector(".bak-tag").textContent = [kind, b.with_secrets ? "con claves" : "", b.computer ? `de ${b.computer}` : ""].filter(Boolean).join(" · ");
      row.querySelector("small").textContent = `${what} · v${b.version || "?"} · ${b.size_kb} KB`;
      row.querySelector("button").addEventListener("click", () => openRestore(row, b));
      box.append(row);
      if (openName && b.name === openName) openRestore(row, b);
    });
  }
  function openRestore(row, b) {
    $$(".bak-restore").forEach((n) => n.remove());
    const panel = document.createElement("div");
    panel.className = "bak-restore";
    panel.innerHTML = '<p>¿Qué quieres recuperar de esta copia? Lo que elijas <b>reemplaza</b> lo que tienes ahora (antes se guarda una copia de cómo está todo, por si te arrepientes).</p><div class="bak-parts"></div><div class="row wrap"><button class="btn btn-primary" type="button">Restaurar lo elegido</button><button class="btn btn-ghost" type="button">Cancelar</button></div>';
    const parts = panel.querySelector(".bak-parts");
    b.parts.forEach((p) => {
      const l = document.createElement("label");
      l.innerHTML = '<input type="checkbox" checked> <span></span>';
      l.querySelector("input").value = p.part;
      l.querySelector("span").textContent = p.desc + (p.count != null && p.part !== "memoria" ? ` (${p.count})` : "");
      parts.append(l);
    });
    const [go, cancel] = panel.querySelectorAll("button");
    cancel.addEventListener("click", () => panel.remove());
    go.addEventListener("click", () => {
      const sel = [...parts.querySelectorAll("input:checked")].map((i) => i.value);
      if (!sel.length) { toast("Elige al menos una parte.", "err"); return; }
      go.disabled = true;
      bakStatus("Restaurando…");
      socket.emit("backup_restore", { name: b.name, parts: sel }, (res) => {
        go.disabled = false;
        if (!res.ok) { bakStatus(res.error, "err"); toast(res.error, "err", 7000); return; }
        let msg = `Listo: restauré ${res.parts.map((p) => PART_NAMES[p].toLowerCase()).join(", ")}.`;
        if (res.secrets_missing) msg += " La copia no traía claves de API: si te faltan, pégalas en la sección IA.";
        if (res.skipped && res.skipped.length) msg += " Dejé como estaban el micrófono y las carpetas de este equipo.";
        bakStatus(msg, "ok");
        toast("Copia restaurada.", "ok");
        renderBackups(res);
        socket.emit("get_settings", (r) => { meta = r; saved = r.settings; populate(r.settings); renderUpdate(r.update); renderOffline(); });
      });
    });
    row.after(panel);
  }
  function loadBackups() { socket.emit("backup_list", (res) => renderBackups(res)); }
  $("#btn-backup-now").addEventListener("click", () => {
    if (dirty) { toast("Guarda primero los cambios para que entren en la copia.", "err"); return; }
    const btn = $("#btn-backup-now");
    btn.disabled = true;
    socket.emit("backup_create", (res) => {
      btn.disabled = false;
      if (!res.ok) { bakStatus(res.error, "err"); return; }
      bakStatus(`Copia guardada: ${res.summary}.` + (res.with_secrets ? " Incluye tus claves: no la compartas." : ""), "ok");
      renderBackups(res);
    });
  });
  $("#btn-backup-folder").addEventListener("click", () => socket.emit("backup_open_folder"));
  $("#f-backup-file").addEventListener("change", (e) => {
    const f = e.target.files[0];
    e.target.value = "";
    if (!f) return;
    if (f.size > 20 * 1024 * 1024) { toast("Ese archivo es demasiado grande para ser una copia de Jarvis.", "err"); return; }
    const rd = new FileReader();
    rd.onload = () => {
      const b64 = String(rd.result).split(",")[1] || "";
      bakStatus("Revisando el archivo…");
      socket.emit("backup_import", { b64 }, (res) => {
        if (!res.ok) { bakStatus(res.error, "err"); return; }
        bakStatus(`Copia del ${fmtDate(res.info.date)}${res.info.computer ? " (equipo " + res.info.computer + ")" : ""} lista: elige qué restaurar.`, "ok");
        renderBackups(res, res.info.name);
      });
    };
    rd.readAsDataURL(f);
  });

  $("#btn-health").addEventListener("click", () => socket.emit("open_health"));       // 12.8: panel de salud
  /* 12.9: asistente general */
  function renderRules(r) {
    if (!r) return;
    if (r.mode) $("#mode-now").textContent = `Ahora: ${r.label}${r.auto ? " (automático)" : ""}${r.ssid ? " · Wi-Fi: " + r.ssid : ""}.`;
    const box = $("#rules-list"); box.innerHTML = "";
    if (r.ok === false && r.error) toast(r.error, "err", 6000);
    (r.items || []).forEach((txt, i) => {
      const row = document.createElement("div"); row.className = "bak-row";
      row.innerHTML = '<div class="bak-main"><b></b></div><button class="btn btn-ghost" type="button">Borrar</button>';
      row.querySelector("b").textContent = `${i + 1}. ${txt}`;
      row.querySelector("button").addEventListener("click", () => socket.emit("assistant_rules", { action: "borrar", n: String(i + 1) }, renderRules));
      box.append(row);
    });
    if (!(r.items || []).length) box.innerHTML = '<p class="note">Sin disparadores todavía.</p>';
  }
  socket.emit("assistant_rules", {}, renderRules);
  socket.on("assistant_mode", (m) => { if (m && m.label) $("#mode-now").textContent = `Ahora: ${m.label}${m.auto ? " (automático)" : ""}${m.ssid ? " · Wi-Fi: " + m.ssid : ""}.`; });
  $("#btn-rule-add").addEventListener("click", () => {
    const v = $("#rule-text").value.trim(); if (!v) return;
    socket.emit("assistant_rules", { action: "crear", texto: v }, (r) => { renderRules(r); if (r.ok) $("#rule-text").value = ""; });
  });
  $("#btn-ha-test").addEventListener("click", () => {
    if (dirty) { toast("Guarda primero la dirección y el token.", "err"); return; }
    $("#ha-status").textContent = "Probando…";
    socket.emit("ha_test", {}, (r) => { $("#ha-status").textContent = r.ok ? `Conectado: ${r.n} aparatos (${(r.ejemplos || []).join(", ")}).` : r.error; $("#ha-status").className = "status" + (r.ok ? " ok" : " err"); });
  });
  socket.emit("daily_info", {}, (d) => {
    if (!d) return;
    const money = (v) => "$" + Math.round(v).toLocaleString("es-CO");
    const parts = [`<b>Gastos del mes:</b> ${money(d.gastos_mes)} en ${d.n} gasto${d.n === 1 ? "" : "s"}` + (Object.keys(d.por_categoria).length ? " (" + Object.entries(d.por_categoria).map(([k, v]) => `${k} ${money(v)}`).join(", ") + ")" : "")];
    parts.push("<b>Pagos:</b> " + (d.pagos.length ? d.pagos.map((p) => `${p.nombre} el ${p.dia}` + (p.monto ? ` (${money(p.monto)})` : "")).join(" · ") : "ninguno"));
    const L = Object.entries(d.listas);
    parts.push("<b>Listas:</b> " + (L.length ? L.map(([k, v]) => `${k} (${v.length})`).join(" · ") : "ninguna"));
    const box = $("#daily-info"); box.innerHTML = "";
    parts.forEach((h) => { const p = document.createElement("p"); p.innerHTML = h.replace(/<(?!\/?b>)/g, "&lt;"); box.append(p); });
  });
  /* 12.8: copia cifrada cada noche en tu Drive */
  function fmtAgo(iso) { return iso ? fmtDate(iso) : "nunca"; }
  function renderCloud(r) {
    const st = $("#cloud-status");
    if (!st || !r) return;
    if (r.ok === false && r.error) { st.textContent = r.error; st.className = "status err"; return; }
    st.textContent = (r.lista ? `Activa: cada noche desde las ${r.hora}:00. Última copia cifrada: ${fmtAgo(r.ultima)}.` : `Sin copia en la nube: ${r.falta}.`)
      + (r.error ? ` Último fallo: ${r.error}` : "") + (r.msg ? " " + r.msg : "");
    st.className = "status" + (r.lista && r.ultima ? " ok" : r.lista ? "" : " err");
  }
  function renderCloudList(r) {
    const box = $("#cloud-list");
    box.innerHTML = "";
    const items = (r && r.items) || [];
    if (!items.length) { box.innerHTML = '<p class="note">No hay copias en tu Drive todavía.</p>'; return; }
    items.slice(0, 10).forEach((it) => {
      const row = document.createElement("div");
      row.className = "bak-row";
      row.innerHTML = '<div class="bak-main"><b></b><span class="bak-tag"></span><small></small></div><input class="inp" type="password" placeholder="Clave (si es de otro equipo)" style="max-width:190px"><button class="btn btn-ghost" type="button">Traer</button>';
      row.querySelector("b").textContent = fmtDate(it.fecha);
      row.querySelector(".bak-tag").textContent = it.cifrada ? "cifrada" : "sin cifrar";
      row.querySelector("small").textContent = `${it.nombre} · ${it.kb} KB`;
      const inp = row.querySelector("input"); if (!it.cifrada) inp.hidden = true;
      const b = row.querySelector("button");
      b.addEventListener("click", () => {
        b.disabled = true; bakStatus("Trayendo la copia de tu Drive…");
        socket.emit("cloud_backup", { action: "traer", id: it.id, clave: inp.value }, (res) => {
          b.disabled = false;
          if (!res.ok) { bakStatus(res.error, "err"); toast(res.error, "err", 7000); return; }
          bakStatus("Copia traída de tu Drive: elige qué restaurar (nada se reemplazó todavía)." + (res.clave_datos === "puse" ? " Ya puse la clave de las notas que venía en la copia." : res.clave_datos === "distinta" ? " Ojo: sus notas usan otra clave de recuperación." : ""), "ok");
          renderBackups(res, res.name);
          $("#backup-list").scrollIntoView({ behavior: "smooth", block: "center" });
        });
      });
      box.append(row);
    });
  }
  socket.emit("cloud_backup", {}, renderCloud);
  $("#btn-cloud-now").addEventListener("click", () => {
    if (dirty) { toast("Guarda primero los cambios (la clave de las copias).", "err"); return; }
    const b = $("#btn-cloud-now"); b.disabled = true; $("#cloud-status").textContent = "Subiendo la copia cifrada…";
    socket.emit("cloud_backup", { action: "ahora" }, (r) => { b.disabled = false; renderCloud(r); if (r.ok !== false) toast("Copia cifrada en tu Drive.", "ok"); });
  });
  $("#btn-cloud-list").addEventListener("click", () => {
    $("#cloud-list").innerHTML = '<p class="note">Buscando en tu Drive…</p>';
    socket.emit("cloud_backup", { action: "listar" }, (r) => { if (r.ok === false) { $("#cloud-list").innerHTML = ""; renderCloud(r); return; } renderCloud(r); renderCloudList(r); });
  });

  /* Actualizaciones */
  $("#btn-update-check").addEventListener("click", () => {
    if (dirty && $("#f-update-repo").value !== (saved.update_repo || "")) { toast("Guarda primero el repositorio.", "err"); return; }
    const btn = $("#btn-update-check");
    btn.disabled = true;
    $("#update-status").textContent = "Consultando GitHub…";
    socket.emit("update_check", (res) => {
      btn.disabled = false;
      renderUpdate(res.status, res.ok ? null : res.error, res.ok ? undefined : false);
    });
  });
  $("#btn-update-apply").addEventListener("click", () => {
    if (!confirm("Jarvis descargará la versión nueva, guardará una copia de seguridad y se reiniciará. ¿Seguir?")) return;
    $("#btn-update-apply").disabled = true;
    $("#btn-update-check").disabled = true;
    socket.emit("update_apply", (res) => { if (!res.ok) { toast(res.error, "err"); $("#btn-update-apply").disabled = false; $("#btn-update-check").disabled = false; } });
  });
  $("#btn-update-rollback").addEventListener("click", () => {
    if (!confirm("Se restaurarán los archivos de antes de la última actualización y Jarvis se reiniciará. ¿Seguir?")) return;
    socket.emit("update_rollback", (res) => {
      if (res.ok) { toast(`Volviendo a la versión ${res.version}. Jarvis se reinicia…`, "ok", 6000); }
      else toast(res.error, "err", 7000);
    });
  });
  socket.on("update_progress", (p) => {
    const bar = $("#update-bar"), st = $("#update-status");
    st.textContent = p.step;
    st.className = "status" + (p.ok === false ? " err" : p.done ? " ok" : "");
    bar.hidden = p.done || p.pct == null;
    if (p.pct != null) bar.firstElementChild.style.width = `${p.pct}%`;
    if (p.done) { $("#btn-update-check").disabled = false; $("#btn-update-apply").disabled = false; }
    if (p.done && p.ok !== false && /Reiniciando/.test(p.step)) toast(p.step, "ok", 8000);
  });

  /* Micrófono */
  function loadMics(selected) {
    socket.emit("list_mics", (res) => {
      const sel = $("#f-mic");
      const keep = selected ?? Number(sel.value);
      sel.innerHTML = "";
      sel.add(new Option("Predeterminado del sistema", "-1"));
      (res.devices || []).forEach((d) => sel.add(new Option(d.name, d.index)));
      ensureOption(sel, keep, `Dispositivo #${keep} (no encontrado)`);
      sel.value = String(keep);
    });
  }
  $("#btn-load-mics").addEventListener("click", () => loadMics());

  /* IA */
  function loadModels(explicit) {
    const provider = $("#f-provider").value || "ollama";
    const block = $(`[data-provider="${provider}"]`);
    const status = $("#ai-status");
    status.className = "status";
    status.textContent = explicit ? "Probando una respuesta real…" : "Conectando…";
    const payload = { ai_provider: provider, test: !!explicit };
    if (block) $$("[data-key], [data-mirror]", block).forEach((f) => { payload[f.dataset.key || f.dataset.mirror] = f.value; });
    socket.emit("list_models", payload, (res) => {
      if (($("#f-provider").value || "ollama") !== provider) return;   // cambió mientras tanto
      const dl = $("#models-list");
      dl.innerHTML = "";
      (res.models || []).forEach((m) => dl.appendChild(new Option(m, m)));
      const input = block && $("[data-model]", block);
      if (!res.ok) {
        status.className = "status err";
        status.textContent = `✕ ${res.error}`;
        if (explicit) toast("No se pudo conectar con la IA.", "err");
        return;
      }
      const pick = res.suggest || (input && !input.value ? res.recommended : "");
      if (input && pick && input.value !== pick) { input.value = pick; setDirty(true); }
      const n = (res.models || []).length;
      const lista = n ? `${n} modelo(s) en tu cuenta` : "sin lista de modelos";
      if (explicit) {
        const ok = res.test_ok || !!res.suggest;
        status.className = "status " + (ok ? "ok" : "err");
        status.textContent = `${ok ? "✓" : "✕"} ${lista}; ${res.test_msg || ""}`
          + (ok && (pick || dirty) ? " ⚠ Pulsa «Guardar» para que Jarvis la use: probar no guarda." : "");
        toast(ok ? "La IA responde correctamente." : "La IA no responde: mira el motivo.", ok ? "ok" : "err");
        if (ok && !dirty) socket.emit("get_settings", (r) => { if (r && r.offline_info) { meta.offline_info = r.offline_info; renderAiNow(r.offline_info.ahora); } });   // 12.45
      } else {
        status.className = "status ok";
        status.textContent = `✓ Conectado · ${lista}. Pulsa «Probar» para comprobar que responde.`;
      }
    });
  }
  $("#btn-test-ai").addEventListener("click", () => loadModels(true));
  $$("[data-clear]").forEach((b) => b.addEventListener("click", () => {
    const k = b.dataset.clear;
    clears.add(k);
    const f = $(`[data-key="${k}"]`);
    [f, ...$$(`[data-mirror="${k}"]`)].forEach((x) => { x.value = ""; x.placeholder = "La clave se borrará al guardar"; });
    setDirty(true); renderKeys(saved);
  }));
  /* 12.149: probar una clave sin guardarla ni cambiar de IA */
  $$("[data-ktest]").forEach((b) => b.addEventListener("click", () => {
    const pid = b.dataset.ktest, msg = $$(`[data-kmsg="${pid}"]`), botones = $$(`[data-ktest="${pid}"]`);
    const di = (t, c) => msg.forEach((m) => { m.textContent = t; m.className = "status" + (c ? " " + c : ""); });
    const clave = $(`#f-${pid}-key`).value.trim();
    if (!clave && (!saved[`${pid}_api_key_set`] || clears.has(`${pid}_api_key`))) { di("Primero pega la clave.", "err"); return; }
    botones.forEach((x) => { x.disabled = true; }); di("Probando con una pregunta corta…");
    const modelo = $(`#f-${pid}-model`);
    socket.emit("list_models", { ai_provider: pid, test: true, [`${pid}_api_key`]: clave, [`${pid}_model`]: modelo ? modelo.value : "" }, (r) => {
      botones.forEach((x) => { x.disabled = false; });
      const ok = r.ok && (r.test_ok || !!r.suggest);
      di(ok ? "✓ La clave funciona." + (clave ? " Pulsa «Guardar» para que Jarvis la use." : "") : `✕ ${r.error || r.test_msg || "No respondió."}`, ok ? "ok" : "err");
    });
  }));
  $$("[data-go]").forEach((b) => b.addEventListener("click", () => goTab(b.dataset.go, b.dataset.goto)));
  $$("[data-vopen]").forEach((b) => b.addEventListener("click", () => {
    const u = { flow: $("#f-flow-project").value.trim() || "https://flow.google.com/", meta: "https://www.meta.ai/", qwen: "https://chat.qwen.ai/" }[b.dataset.vopen];
    socket.emit("open_url", { url: u });
  }));
  /* 12.149: en las secciones largas, un índice para saltar a cada grupo */
  $$(".pane").forEach((p) => {
    const gs = [...p.querySelectorAll(":scope > .sgroup[id]")];
    if (gs.length < 4) return;
    const nav = document.createElement("div"); nav.className = "pidx";
    gs.forEach((g) => { const c = document.createElement("button"); c.type = "button"; c.textContent = $(".group", g).textContent; c.addEventListener("click", () => g.scrollIntoView({ behavior: "smooth", block: "start" })); nav.appendChild(c); });
    $(".pane-head", p).after(nav);
    /* 12.151: el índice acompaña al bajar y marca el grupo que se está viendo */
    let espera = 0;
    const marca = () => { espera = 0; if (!p.classList.contains("active") || form.classList.contains("searching")) return;
      const y = form.getBoundingClientRect().top + nav.offsetHeight + 60, fin = form.scrollTop + form.clientHeight >= form.scrollHeight - 4;
      let k = 0; gs.forEach((g, i) => { if (g.getBoundingClientRect().top <= y) k = i; });
      if (fin && form.scrollTop > 0) k = gs.length - 1;
      [...nav.children].forEach((c, i) => c.classList.toggle("on", i === k)); };
    form.addEventListener("scroll", () => { if (!espera) espera = requestAnimationFrame(marca); }, { passive: true }); marca();
  });
  $$("[data-open]").forEach((a) => a.addEventListener("click", (e) => {
    e.preventDefault();
    socket.emit("open_url", { url: a.dataset.open });
  }));
  /* Calendario */
  $("#btn-cal-test").addEventListener("click", () => {
    const st = $("#cal-status");
    st.className = "status";
    st.textContent = "Leyendo el calendario…";
    socket.emit("calendar_test", { calendar_urls: $("#f-cal").value }, (r) => {
      if (!r || !r.ok) {
        st.className = "status err";
        st.textContent = "✕ " + ((r && (r.error || (r.errors || []).join(" · "))) || "No se pudo leer.");
        return;
      }
      st.className = "status ok";
      st.textContent = `✓ ${r.count} eventos en el próximo mes · hoy: ${r.today}` +
        (r.next ? ` · lo próximo: ${r.next}` : "") +
        ((r.errors || []).length ? ` · avisos: ${r.errors.join(" · ")}` : "") +
        ($("#f-cal").value.trim() ? " · Pulsa «Guardar cambios»." : "");
    });
  });

  /* Prueba completa */
  let checkReport = "";
  function renderCheck(res) {
    const ul = $("#check-list");
    ul.innerHTML = "";
    if (!res || !res.items) return;
    let group = "";
    const marks = { ok: "✓", aviso: "!", fallo: "✗", info: "•" };
    res.items.forEach((it) => {
      if (it.grupo !== group) {
        group = it.grupo;
        const h = document.createElement("li"); h.className = "chk-group"; h.textContent = group; ul.appendChild(h);
      }
      const li = document.createElement("li");
      li.className = "chk-" + it.estado;
      const m = document.createElement("b"); m.textContent = marks[it.estado] || "•";
      const t = document.createElement("span"); t.textContent = it.texto;
      li.append(m, t);
      if (it.arreglo && /^ms-settings:/.test(it.arreglo)) {
        const b = document.createElement("button");
        b.type = "button"; b.className = "text-btn"; b.textContent = "Arreglar";
        b.addEventListener("click", () => socket.emit("open_fix", { url: it.arreglo }));
        li.appendChild(b);
      } else if (it.arreglo && it.arreglo.startsWith("ajustes:")) {
        const b = document.createElement("button");
        b.type = "button"; b.className = "text-btn"; b.textContent = "Ir al ajuste";
        const key = it.arreglo.split(":")[1];
        const tab = { integraciones: "conectores", google: "cuentas" }[key] || key;                // 12.17: secciones nuevas
        b.addEventListener("click", () => goTab(tab));
        li.appendChild(b);
      } else if (it.arreglo && it.arreglo.startsWith("conectar:")) {         // 12.30: el asistente paso a paso
        const b = document.createElement("button");
        b.type = "button"; b.className = "text-btn"; b.textContent = "Conectar paso a paso";
        b.addEventListener("click", () => socket.emit("open_connect", { k: it.arreglo.split(":")[1] }));
        li.appendChild(b);
      } else if (it.arreglo === "actualizar") {
        const b = document.createElement("button");
        b.type = "button"; b.className = "text-btn"; b.textContent = "Buscar actualización";
        b.addEventListener("click", () => $("#btn-update-check").click());
        li.appendChild(b);
      }
      ul.appendChild(li);
    });
    const bad = res.items.filter((i) => i.estado === "fallo").length, warn = res.items.filter((i) => i.estado === "aviso").length;
    const st = $("#check-status");
    st.className = "status " + (bad ? "err" : "ok");
    st.textContent = (bad || warn ? `${bad} problema${bad === 1 ? "" : "s"} y ${warn} aviso${warn === 1 ? "" : "s"}` : "Todo en orden") + (res.at ? ` · ${res.at}` : "");
    checkReport = res.report || "";
    $("#btn-check-copy").hidden = !checkReport;
  }
  $("#btn-welcome").addEventListener("click", () => socket.emit("open_welcome"));
  $("#btn-check").addEventListener("click", () => {
    const btn = $("#btn-check");
    btn.disabled = true;
    $("#check-status").className = "status";
    $("#check-status").textContent = "Comprobando… (tarda unos segundos)";
    socket.emit("system_check", {}, (res) => { btn.disabled = false; renderCheck(res); });
  });
  $("#btn-check-copy").addEventListener("click", () => {
    navigator.clipboard.writeText(checkReport).then(() => toast("Informe copiado.", "ok"), () => toast("No pude copiarlo.", "err"));
  });
  socket.on("system_check", (res) => { if (res && res.items) renderCheck(Object.assign({ report: checkReport }, res)); });

  // 8.0: registro de errores e informe para enviar
  function renderErrors(r) {
    const ul = $("#err-list");
    ul.innerHTML = "";
    const items = (r && r.items) || [];
    if (!items.length) { ul.innerHTML = '<li class="empty">Sin errores registrados. 🎉</li>'; return; }
    items.forEach((e) => {
      const li = document.createElement("li");
      const m = document.createElement("span"); m.className = "chk-mark " + (e.nivel === "error" ? "fallo" : "aviso");
      m.textContent = e.nivel === "error" ? "✕" : "!";
      const t = document.createElement("span");
      t.textContent = `${e.t.replace("T", " ")} · ${e.origen}: ${e.error}` + (e.orden ? ` — orden «${e.orden}»` : "");
      li.append(m, t); ul.appendChild(li);
    });
  }
  $("#btn-report").addEventListener("click", () => {
    const st = $("#report-status"); st.className = "status"; st.textContent = "Preparando el informe (hace la prueba completa)…";
    socket.emit("report_make", {}, (r) => {
      navigator.clipboard.writeText(r.text).then(() => {}, () => {});
      st.className = "status ok";
      st.textContent = "Informe copiado al portapapeles" + (r.path ? ` y guardado en ${r.path}` : "") + ". No lleva tus claves: pégalo o envíalo a quien te ayuda.";
    });
  });
  $("#btn-err-clear").addEventListener("click", () => { if (confirm("¿Borrar el registro de errores?")) socket.emit("errors_info", { clear: true }, renderErrors); });
  socket.on("connect", () => socket.emit("errors_info", {}, renderErrors));
  /* 12.19: la IA de tu equipo para cuando no hay internet, escogida de las que ya descargaste */
  function fillLocalAIs(c) {
    const sel = $("#f-offline-model");
    if (!sel || !c || !c.items) return;
    const keep = sel.value;
    sel.innerHTML = "";
    sel.add(new Option("Automático (la mejor para cada trabajo)", ""));
    const loc = c.items.filter((i) => i.tipo !== "nube");
    loc.forEach((i) => sel.add(new Option(`${i.nombre} — ${i.tipo === "integrada" ? "IA integrada" : "Ollama"}${i.gb ? ` · ${i.gb} GB` : ""}`, i.id)));
    if (!loc.length) sel.add(new Option("(aún no hay ninguna descargada)", "__none", false, false));
    if (sel.options[sel.options.length - 1].value === "__none") sel.options[sel.options.length - 1].disabled = true;
    ensureOption(sel, keep, keep);
    sel.value = keep;
  }
  socket.on("connect", () => socket.emit("ai_choices", {}, fillLocalAIs));
  /* 12.19.1: comprobar que la IA local responde (prueba la escogida en la lista, aunque no la hayas guardado) */
  $("#btn-ai-check").addEventListener("click", () => {
    const b = $("#btn-ai-check"), st = $("#ai-check-status");
    b.disabled = true; $("#ai-check-list").innerHTML = "";
    const v = $("#f-offline-model").value;
    b.dataset.wait = "1"; st.style.color = ""; st.textContent = "Comprobando…";
    socket.emit("ai_check", { id: v && v !== "__none" ? v : "" }, (r) => { if (b.dataset.wait && r && r.msg) st.textContent = r.msg; });
  });
  socket.on("ai_check", (r) => {
    $("#btn-ai-check").disabled = false; delete $("#btn-ai-check").dataset.wait;
    const st = $("#ai-check-status"), ul = $("#ai-check-list");
    st.textContent = (r.ok ? "✓ " : "✕ ") + r.msg;
    st.style.color = r.ok ? "var(--ok)" : "var(--err)";
    ul.innerHTML = "";
    (r.pasos || []).forEach((p) => { const li = document.createElement("li"); li.textContent = (p.ok ? "✓ " : "✕ ") + p.texto; li.style.color = p.ok ? "" : "var(--err)"; ul.append(li); });
  });
  socket.on("rutinas_updated", (list) => renderRoutines(list));

  /* Rutinas */
  let rts = [], rtSel = null;
  function renderRoutines(list) {
    rts = list || rts;
    const ul = $("#rt-list");
    ul.innerHTML = "";
    if (!rts.length) ul.innerHTML = '<li class="empty">No hay rutinas. Crea una o recupera las de ejemplo.</li>';
    rts.forEach((r) => {
      const li = document.createElement("li");
      li.className = r.nombre === rtSel ? "sel" : "";
      const body = document.createElement("div");
      body.className = "r-body";
      const n = document.createElement("span"); n.className = "r-name"; n.textContent = r.nombre;
      const m = document.createElement("span"); m.className = "r-meta";
      m.textContent = `«${r.frases.slice(0, 3).join("», «")}» · ${r.pasos.length} pasos` + (r.cuando ? ` · ⏰ ${r.cuando}` : "");
      body.append(n, m);
      const play = document.createElement("button");
      play.type = "button"; play.className = "r-play"; play.title = "Ejecutar ahora";
      play.innerHTML = '<svg class="i"><use href="#i-play"/></svg>';
      play.addEventListener("click", (e) => { e.stopPropagation(); runRoutine(r.nombre); });
      li.append(body, play);
      li.addEventListener("click", () => editRoutine(r.nombre));
      ul.appendChild(li);
    });
  }
  function editRoutine(nombre) {
    rtSel = nombre;
    const r = rts.find((x) => x.nombre === nombre) || { nombre: "", frases: [], pasos: [], cuando: "" };
    $("#rt-editor").hidden = false;
    $("#rt-name").value = r.nombre;
    $("#rt-phrases").value = r.frases.filter((f) => f !== r.nombre).join(", ");
    $("#rt-steps").value = r.pasos.join("\n");
    $("#rt-when").value = r.cuando || "";
    $("#rt-del").hidden = !nombre;
    $("#rt-run").hidden = !nombre;
    $("#rt-status").textContent = "";
    renderRoutines();
    if (!nombre) $("#rt-name").focus();
  }
  function runRoutine(nombre) {
    socket.emit("rutinas_run", { nombre }, (r) => {
      toast(r && r.ok ? `Ejecutando «${nombre}»…` : (r && r.error) || "No se pudo.", r && r.ok ? "ok" : "err");
    });
  }
  $("#rt-new").addEventListener("click", () => editRoutine(""));
  $("#rt-defaults").addEventListener("click", () => socket.emit("rutinas_defaults", {}, (r) => { renderRoutines(r.rutinas); toast("Rutinas de ejemplo recuperadas.", "ok"); }));
  $("#rt-save").addEventListener("click", () => {
    const nombre = $("#rt-name").value.trim();
    socket.emit("rutinas_save", { nombre, frases: $("#rt-phrases").value, pasos: $("#rt-steps").value, cuando: $("#rt-when").value, old: rtSel || null }, (r) => {
      const st = $("#rt-status");
      if (!r || r.ok === false) { st.className = "status err"; st.textContent = (r && r.error) || "No se pudo guardar."; return; }
      rtSel = nombre;
      renderRoutines(r.rutinas);
      editRoutine(nombre);
      st.className = "status ok";
      const saved = (r.rutinas || []).find((x) => x.nombre === nombre);
      st.textContent = `Guardada. Di «Jarvis, ${nombre.toLowerCase()}» para lanzarla` + (saved && saved.cuando ? `; además se lanzará sola (${saved.cuando}).` : ".");
    });
  });
  $("#rt-run").addEventListener("click", () => { if (rtSel) runRoutine(rtSel); });
  $("#rt-del").addEventListener("click", (e) => {
    const b = e.currentTarget;
    if (!b.classList.contains("armed")) {
      b.classList.add("armed"); b.textContent = "¿Seguro? Pulsa otra vez";
      setTimeout(() => { b.classList.remove("armed"); b.textContent = "Eliminar"; }, 3500);
      return;
    }
    socket.emit("rutinas_delete", { nombre: rtSel }, (r) => { rtSel = null; $("#rt-editor").hidden = true; renderRoutines(r.rutinas); });
  });
  socket.on("connect", () => socket.emit("rutinas_get", {}, (r) => renderRoutines(r && r.rutinas)));

  /* Memoria: notas y pendientes */
  function renderProfile(list) {
    const ul = $("#profile-list");
    if (!ul) return;
    ul.innerHTML = "";
    if (!list || !list.length) {
      ul.innerHTML = '<li class="empty">Aún no ha aprendido nada. Cuéntale algo tuyo: «trabajo en el colegio San José».</li>';
      return;
    }
    list.forEach((f) => {
      const li = document.createElement("li");
      const body = document.createElement("div"); body.className = "n-body";
      const q = document.createElement("span"); q.className = "n-que"; q.textContent = f.texto;
      q.style.cursor = "text"; q.title = "Toca para corregir";
      q.addEventListener("click", () => {
        const nuevo = prompt("Corrige el dato:", f.texto);
        if (nuevo && nuevo.trim() && nuevo.trim() !== f.texto) socket.emit("profile_edit", { id: f.id, texto: nuevo.trim() }, (r) => renderProfile(r.facts));
      });
      body.appendChild(q);
      const del = document.createElement("button");
      del.type = "button"; del.className = "n-del"; del.title = "Olvidar";
      del.innerHTML = '<svg class="i"><use href="#i-trash"/></svg>';
      del.addEventListener("click", () => socket.emit("delete_fact", { id: f.id }, (r) => renderProfile(r.facts)));
      li.append(body, del);
      ul.appendChild(li);
    });
  }
  $("#btn-profile-clear") && $("#btn-profile-clear").addEventListener("click", () => {
    if (confirm("¿Borrar todo lo que Jarvis ha aprendido de ti?")) socket.emit("clear_profile", {}, (r) => renderProfile(r.facts));
  });
  socket.on("profile_updated", renderProfile);
  $("#btn-profile-add").addEventListener("click", () => {
    const t = $("#profile-new").value.trim();
    if (t) socket.emit("profile_edit", { texto: t }, (r) => { renderProfile(r.facts); $("#profile-new").value = ""; });
  });
  /* 7.8: historial, costumbres y Classroom */
  function histSearch() {
    const q = $("#hist-q").value.trim();
    if (!q) return;
    socket.emit("history_search", { q }, (r) => {
      const ul = $("#hist-results"); ul.innerHTML = "";
      if (!r.items.length) { ul.innerHTML = "<li><b>·</b><span>No encontré nada.</span></li>"; return; }
      r.items.forEach((it) => {
        const li = document.createElement("li");
        const b = document.createElement("b"); b.textContent = it.r === "u" ? "Tú" : "J";
        const s = document.createElement("span"); s.textContent = `${it.cuando}: ${it.x}`;
        const del = document.createElement("button"); del.type = "button"; del.className = "text-btn"; del.textContent = "Borrar";
        del.addEventListener("click", () => socket.emit("history_delete", { ts: it.ts, x: it.x }, () => li.remove()));
        li.append(b, s, del); ul.appendChild(li);
      });
    });
  }
  $("#btn-hist-search").addEventListener("click", histSearch);
  $("#hist-q").addEventListener("keydown", (e) => { if (e.key === "Enter") histSearch(); });
  function renderHabits(r) {
    if (r) $("#habits-status").textContent = `Me he fijado en ${r.acciones} órdenes; guardaste ${r.hechas} propuestas y rechazaste ${r.rechazadas}. Banco: ${r.banco} preguntas. Notas de estudiantes: ${r.seguimiento}.`;
  }
  $("#btn-habits-unreject").addEventListener("click", () => socket.emit("habits_info", { unreject: true }, (r) => { renderHabits(r); toast("Listo: puede volver a proponértelo.", "ok"); }));
  $("#btn-habits-forget").addEventListener("click", () => { if (confirm("¿Olvidar todas tus costumbres?")) socket.emit("habits_info", { forget: true }, renderHabits); });
  socket.on("connect", () => socket.emit("habits_info", {}, renderHabits));
  function renderCr(r) {
    const st = $("#cr-status");
    if (!r.connected) { st.className = "status"; st.textContent = "No conectado."; return; }
    st.className = "status " + (r.error ? "err" : "ok");
    st.textContent = r.error ? r.error : `Conectado · ${r.courses.length} clase(s): ${r.courses.slice(0, 6).join(", ")}`;
  }
  $("#btn-cr-connect").addEventListener("click", () => { $("#cr-status").textContent = "Se abrió Google en tu navegador: autoriza a Jarvis…"; socket.emit("classroom_connect", {}); });
  $("#btn-cr-disconnect").addEventListener("click", () => socket.emit("classroom_disconnect", {}, renderCr));
  socket.on("classroom_done", (d) => {
    toast(d.msg, "info", 6000); socket.emit("classroom_status", {}, renderCr);
    const g = $("#email-google-status"); if (g) { g.textContent = d.msg; g.className = "status" + (/Gmail \(/.test(d.msg) ? " ok" : ""); }
  });
  $("#btn-email-google").addEventListener("click", () => {
    const g = $("#email-google-status");
    g.className = "status";
    g.textContent = "Se abrió Google en tu navegador: elige tu cuenta y autoriza a Jarvis… (si dice que falta el ID de cliente, configúralo en Cuentas y mensajes › Cuenta de Google)";
    socket.emit("classroom_connect", {});
  });
  socket.on("connect", () => socket.emit("classroom_status", {}, renderCr));

  // 12.161: más cuentas de Google y con quién hablas
  function cuentas161(r) {
    if (!r) return; const l = $("#g161-l"), st = $("#g161-s"); l.replaceChildren(); if (r.msg) { st.textContent = r.msg; st.className = "status " + (r.ok ? "ok" : "err"); }
    r.cuentas.forEach((c) => {
      const f = document.createElement("div"), t = document.createElement("div"), b = document.createElement("label"), p = document.createElement("p"); f.className = "field"; t.className = "ft"; b.textContent = c.nombre || c.dir || "Cuenta de Google";
      p.textContent = [c.nombre ? c.dir : "", c.principal ? "principal" : "", c.google ? "con Google" : "contraseña de aplicación", c.falla ? "no respondió la última vez" : ""].filter(Boolean).join(", "); t.append(b, p); f.append(t);
      if (!c.principal) { const q = document.createElement("div"); q.className = "row-btns"; [["Usar como principal", () => ({ a: "usa" })], ["Nombre", () => { const n = prompt("¿Cómo le decimos a esta cuenta?", c.nombre); return n === null ? null : { a: "nombra", nombre: n }; }], ["Quitar", () => confirm(`¿Quitar ${c.nombre || c.dir} de Jarvis?`) ? { a: "quita" } : null]].forEach(([x, g]) => { const z = document.createElement("button"); z.type = "button"; z.className = "btn btn-ghost"; z.textContent = x; z.addEventListener("click", () => { const d = g(); if (d) socket.emit("cuentas161", Object.assign(d, { id: c.id }), cuentas161); }); q.append(z); }); f.append(q); }
      l.append(f);
    });
    $("#g161-g").disabled = !r.puede || r.cuentas.length >= r.max; $("#g161-g").title = r.puede ? "" : "Primero conecta la principal con tu ID de cliente"; $("#g161-c").disabled = r.cuentas.length >= r.max;
  }
  $("#g161-g").addEventListener("click", () => socket.emit("cuentas161", { a: "google" }, cuentas161));
  $("#g161-c").addEventListener("click", () => { $("#g161-s").textContent = "Probando la cuenta…"; $("#g161-s").className = "status"; socket.emit("cuentas161", { a: "clave", dir: $("#g161-d").value, pw: $("#g161-p").value }, (r) => { if (r && r.ok) $("#g161-d").value = ""; $("#g161-p").value = ""; cuentas161(r); }); });
  socket.on("cuentas161_cambio", (d) => socket.emit("cuentas161", {}, (r) => cuentas161(Object.assign(r, d && d.msg ? { msg: d.msg } : {}))));
  function quien161(r) {
    if (!r) return; const l = $("#p161"); l.replaceChildren();
    r.todas.forEach((q) => { const b = document.createElement("button"), n = document.createElement("b"), c = document.createElement("small"); b.type = "button"; b.dataset.theme = q.tema; b.className = "p161" + (q.k === r.ahora ? " on" : ""); b.setAttribute("aria-pressed", q.k === r.ahora); n.textContent = q.nombre; c.textContent = q.como; b.append(n, c); b.addEventListener("click", () => socket.emit("caracter161", { k: q.k }, quien161)); l.append(b); });
  }
  socket.on("connect", () => { socket.emit("cuentas161", {}, cuentas161); socket.emit("caracter161", {}, quien161); });
  /* lo que cambió por fuera (por voz, otra cuenta, otra personalidad) se refleja aquí: así «Guardar» no devuelve lo anterior */
  socket.on("settings_updated", (s) => {
    socket.emit("caracter161", {}, quien161); if (!s || !meta || !saved) return;
    fields().forEach((f) => { const k = f.dataset.key; if (!(k in s) || f.hasAttribute("data-secret") || typeof s[k] === "object" || s[k] === saved[k]) return; if (f.type === "radio") f.checked = f.value === String(s[k]); else if (f.type === "checkbox") f.checked = !!s[k]; else f.value = s[k]; });
    if (s.theme !== saved.theme) setTheme(s.theme); saved = Object.assign({}, saved, s);
  });

  // 9.5: tu estilo al escribir
  function renderStyle(r) {
    const st = $("#sty-status");
    st.className = "status" + (r && r.perfil ? " ok" : "");
    st.textContent = r && r.perfil ? "Así escribes: " + r.perfil : `Aún aprendiendo: ${(r && r.n) || 0} de 3 textos tuyos.`;
  }
  $("#btn-sty-forget").addEventListener("click", () => { if (confirm("¿Olvidar tu estilo de escritura?")) socket.emit("style_info", { forget: true }, renderStyle); });
  socket.on("connect", () => socket.emit("style_info", {}, renderStyle));

  // 9.4: lecciones y páginas vigiladas
  function listInto(ul, items, label, onDel, empty) {
    ul.innerHTML = "";
    if (!items.length) { ul.innerHTML = `<li class="empty">${empty}</li>`; return; }
    items.forEach((x) => {
      const li = document.createElement("li");
      const s = document.createElement("span"); s.textContent = label(x);
      const b = document.createElement("button"); b.type = "button"; b.className = "text-btn"; b.textContent = "Quitar";
      b.addEventListener("click", () => onDel(x));
      li.append(s, b); ul.appendChild(li);
    });
  }
  const renderLessons = (r) => listInto($("#ls-list"), (r && r.items) || [], (x) => `${x.texto} · ${x.origen} · ${x.fecha}`,
    (x) => socket.emit("lessons", { delete: x.id }, renderLessons), "Aún no hay lecciones.");
  const renderPages = (r) => listInto($("#pg-list"), (r && r.items) || [], (x) => `${x.nombre} · cada ${x.horas} h` + (x.cambio ? ` · último cambio ${x.cambio.replace("T", " ")}` : ""),
    (x) => socket.emit("pages", { delete: x.id }, renderPages), "No hay páginas vigiladas.");
  socket.on("connect", () => { socket.emit("lessons", {}, renderLessons); socket.emit("pages", {}, renderPages); });

  // 11.5: libro guía
  function renderBooks(r) {
    if (!r) return;
    const sel = $("#bk-subj"), keep = sel.value;
    sel.innerHTML = '<option value="">Todas las asignaturas</option>' + (r.asignaturas || []).map((c) => `<option>${c.replace(/</g, "&lt;")}</option>`).join("");
    sel.value = keep;
    listInto($("#bk-list"), r.libros || [], (x) => `${x.nombre} · ${x.paginas} páginas` + (x.asignatura ? ` · ${x.asignatura}` : ""),
      (x) => socket.emit("books", { delete: x.id }, renderBooks), "Aún no has subido libros guía.");
  }
  $("#btn-bk-up").addEventListener("click", () => $("#bk-file").click());
  $("#bk-file").addEventListener("change", (e) => {
    const f = e.target.files[0]; if (!f) return;
    if (f.size > 18 * 1024 * 1024) { $("#bk-status").textContent = "El archivo es muy grande (máximo 18 MB)."; return; }
    $("#bk-status").className = "status"; $("#bk-status").textContent = "Leyendo el libro…";
    const rd = new FileReader();
    rd.onload = () => socket.emit("books", { upload: rd.result, filename: f.name, nombre: f.name, asignatura: $("#bk-subj").value }, (r) => {
      $("#bk-status").className = "status" + (r && r.ok ? " ok" : " err"); $("#bk-status").textContent = r ? r.msg : ""; renderBooks(r); });
    rd.readAsDataURL(f); e.target.value = "";
  });
  socket.on("connect", () => socket.emit("books", {}, renderBooks));

  // 10.4: áreas y asignaturas
  socket.on("connect", () => socket.emit("subjects_info", {}, (r) => {
    if (r) $("#subj-list").innerHTML = (r.choices || []).map((c) => `<option value="${c.replace(/"/g, "")}">`).join("");
  }));

  // 10.2: periodos anteriores (pegar la tabla de Zeti)
  function renderPeriods(r) {
    if (!r) return;
    $("#per-courses").innerHTML = (r.cursos || []).map((c) => `<option value="${c.replace(/"/g, "")}">`).join("");
    const sel = $("#per-num"); const keep = sel.value;
    sel.innerHTML = Array.from({ length: r.periodos || 3 }, (_, i) => `<option value="${i + 1}">Periodo ${i + 1}</option>`).join("");
    sel.value = keep || String(Math.max(1, (r.actual || 1) - 1));
    const g = Object.entries(r.guardados || {}).map(([c, ps]) => `${c}: ${ps.join(", ")}`).join(" · ");
    if (g && !$("#per-status").textContent) $("#per-status").textContent = "Guardados — " + g;
  }
  const perSend = (preview) => socket.emit("periods_paste", { curso: $("#per-course").value, periodo: $("#per-num").value, text: $("#per-text").value, preview },
    (r) => { const st = $("#per-status"); st.className = "status" + (r && r.ok ? " ok" : " err"); st.textContent = r ? r.msg : ""; if (r && r.ok && !preview) { $("#per-text").value = ""; socket.emit("periods_info", {}, renderPeriods); } });
  $("#btn-per-check").addEventListener("click", () => perSend(true));
  $("#btn-per-save").addEventListener("click", () => perSend(false));
  socket.on("connect", () => socket.emit("periods_info", {}, renderPeriods));

  // 10.0: kit para colegas
  let kitText = "";
  const kitSay = (r, okCls) => { const st = $("#kit-status"); st.className = "status" + (r && r.ok ? (okCls ? " ok" : "") : " err"); st.textContent = r ? (r.ok ? r.summary : "No se pudo: " + r.error) : ""; };
  $("#btn-kit-export").addEventListener("click", () => socket.emit("kit", { export: true }, (r) => {
    kitSay(r, true);
    if (r && r.ok) $("#kit-status").textContent += " Guardado en: " + r.path;
  }));
  $("#btn-kit-import").addEventListener("click", () => $("#kit-file").click());
  $("#kit-file").addEventListener("change", (e) => {
    const f = e.target.files[0]; if (!f) return;
    const rd = new FileReader();
    rd.onload = () => { kitText = String(rd.result || ""); socket.emit("kit", { preview: kitText }, (r) => { kitSay(r, false); $("#btn-kit-ok").hidden = !(r && r.ok); }); };
    rd.readAsText(f); e.target.value = "";
  });
  $("#btn-kit-ok").addEventListener("click", () => socket.emit("kit", { import: kitText }, (r) => { kitSay(r, true); $("#btn-kit-ok").hidden = true; kitText = ""; socket.emit("lessons", {}, renderLessons); }));
  socket.on("connect", () => socket.emit("kit", {}, (r) => { if (r && r.ok) $("#kit-status").textContent = "Tu kit hoy: " + r.summary.replace(/^Kit[^:]*: /, ""); }));

  // 8.9: datos de estudiantes cifrados
  function renderStudents(r) {
    if (!r) return;
    const st = $("#st-status");
    const names = { "aula.json": "cursos y asistencia", "notas_estudiantes.json": "notas", "observador.json": "observador", "registro_clase.json": "diario de clase" };
    if (!r.available) { st.className = "status err"; st.textContent = "Falta la librería «cryptography»: ejecuta instalar.bat para poder cifrar."; }
    else if (r.locked && r.locked.length) { st.className = "status err"; st.textContent = "Bloqueados (cifrados con otra clave): " + r.locked.map((f) => names[f] || f).join(", ") + ". Pega la clave de recuperación."; }
    else if (r.on) { st.className = "status ok"; st.textContent = "✓ Protegidos: " + Object.entries(r.files || {}).filter(([, v]) => v === "cifrado").map(([f]) => names[f] || f).join(", ") + "."; }
    else { st.className = "status"; st.textContent = "Sin cifrar."; }
    $("#btn-st-on").hidden = !!r.on; $("#btn-st-off").hidden = !r.on; $("#btn-st-key").hidden = !r.has_key;
    if (r.msg) toast(r.msg, r.ok ? "ok" : "err", 7000);
  }
  $("#btn-st-on").addEventListener("click", () => socket.emit("students_protect", { on: true }, renderStudents));
  $("#btn-st-off").addEventListener("click", () => { if (confirm("¿Guardar los datos de estudiantes sin cifrar?")) socket.emit("students_protect", { on: false }, renderStudents); });
  $("#btn-st-key").addEventListener("click", () => socket.emit("students_info", { reveal: true }, (r) => {
    const k = $("#st-key"); k.hidden = !r.key; k.textContent = "Clave de recuperación: " + (r.key || "");
    if (r.key) navigator.clipboard.writeText(r.key).then(() => toast("Clave copiada: guárdala en un lugar seguro.", "ok"), () => {});
  }));
  $("#btn-st-unlock").addEventListener("click", () => { socket.emit("students_protect", { key: $("#st-paste").value }, renderStudents); $("#st-paste").value = ""; });
  socket.on("connect", () => socket.emit("students_info", {}, renderStudents));

  // 8.1: horario de clases
  socket.on("connect", () => socket.emit("schedule_get", {}, (r) => { $("#sch-text").value = r.text || ""; }));
  $("#btn-sch-save").addEventListener("click", () => socket.emit("schedule_save", { text: $("#sch-text").value }, (r) => {
    const st = $("#sch-status");
    st.className = "status " + (r.ok ? "ok" : "err");
    st.textContent = r.ok ? `Guardé ${r.n} clase(s).` : "No entendí estas líneas: " + r.bad.join(" · ") + ". Escríbelas así: «lunes 7:00-7:55 7A Matemáticas».";
    if (r.ok) $("#sch-text").value = r.text;
  }));

  // 7.9: WhatsApp y sincronización
  $("#btn-wa-test").addEventListener("click", () => {
    const st = $("#wa-status"); st.className = "status"; st.textContent = "Enviando…";
    socket.emit("whatsapp_test", {}, (r) => { st.className = "status " + (r.ok ? "ok" : "err"); st.textContent = r.msg; });
  });
  function renderSync(r) {
    const st = $("#sync-status");
    if (!r || !r.folder) { st.className = "status"; st.textContent = "Apagada."; return; }
    st.className = "status " + (r.error ? "err" : "ok");
    st.textContent = r.error || (r.last ? `${r.msg} (${new Date(r.last * 1000).toLocaleTimeString()})` : "Aún no se ha sincronizado.");
  }
  $("#btn-sync").addEventListener("click", () => { $("#sync-status").textContent = "Sincronizando…"; socket.emit("sync_info", { now: true }, renderSync); });
  socket.on("connect", () => socket.emit("sync_info", {}, renderSync));

  function renderNotes(list) {
    const ul = $("#notes-list");
    ul.innerHTML = "";
    if (!list || !list.length) {
      ul.innerHTML = '<li class="empty">Aún no hay notas. Prueba a decir: «Jarvis, recuerda que…».</li>';
      return;
    }
    list.forEach((n) => {
      const li = document.createElement("li");
      li.className = n.hecho ? "done" : "";
      const cb = document.createElement("input");
      cb.type = "checkbox";
      cb.checked = n.hecho;
      cb.title = n.hecho ? "Marcar como pendiente" : "Marcar como hecha";
      cb.addEventListener("change", () => socket.emit("notes_done", { id: n.id, done: cb.checked }, (r) => renderNotes(r.notes)));
      const body = document.createElement("div");
      body.className = "n-body";
      const q = document.createElement("span");
      q.className = "n-que";
      q.textContent = n.que;
      q.title = n.texto;
      body.appendChild(q);
      if (n.cuando) {
        const c = document.createElement("span");
        c.className = "n-cuando";
        c.textContent = n.cuando;
        body.appendChild(c);
      }
      const del = document.createElement("button");
      del.type = "button";
      del.className = "n-del";
      del.title = "Borrar";
      del.innerHTML = '<svg class="i"><use href="#i-trash"/></svg>';
      del.addEventListener("click", () => socket.emit("notes_delete", { id: n.id }, (r) => renderNotes(r.notes)));
      li.append(cb, body, del);
      ul.appendChild(li);
    });
  }
  function addNote() {
    const inp = $("#note-new");
    if (!inp.value.trim()) return;
    socket.emit("notes_add", { texto: inp.value }, (r) => {
      if (r && r.ok === false) { toast(r.error, "err"); return; }
      inp.value = "";
      renderNotes(r.notes);
    });
  }
  $("#btn-note-add").addEventListener("click", addNote);
  $("#note-new").addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); addNote(); } });
  $("#btn-notes-clear").addEventListener("click", () => socket.emit("notes_clear_done", {}, (r) => renderNotes(r.notes)));
  socket.on("notes_updated", renderNotes);
  socket.on("connect", () => socket.emit("notes_get", {}, (r) => renderNotes(r && r.notes)));

  $("#btn-reset-prompt").addEventListener("click", () => { $("#f-prompt").value = meta?.default_system_prompt || ""; setDirty(true); });

  /* Control del PC */
  $("#btn-myapps").addEventListener("click", () => socket.emit("open_apps_page"));     // 12.14
  $("#btn-reindex").addEventListener("click", () => {
    const btn = $("#btn-reindex");
    btn.disabled = true;
    $("#apps-status").textContent = "Buscando aplicaciones…";
    socket.emit("reindex_apps", (res) => {
      btn.disabled = false;
      $("#apps-status").textContent = res.ok
        ? `${res.count} aplicaciones del menú Inicio listas para abrir por voz.`
        : `No se pudo actualizar: ${res.error}`;
    });
  });

  /* Alarma */
  $("#btn-test-alarm").addEventListener("click", () => {
    socket.emit("test_alarm", { path: $("#f-alarm").value }, (res) => {
      const st = $("#alarm-status");
      st.className = `status ${res.ok ? "ok" : "err"}`;
      st.textContent = res.ok ? `Sonando: ${res.path}` : res.error;
    });
  });

  /* Sistema */
  $("#btn-open-folder").addEventListener("click", () => {
    socket.emit("open_output", (res) => { if (!res.ok) toast(res.error, "info", 6000); });
  });

  /* 7.0: habilidades */
  function renderSkills(res) {
    const ul = $("#hb-list");
    ul.innerHTML = "";
    const list = (res && res.habilidades) || [];
    if (!list.length) ul.innerHTML = '<li class="empty">No hay habilidades instaladas.</li>';
    list.forEach((h) => {
      const li = document.createElement("li");
      const b = document.createElement("div"); b.className = "r-body";
      const n = document.createElement("span"); n.className = "r-name"; n.textContent = h.nombre;
      const m = document.createElement("span"); m.className = "r-meta";
      m.textContent = `«${h.frases[0]}» · ${h.accion}` + (h.autor ? ` · ${h.autor}` : "") + (h.descripcion ? ` — ${h.descripcion}` : "");
      b.append(n, m);
      const exp = document.createElement("button"); exp.type = "button"; exp.className = "text-btn"; exp.textContent = "Compartir";
      exp.addEventListener("click", () => socket.emit("habilidades_export", { nombre: h.nombre }, (r) => {
        const blob = new Blob([r.texto || ""], { type: "application/json" });
        const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = (h.archivo || h.nombre + ".json");
        document.body.appendChild(a); a.click(); a.remove();
      }));
      const del = document.createElement("button"); del.type = "button"; del.className = "text-btn"; del.textContent = "Quitar";
      del.addEventListener("click", () => { if (confirm(`¿Quitar la habilidad «${h.nombre}»?`)) socket.emit("habilidades_delete", { nombre: h.nombre }, renderSkills); });
      li.append(b, exp, del);
      ul.appendChild(li);
    });
    const st = $("#hb-status");
    st.className = "status" + (res && res.errores && res.errores.length ? " err" : "");
    st.textContent = res && res.errores && res.errores.length ? "No se pudieron leer: " + res.errores.join(" · ") : "";
  }
  $("#hb-file").addEventListener("change", (e) => {
    const f = e.target.files[0];
    if (!f) return;
    f.text().then((texto) => socket.emit("habilidades_install", { texto }, (r) => {
      renderSkills(r);
      const st = $("#hb-status");
      st.className = "status " + (r.ok ? "ok" : "err");
      st.textContent = r.ok ? `Instalada: «${r.nombre}».` : r.error;
    }));
    e.target.value = "";
  });
  $("#hb-folder").addEventListener("click", () => socket.emit("habilidades_folder"));

  /* 7.5: habilidades de la comunidad (SKILL.md) e investigaciones */
  const RISK = { bajo: ["ok", "Riesgo bajo"], medio: ["warn", "Riesgo medio"], alto: ["err", "Riesgo ALTO"] };
  function renderGuides(res) {
    const ul = $("#gd-list");
    ul.innerHTML = "";
    const list = (res && res.guias) || [];
    if (!list.length) ul.innerHTML = '<li class="empty">No hay habilidades de la comunidad.</li>';
    list.forEach((g) => {
      const li = document.createElement("li");
      const b = document.createElement("div"); b.className = "r-body";
      const n = document.createElement("span"); n.className = "r-name"; n.textContent = g.nombre;
      const m = document.createElement("span"); m.className = "r-meta";
      const rk = RISK[(g.revision || {}).nivel] || RISK.bajo;
      m.textContent = `${rk[1]} · ${g.descripcion}`;
      m.title = g.descripcion + (g.origen ? `\nOrigen: ${g.origen}` : "");
      b.append(n, m);
      const del = document.createElement("button"); del.type = "button"; del.className = "text-btn"; del.textContent = "Quitar";
      del.addEventListener("click", () => { if (confirm(`¿Quitar «${g.nombre}»?`)) socket.emit("guias_delete", { slug: g.slug }, renderGuides); });
      li.append(b, del);
      ul.appendChild(li);
    });
  }
  let gdCode = "";
  function showReview(r) {
    const st = $("#gd-status");
    if (!r.ok) { st.className = "status err"; st.textContent = r.error; $("#gd-review").hidden = true; return; }
    st.textContent = "";
    gdCode = r.code;
    const rv = r.revision || { nivel: "bajo", avisos: [] };
    const rk = RISK[rv.nivel] || RISK.bajo;
    $("#gd-review-head").innerHTML = "";
    const h = document.createElement("div");
    const nm = document.createElement("b"); nm.textContent = r.nombre;
    const lv = document.createElement("span"); lv.className = "status " + rk[0]; lv.textContent = "  " + rk[1] + (r.reemplaza ? " · reemplaza la que ya tienes" : "");
    const d = document.createElement("p"); d.className = "note"; d.textContent = r.descripcion;
    h.append(nm, lv, d);
    $("#gd-review-head").appendChild(h);
    const ul = $("#gd-review-list"); ul.innerHTML = "";
    (rv.avisos.length ? rv.avisos : ["El revisor no encontró nada raro."]).forEach((a) => {
      const li = document.createElement("li"); const i = document.createElement("b"); i.textContent = rv.avisos.length ? "!" : "✓";
      const s = document.createElement("span"); s.textContent = a; li.append(i, s); ul.appendChild(li);
    });
    $("#gd-install").disabled = rv.nivel === "alto";
    $("#gd-install").textContent = rv.nivel === "alto" ? "No se puede instalar" : (rv.nivel === "medio" ? "Instalar de todos modos" : "Instalar");
    $("#gd-review").hidden = false;
  }
  $("#gd-check").addEventListener("click", () => {
    const url = $("#gd-url").value.trim();
    if (!url) { toast("Pega el enlace de la habilidad.", "err"); return; }
    $("#gd-status").className = "status"; $("#gd-status").textContent = "Descargando y revisando…";
    socket.emit("guias_preview", { url }, showReview);
  });
  $("#gd-file").addEventListener("change", (e) => {
    const f = e.target.files[0];
    if (!f) return;
    const rd = new FileReader();
    rd.onload = () => socket.emit("guias_preview", { b64: rd.result, name: f.name }, showReview);
    rd.readAsDataURL(f);
    e.target.value = "";
  });
  $("#gd-install").addEventListener("click", () => socket.emit("guias_install", { code: gdCode }, (r) => {
    $("#gd-review").hidden = true;
    const st = $("#gd-status");
    st.className = "status " + (r.ok ? "ok" : "err");
    st.textContent = r.ok ? "Instalada. Jarvis la usará cuando lo que pidas encaje con ella." : r.error;
    if (r.ok) { renderGuides(r); $("#gd-url").value = ""; }
  }));
  $("#gd-cancel").addEventListener("click", () => { $("#gd-review").hidden = true; gdCode = ""; });
  $("#btn-research-folder").addEventListener("click", () => socket.emit("research_folder"));
  socket.on("connect", () => socket.emit("guias_list", {}, renderGuides));
  socket.on("connect", () => socket.emit("habilidades_get", {}, renderSkills));

  /* 7.0: conectores MCP */
  function renderMcp(info) {
    const ul = $("#mcp-status");
    ul.innerHTML = "";
    const st = (info && info.status) || info || [];
    if (!st.length) ul.innerHTML = '<li class="chk-info"><b>•</b><span>Ningún conector configurado.</span></li>';
    st.forEach((c) => {
      const li = document.createElement("li");
      li.className = c.ok ? "chk-ok" : "chk-fallo";
      const b = document.createElement("b"); b.textContent = c.ok ? "✓" : "✗";
      const t = document.createElement("span");
      t.textContent = c.ok ? `${c.nombre}: ${c.herramientas.length} herramientas (${c.herramientas.slice(0, 5).join(", ")}${c.herramientas.length > 5 ? "…" : ""})` : `${c.nombre}: ${c.error}`;
      li.append(b, t); ul.appendChild(li);
    });
    if (info && info.claude_config !== undefined) {
      $("#mcp-claude").textContent = info.claude_config;
      $("#mcp-claude-box").hidden = !info.server;
    }
  }
  $("#btn-mcp-reload").addEventListener("click", () => socket.emit("mcp_reload", {}, () => toast("Reconectando los conectores…", "info")));
  socket.on("mcp_status", renderMcp);
  socket.on("connect", () => socket.emit("mcp_info", {}, renderMcp));

  /* 7.0: panel del celular */
  function renderMobile(m) {
    $("#mobile-box").hidden = !(m && m.enabled && m.url);
    if (!m || !m.url) return;
    $("#mobile-url").textContent = m.url.split("?")[0] + (m.running ? "  · en marcha" : "  · guardando…");
    const img = $("#mobile-qr");
    img.hidden = !m.qr;
    if (m.qr) img.src = m.qr;
    if (m.error) $("#mobile-url").textContent = m.error;
    visto162(m.visto);
    $("#btn-mobile-copy").onclick = () => navigator.clipboard.writeText(m.url).then(() => toast("Enlace copiado. Es secreto: no lo compartas.", "ok"));
  }
  $("#btn-mobile-new").addEventListener("click", () => {
    if (confirm("El enlace actual dejará de funcionar y tendrás que escanear el nuevo. ¿Seguir?")) socket.emit("mobile_info", { new_token: true }, renderMobile);
  });
  socket.on("connect", () => socket.emit("mobile_info", {}, renderMobile));
  /* 12.162: si el celular ya entró, y qué le impide entrar */
  function visto162(v) { const n = $("#mobile-visto"); n.textContent = !v ? "El celular todavía no ha entrado." : `El celular entró ${v.hace < 90 ? "ahora mismo" : v.hace < 5400 ? "hace " + Math.round(v.hace / 60) + " min" : "hace " + Math.round(v.hace / 3600) + " h"}, por ${v.via === "wifi" ? "la wifi" : "internet"}.`; n.className = "status" + (v ? " ok" : ""); }
  socket.on("mobile_visto", visto162);
  socket.on("settings_updated", () => socket.emit("mobile_info", {}, renderMobile));
  const lista162 = (l) => $("#mobile-check").replaceChildren(...l.map((x) => { const n = document.createElement("li"); n.dataset.e = x.e; n.textContent = x.txt; return n; }));
  $("#btn-mobile-check").addEventListener("click", (e) => { const b = e.currentTarget; b.disabled = true; lista162([{ e: "?", txt: "Revisando la red y el firewall. Puede tardar un minuto…" }]); socket.emit("relevo162", { a: "revisa" }, (r) => { b.disabled = false; lista162(r && r.ok ? r.lista.length ? r.lista : [{ e: "ok", txt: "De este lado todo está bien. Revisa que el celular esté en esta misma wifi y sin VPN." }] : [{ e: "mal", txt: (r && r.msg) || "No pude revisar." }]); }); });
  $("#btn-mobile-fw").addEventListener("click", () => { if (!confirm("Windows te pedirá permiso de administrador. Jarvis quitará el bloqueo que tenga en el firewall y dejará entrar, solo por su puerto, a los aparatos conectados a tu misma red. ¿Seguir?")) return; toast("Acepta el aviso de Windows…", "info"); socket.emit("relevo162", { a: "firewall" }, (r) => toast((r && r.msg) || "No se pudo.", r && r.ok ? "ok" : "err")); });

  /* 7.4: tareas programadas y memoria */
  function renderTasks(res) {
    const ul = $("#tk-list");
    ul.innerHTML = "";
    const list = (res && res.tasks) || [];
    if (!list.length) ul.innerHTML = '<li class="empty">No hay tareas programadas.</li>';
    const dest = { voz: "en voz alta", celular: "al celular", ambos: "voz y celular" };
    list.forEach((t) => {
      const li = document.createElement("li");
      const b = document.createElement("div"); b.className = "r-body";
      const n = document.createElement("span"); n.className = "r-name"; n.textContent = t.orden;
      const m = document.createElement("span"); m.className = "r-meta";
      m.textContent = `${t.cuando} · ${dest[t.entrega] || t.entrega}` + (t.activa === false ? " · en pausa" : "") + (t.ultima ? ` · última: ${t.ultima}` : "");
      b.append(n, m);
      const run = document.createElement("button"); run.type = "button"; run.className = "text-btn"; run.textContent = "Probar";
      run.addEventListener("click", () => socket.emit("tasks_run", { id: t.id }, () => toast("Haciendo la tarea ahora…", "info")));
      const tog = document.createElement("button"); tog.type = "button"; tog.className = "text-btn"; tog.textContent = t.activa === false ? "Reanudar" : "Pausar";
      tog.addEventListener("click", () => socket.emit("tasks_toggle", { id: t.id, on: t.activa === false }, renderTasks));
      const del = document.createElement("button"); del.type = "button"; del.className = "text-btn"; del.textContent = "Borrar";
      del.addEventListener("click", () => { if (confirm(`¿Borrar la tarea «${t.orden}»?`)) socket.emit("tasks_remove", { id: t.id }, renderTasks); });
      li.append(b, run, tog, del);
      ul.appendChild(li);
    });
    if (res && "telegram" in res) {
      $("#tk-status").textContent = res.telegram ? "" : "Telegram no está conectado: lo que vaya «al celular» te lo diré en voz alta.";
    }
  }
  $("#tk-add").addEventListener("click", () => {
    socket.emit("tasks_add", { orden: $("#tk-orden").value, cuando: $("#tk-cuando").value, entrega: $("#tk-entrega").value }, (r) => {
      if (!r.ok) { toast(r.error, "err", 6000); return; }
      $("#tk-orden").value = ""; $("#tk-cuando").value = "";
      toast("Tarea programada: " + r.spoken, "ok", 5000);
      renderTasks(r);
    });
  });
  $("#btn-hist-clear").addEventListener("click", () => {
    if (confirm("¿Borrar todo el historial de conversaciones? No se puede deshacer.")) socket.emit("history_clear", {}, () => toast("Historial borrado.", "ok"));
  });
  socket.on("connect", () => socket.emit("tasks_list", {}, renderTasks));

  /* 7.7: galería de conectores y bandeja */
  let galData = null, galSel = null;
  function renderGallery(r) {
    if (!r) return;
    galData = r;
    const box = $("#gal"); box.innerHTML = "";
    const NAMES = { homeassistant: "casa", github: "github", notion: "notion", todoist: "todoist", hora: "hora", web: "web" };
    r.presets.forEach((p) => {
      const c = document.createElement("div"); c.className = "gal-card";
      const i = document.createElement("span"); i.className = "gi"; i.textContent = p.icono;
      const b = document.createElement("b"); b.textContent = p.nombre;
      const s = document.createElement("small"); s.textContent = p.descripcion;
      c.append(i, b, s);
      const inst = r.installed.includes(NAMES[p.id]);
      if (inst) { const o = document.createElement("span"); o.className = "on"; o.textContent = "● Conectado · clic para quitarlo"; c.appendChild(o); }
      else if (p.falta) { const w = document.createElement("span"); w.className = "warn"; w.textContent = `Necesita ${p.falta === "npx" ? "Node.js" : "uv"} instalado`; c.appendChild(w); }
      c.addEventListener("click", () => {
        if (inst) { if (confirm(`¿Quitar el conector «${p.nombre}»?`)) socket.emit("gallery_remove", { name: NAMES[p.id] }, renderGallery); return; }
        galSel = p;
        $("#gal-title").textContent = p.nombre; $("#gal-desc").textContent = p.descripcion;
        const f = $("#gal-fields"); f.innerHTML = "";
        p.campos.forEach((c2) => {
          const w = document.createElement("div"); w.className = "field stack";
          const ft = document.createElement("div"); ft.className = "ft";
          const l = document.createElement("label"); l.textContent = c2.label; ft.appendChild(l);
          if (c2.ayuda) { const h = document.createElement("p"); h.textContent = c2.ayuda; ft.appendChild(h); }
          const inp = document.createElement("input"); inp.className = "inp"; inp.type = c2.secret ? "password" : "text"; inp.dataset.k = c2.key; inp.placeholder = c2.placeholder || "";
          w.append(ft, inp); f.appendChild(w);
        });
        $("#gal-trust").checked = !!p.confianza;
        $("#gal-status").textContent = p.falta ? `Este conector necesita ${p.falta === "npx" ? "Node.js (nodejs.org)" : "uv (docs.astral.sh/uv)"} instalado en el equipo.` : "";
        $("#gal-form").hidden = false;
      });
      box.appendChild(c);
    });
  }
  $("#gal-save").addEventListener("click", () => {
    if (!galSel) return;
    const values = {};
    document.querySelectorAll("#gal-fields input").forEach((i) => { values[i.dataset.k] = i.value; });
    socket.emit("gallery_add", { id: galSel.id, values, trusted: $("#gal-trust").checked }, (r) => {
      if (!r.ok) { $("#gal-status").className = "status err"; $("#gal-status").textContent = r.error; return; }
      $("#gal-form").hidden = true; toast(`Conectado: ${galSel.nombre}. Tarda unos segundos en estar listo.`, "ok", 5000);
      renderGallery(r);
    });
  });
  $("#gal-cancel").addEventListener("click", () => { $("#gal-form").hidden = true; });
  socket.on("connect", () => socket.emit("gallery_list", {}, renderGallery));
  socket.on("mcp_status", () => socket.emit("gallery_list", {}, renderGallery));
  $("#btn-mail-test").addEventListener("click", () => {
    $("#mail-status").className = "status"; $("#mail-status").textContent = "Revisando…";
    socket.emit("mail_test", {}, (r) => {
      $("#mail-status").className = "status " + (r.ok ? "ok" : "err");
      $("#mail-status").textContent = r.ok ? `Funciona: ${r.n} correos recientes, ${r.importantes} que no son publicidad.` : r.error;
    });
  });

  /* 7.6: agente (aprobaciones, proyectos y registro) */
  function renderAgent(r) {
    if (!r) return;
    const ap = $("#ap-list"); ap.innerHTML = "";
    if (!r.pending.length) ap.innerHTML = '<li class="empty">Nada pendiente de aprobar.</li>';
    r.pending.forEach((a) => {
      const li = document.createElement("li");
      const b = document.createElement("div"); b.className = "r-body";
      const n = document.createElement("span"); n.className = "r-name"; n.textContent = `${a.id}. ${a.titulo}`;
      const m = document.createElement("span"); m.className = "r-meta"; m.textContent = a.detalle; m.title = a.detalle;
      b.append(n, m);
      const yes = document.createElement("button"); yes.type = "button"; yes.className = "btn btn-primary"; yes.textContent = "Aprobar";
      const no = document.createElement("button"); no.type = "button"; no.className = "text-btn"; no.textContent = "Rechazar";
      yes.addEventListener("click", () => socket.emit("approval_resolve", { id: a.id, ok: true }, renderAgent));
      no.addEventListener("click", () => socket.emit("approval_resolve", { id: a.id, ok: false }, renderAgent));
      li.append(b, yes, no); ap.appendChild(li);
    });
    const pj = $("#pj-list"); pj.innerHTML = "";
    if (!r.projects.length) pj.innerHTML = '<li class="empty">Aún no hay proyectos.</li>';
    r.projects.forEach((p) => {
      const li = document.createElement("li");
      const b = document.createElement("div"); b.className = "r-body";
      const n = document.createElement("span"); n.className = "r-name"; n.textContent = p.nombre;
      const m = document.createElement("span"); m.className = "r-meta";
      m.textContent = `${p.estado} · ${p.hechos} de ${p.total} pasos · ${new Date(p.creado * 1000).toLocaleString()}`;
      b.append(n, m); li.append(b);
      const btn = (txt, action) => { const x = document.createElement("button"); x.type = "button"; x.className = "text-btn"; x.textContent = txt;
        x.addEventListener("click", () => socket.emit("project_action", { id: p.id, action }, renderAgent)); li.appendChild(x); };
      btn("Abrir carpeta", "open");
      if (r.running === p.id) btn("Cancelar", "cancel");
      else if (p.estado === "interrumpido" || p.estado === "cancelado") btn("Continuar", "resume");
      pj.appendChild(li);
    });
    const h = $("#ag-hist"); h.innerHTML = "";
    const LBL = { pedida: "?", aprobada: "✓", rechazada: "✗", caducada: "…", hecha: "◆" };
    (r.history || []).slice().reverse().slice(0, 25).forEach((e) => {
      const li = document.createElement("li"); const i = document.createElement("b"); i.textContent = LBL[e.evento] || "·";
      const s = document.createElement("span"); s.textContent = `${e.ts.slice(5, 16).replace("T", " ")} · ${e.titulo || e.texto || ""}` + (e.por ? ` (${e.por})` : "");
      li.append(i, s); h.appendChild(li);
    });
    if (!(r.history || []).length) h.innerHTML = '<li><b>·</b><span>Nada todavía.</span></li>';
  }
  socket.on("connect", () => socket.emit("agent_info", {}, renderAgent));
  socket.on("approvals", () => socket.emit("agent_info", {}, renderAgent));
  document.querySelector('[data-tab="agente"]').addEventListener("click", () => socket.emit("agent_info", {}, renderAgent));

  /* 7.2: Jarvis dentro de Windows y el orbe de Windhawk */
  let orbCode = "";
  function renderWindows(w) {
    if (!w) return;
    orbCode = w.mod_code || "";
    $("#win-status").textContent = !w.supported ? "Solo en Windows (y no en modo USB)."
      : (w.msg || (w.installed ? "Activo: prueba el clic derecho en el escritorio o Win+R › jarvis." : "Apagado."));
    $("#orb-status").textContent = w.orb_connected ? "● El orbe está conectado." : "El orbe no está conectado (o Windhawk no está abierto).";
  }
  $("#btn-orb-copy").addEventListener("click", () => {
    if (!orbCode) { toast("No encuentro el archivo del mod (carpeta windhawk).", "err"); return; }
    navigator.clipboard.writeText(orbCode).then(() => toast("Código copiado. Pégalo en un mod nuevo de Windhawk.", "ok"));
  });
  $("#btn-orb-folder").addEventListener("click", () => socket.emit("open_windhawk_folder"));
  socket.on("connect", () => socket.emit("windows_info", {}, renderWindows));
  socket.on("settings_updated", () => setTimeout(() => socket.emit("windows_info", {}, renderWindows), 1500));
})();
