/* Morgillo CMS - reemplazos visuales, sin reconstruir el sitio por cada publicación.
   Solo reescribe rutas públicas exactas de imagen/video que Django publica. */
(() => {
  "use strict";
  if (window.__morgilloVisualEditorLoaded) return;
  window.__morgilloVisualEditorLoaded = true;
  const RELEVANT = ["src", "poster", "srcset"];
  const KEYS = new WeakMap();
  let replacements = {};
  let scheduled = false;
  let applying = false;

  const pathFrom = (value) => {
    try {
      const parsed = new URL(value, location.origin);
      if (parsed.origin !== location.origin) return null;
      // Compatibilidad con imágenes optimizadas por Next.js.
      if (parsed.pathname === "/_next/image" && parsed.searchParams.get("url")) {
        return pathFrom(parsed.searchParams.get("url"));
      }
      return decodeURI(parsed.pathname);
    } catch { return null; }
  };

  async function backendOrigin() {
    if (["localhost", "127.0.0.1"].includes(location.hostname)) return "http://127.0.0.1:8002";
    try {
      const r = await fetch("/morgillo-config.json", { cache: "no-store" });
      if (r.ok) {
        const config = await r.json();
        const uri = new URL(config.backendUrl || "");
        if (uri.protocol === "https:") return uri.origin;
      }
    } catch (_) {}
    return "https://django.morgillo.pe";
  }

  function applyOne(element, attr) {
    const current = element.getAttribute(attr);
    if (!current) return;
    if (KEYS.get(element)?.get(attr) === current) return;
    const path = pathFrom(current);
    if (!path || !Object.prototype.hasOwnProperty.call(replacements, path)) return;
    const newValue = replacements[path];
    if (!newValue || current === newValue) return;
    if (!KEYS.has(element)) KEYS.set(element, new Map());
    KEYS.get(element).set(attr, newValue);
    element.setAttribute(attr, newValue);
    if (element.tagName === "SOURCE" && element.parentElement?.tagName === "VIDEO") {
      try { element.parentElement.load(); } catch (_) {}
    }
  }

  function applySrcset(element) {
    const current = element.getAttribute("srcset");
    if (!current) return;
    const changed = current.split(",").map(part => {
      const m = /^\s*(\S+)(\s+.*)?$/.exec(part);
      if (!m) return part;
      const p = pathFrom(m[1]);
      return p && replacements[p] ? replacements[p] + (m[2] || "") : part;
    }).join(",");
    if (changed !== current) element.setAttribute("srcset", changed);
  }

  function applyAll() {
    if (applying) return;
    scheduled = false;
    applying = true;
    try {
      document.querySelectorAll("img[src],video[src],video[poster],source[src],source[srcset],img[srcset]").forEach(el => {
        if (el.hasAttribute("src")) applyOne(el, "src");
        if (el.hasAttribute("poster")) applyOne(el, "poster");
        if (el.hasAttribute("srcset")) applySrcset(el);
      });
      // Fondos definidos en style="background-image:url('/images/...')".
      document.querySelectorAll("[style*='/images/'],[style*='/videos/']").forEach(el => {
        const current = el.style.backgroundImage;
        if (!current) return;
        const replaced = current.replace(/url\([\"']?([^\"')]+)[\"']?\)/g, (full, resource) => {
          const p = pathFrom(resource);
          return p && replacements[p] ? 'url("' + replacements[p] + '")' : full;
        });
        if (replaced !== current) el.style.backgroundImage = replaced;
      });
    } finally { applying = false; }
  }

  function schedule() {
    if (!scheduled) {
      scheduled = true;
      requestAnimationFrame(applyAll);
    }
  }

  async function init() {
    const origin = await backendOrigin();
    try {
      const response = await fetch(origin + "/api/paginas/archivos/", { cache: "no-store" });
      if (!response.ok) return;
      const data = await response.json();
      if (!data.reemplazos || typeof data.reemplazos !== "object") return;
      replacements = data.reemplazos;
      applyAll();
      const observer = new MutationObserver(schedule);
      observer.observe(document.documentElement, { attributes: true, attributeFilter: RELEVANT, childList: true, subtree: true });
    } catch (_) {
      // Si el CMS no está disponible, la web mantiene exactamente sus archivos originales.
    }
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init, { once: true });
  else init();
})();
