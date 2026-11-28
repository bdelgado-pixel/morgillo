(() => {
  const ns = "http://www.w3.org/2000/svg";

  function mejorarFlechas() {
    if (!window.matchMedia("(max-width: 767px)").matches) return;

    document.querySelectorAll("a").forEach((enlace) => {
      for (const nodo of [...enlace.childNodes]) {
        if (nodo.nodeType !== 3 || !nodo.nodeValue.includes("↗")) continue;

        const nuevo = nodo.nodeValue.replace(/\s*↗\s*$/, "");
        if (nuevo === nodo.nodeValue) continue;

        nodo.nodeValue = nuevo;

        const svg = document.createElementNS(ns, "svg");
        svg.setAttribute("viewBox", "0 0 24 24");
        svg.setAttribute("class", "mg-link-arrow");
        svg.setAttribute("aria-hidden", "true");
        svg.setAttribute("focusable", "false");

        const path = document.createElementNS(ns, "path");
        path.setAttribute("d", "M7 17 17 7M7 7h10v10");
        svg.appendChild(path);
        nodo.after(svg);
      }
    });
  }

  function iniciar() {
    setTimeout(mejorarFlechas, 1200);

    let pendiente;
    const observer = new MutationObserver(() => {
      clearTimeout(pendiente);
      pendiente = setTimeout(mejorarFlechas, 120);
    });
    observer.observe(document.body, { childList: true, subtree: true });
  }

  if (document.readyState === "complete") iniciar();
  else window.addEventListener("load", iniciar, { once: true });
})();