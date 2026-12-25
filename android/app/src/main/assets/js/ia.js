/* La IA del celular, con la clave de cada quien. La clave vive cifrada en la parte nativa: aquí solo se escribe {{clave}}. */
(function (G) {
  "use strict";
  const Jv = G.Jv;
  const P = {
    gemini: { n: "Google Gemini (tiene nivel gratuito)", host: "generativelanguage.googleapis.com", modelo: "gemini-3.5-flash-lite", prefiere: [/^gemini-[\d.]+-flash-lite$/, /^gemini-[\d.]+-flash$/], url: "https://aistudio.google.com/apikey" },
    anthropic: { n: "Claude (Anthropic)", host: "api.anthropic.com", base: "https://api.anthropic.com/v1", modelo: "claude-haiku-5-5", prefiere: [/^claude-haiku/, /^claude/], url: "https://console.anthropic.com/settings/keys" },
    chatgpt: { n: "ChatGPT (OpenAI)", host: "api.openai.com", base: "https://api.openai.com/v1", modelo: "", tope: "max_completion_tokens", prefiere: [/^gpt-[\d.]+-mini$/, /^gpt-[\d.]+-nano$/, /^gpt-[\d.]+$/], url: "https://platform.openai.com/api-keys" },
    groq: { n: "Groq (rápida)", host: "api.groq.com", base: "https://api.groq.com/openai/v1", modelo: "", prefiere: [/llama.*versatile/, /llama/, /gpt-oss/, /qwen/], url: "https://console.groq.com/keys" },
    openrouter: { n: "OpenRouter (muchos modelos)", host: "openrouter.ai", base: "https://openrouter.ai/api/v1", modelo: "openrouter/auto", prefiere: [], url: "https://openrouter.ai/keys" },
    deepseek: { n: "DeepSeek", host: "api.deepseek.com", base: "https://api.deepseek.com", modelo: "deepseek-flash", prefiere: [/flash/, /chat/], url: "https://platform.deepseek.com/api_keys" },
    mistral: { n: "Mistral", host: "api.mistral.ai", base: "https://api.mistral.ai/v1", modelo: "mistral-small-latest", prefiere: [/-small-latest$/], url: "https://console.mistral.ai/api-keys" },
    inferway: { n: "Inferway (Qwen4 sin censura)", host: "api.inferway.ai", base: "https://api.inferway.ai/v1", modelo: "qwen/qwen4-35b-a3b-uncensored", prefiere: [], url: "https://inferway.ai/console/keys",
      ojo: "Casi no rechaza preguntas: puede dar respuestas inapropiadas o peligrosas. No la uses con estudiantes." },
  };
  const NO = /embed|whisper|tts|audio|realtime|transcri|image|moderation|search|guard|live|veo|omni|codex/i;
  const datos = (img) => { const m = /^data:([^;]+);base64,(.*)$/.exec(img); return { mime: m[1], b64: m[2] }; };

  /** msgs: [{rol: "user"|"assistant", texto, img?}] → la petición para Jv.nat("http"). */
  function armar(prov, modelo, sistema, msgs, tope, pensar) {
    const p = P[prov], clave = `{{clave_${prov}}}`, J = { "Content-Type": "application/json" };
    tope = tope || 1500;
    if (prov === "gemini") return { url: `https://${p.host}/v1beta/models/${encodeURIComponent(modelo)}:generateContent`, headers: { ...J, "x-goog-api-key": clave }, method: "POST",
      body: JSON.stringify({ systemInstruction: { parts: [{ text: sistema }] }, generationConfig: Object.assign({ maxOutputTokens: tope }, /^gemini-helium/.test(modelo) ? { thinkingConfig: { thinkingLevel: pensar ? "medium" : "minimal" } } : {}),
        contents: msgs.map((m) => ({ role: m.rol === "user" ? "user" : "model", parts: (m.img ? [{ inlineData: { mimeType: datos(m.img).mime, data: datos(m.img).b64 } }] : []).concat([{ text: m.texto }]) })) }) };
    if (prov === "anthropic") return { url: p.base + "/messages", headers: { ...J, "x-api-key": clave, "anthropic-version": "2023-06-01" }, method: "POST",
      body: JSON.stringify({ model: modelo, max_tokens: tope, system: sistema, messages: msgs.map((m) => ({ role: m.rol, content: (m.img ? [{ type: "image", source: { type: "base64", media_type: datos(m.img).mime, data: datos(m.img).b64 } }] : []).concat([{ type: "text", text: m.texto }]) })) }) };
    const b = { model: modelo, messages: [{ role: "system", content: sistema }].concat(msgs.map((m) => ({ role: m.rol, content: m.img ? [{ type: "text", text: m.texto }, { type: "image_url", image_url: { url: m.img } }] : m.texto }))) };
    b[p.tope || "max_tokens"] = prov === "inferway" ? Math.max(2048, tope) : tope;
    return { url: p.base + "/chat/completions", headers: { ...J, Authorization: "Bearer " + clave }, method: "POST", body: JSON.stringify(b) };
  }
  function leer(prov, r) {
    let j = null;
    try { j = JSON.parse(r.text); } catch (e) { /* no era JSON */ }
    if (r.status !== 200) {
      const m = j && (j.error && (j.error.message || j.error) || j.message) || "";
      throw new Error(r.status === 401 || r.status === 403 ? "La clave no sirve o no tiene permiso." : r.status === 429 ? "Se acabó la cuota por ahora. Espera un poco o usa otra IA." : r.status === 404 ? "Ese modelo ya no existe: en Ajustes toca «Probar» para escoger otro." : `La IA respondió ${r.status}. ${String(m).slice(0, 140)}`);
    }
    let t = "";
    if (j && prov === "gemini") t = ((((j.candidates || [])[0] || {}).content || {}).parts || []).filter((p) => !p.thought).map((p) => p.text || "").join("");
    else if (j && prov === "anthropic") t = (j.content || []).map((p) => p.text || "").join("");
    else if (j) t = String((((j.choices || [])[0] || {}).message || {}).content || "");
    t = t.replace(/<think>[\s\S]*?<\/think>/g, "").trim();
    if (!t) throw new Error("La IA respondió en blanco. Inténtalo de nuevo.");
    return t;
  }
  function modelos(prov) {
    const p = P[prov], clave = `{{clave_${prov}}}`;
    return prov === "gemini" ? { url: `https://${p.host}/v1beta/models?pageSize=200`, headers: { "x-goog-api-key": clave } } : { url: p.base + "/models", headers: prov === "anthropic" ? { "x-api-key": clave, "anthropic-version": "2023-06-01" } : { Authorization: "Bearer " + clave } };
  }
  /** De la lista que da el proveedor, el que mejor sirve. */
  function escoger(prov, r) {
    if (r.status !== 200) leer(prov, r);
    const j = JSON.parse(r.text), ids = (j.models || j.data || []).map((m) => String(m.name || m.id || "").replace(/^models\//, "")).filter((x) => x && !NO.test(x)), p = P[prov];
    if (p.modelo && (!ids.length || ids.includes(p.modelo))) return p.modelo;
    const nat = (a, b) => b.localeCompare(a, "en", { numeric: true });
    for (const rx of p.prefiere) { const c = ids.filter((x) => rx.test(x)).sort(nat); if (c.length) return c[0]; }
    return p.modelo || ids[0] || "";
  }
  Jv.ia = { P, armar, leer, modelos, escoger };
})(typeof window !== "undefined" ? window : globalThis);
