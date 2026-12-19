(() => {
  const mermaidUrl = "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
  let mermaidPromise;
  let rendering = false;
  const interactiveDiagrams = new WeakSet();
  const zoomStep = 1.25;

  const themeVariables = {
    primaryColor: "#eef9ed",
    primaryTextColor: "#09291a",
    primaryBorderColor: "#08752a",
    secondaryColor: "#f6faf6",
    tertiaryColor: "#ffffff",
    lineColor: "#39815c",
    textColor: "#09291a",
    clusterBkg: "#f8fbf8",
    clusterBorder: "#39815c",
    edgeLabelBackground: "#ffffff",
    fontFamily: '"Segoe UI", Arial, sans-serif',
  };

  function prepareDiagram(diagram) {
    const code = diagram.querySelector("code");
    if (!code) {
      diagram.dataset.mermaidStarted = "true";
      return diagram;
    }

    const container = document.createElement("div");
    container.className = diagram.className;
    container.dataset.mermaidStarted = "true";
    code.textContent.split(/(<br\s*\/?>)/gi).forEach((part) => {
      if (/^<br\s*\/?>$/i.test(part)) {
        container.append(document.createElement("br"));
      } else {
        container.append(document.createTextNode(part));
      }
    });
    diagram.replaceWith(container);
    return container;
  }

  async function renderPendingDiagrams() {
    if (rendering) return;

    const sourceDiagrams = Array.from(document.querySelectorAll(".mermaid"))
      .filter((diagram) => !diagram.dataset.mermaidStarted);
    if (!sourceDiagrams.length) return;

    rendering = true;
    const diagrams = sourceDiagrams.map(prepareDiagram);

    try {
      mermaidPromise ||= import(mermaidUrl).then((module) => {
        module.default.initialize({
          startOnLoad: false,
          securityLevel: "strict",
          theme: "base",
          themeVariables,
          flowchart: {
            htmlLabels: true,
            curve: "basis",
            useMaxWidth: true,
          },
        });
        return module.default;
      });
      const mermaid = await mermaidPromise;
      await mermaid.run({ nodes: diagrams });
      diagrams.forEach(makeDiagramInteractive);
    } catch (error) {
      console.error("Não foi possível renderizar os diagramas Mermaid.", error);
    } finally {
      rendering = false;
      if (document.querySelector(".mermaid:not([data-mermaid-started])")) {
        void renderPendingDiagrams();
      }
    }
  }

  const observer = new MutationObserver(() => {
    void renderPendingDiagrams();
  });
  observer.observe(document.documentElement, { childList: true, subtree: true });
  document.addEventListener("DOMContentLoaded", () => {
    void renderPendingDiagrams();
  });
  void renderPendingDiagrams();

  function parseViewBox(svg) {
    const values = (svg.getAttribute("viewBox") || "")
      .trim()
      .split(/[ ,]+/)
      .map(Number);
    if (values.length === 4 && values.every(Number.isFinite)) {
      return { x: values[0], y: values[1], width: values[2], height: values[3] };
    }
    const bounds = svg.getBBox();
    return { x: bounds.x, y: bounds.y, width: bounds.width, height: bounds.height };
  }

  function makeDiagramInteractive(diagram) {
    if (interactiveDiagrams.has(diagram)) return;
    const svg = diagram.querySelector("svg");
    if (!svg) return;

    interactiveDiagrams.add(diagram);
    const initialViewBox = parseViewBox(svg);
    let currentViewBox = { ...initialViewBox };
    let drag = null;
    let selected = null;

    svg.setAttribute("preserveAspectRatio", "xMidYMid meet");

    const applyViewBox = (viewBox) => {
      currentViewBox = { ...viewBox };
      svg.setAttribute(
        "viewBox",
        `${viewBox.x} ${viewBox.y} ${viewBox.width} ${viewBox.height}`,
      );
    };

    const resetZoom = () => {
      applyViewBox(initialViewBox);
      if (selected) selected.classList.remove("calango-mermaid-selected");
      selected = null;
      if (selector) selector.value = "";
    };

    const zoom = (factor, anchor) => {
      const width = Math.min(
        initialViewBox.width * 8,
        Math.max(initialViewBox.width / 8, currentViewBox.width * factor),
      );
      const height = Math.min(
        initialViewBox.height * 8,
        Math.max(initialViewBox.height / 8, currentViewBox.height * (width / currentViewBox.width)),
      );
      const scaleX = width / currentViewBox.width;
      const scaleY = height / currentViewBox.height;
      applyViewBox({
        x: anchor.x - (anchor.x - currentViewBox.x) * scaleX,
        y: anchor.y - (anchor.y - currentViewBox.y) * scaleY,
        width,
        height,
      });
    };

    const pointAt = (event) => {
      const point = svg.createSVGPoint();
      point.x = event.clientX;
      point.y = event.clientY;
      return point.matrixTransform(svg.getScreenCTM().inverse());
    };

    const toolbar = document.createElement("div");
    toolbar.className = "calango-mermaid-toolbar";
    toolbar.setAttribute("role", "toolbar");
    toolbar.setAttribute("aria-label", "Controles do diagrama Mermaid");

    const selector = document.createElement("select");
    selector.className = "calango-mermaid-selector";
    selector.setAttribute("aria-label", "Selecionar pipeline ou bloco");
    selector.innerHTML = '<option value="">Todos os pipelines</option>';

    const nodes = Array.from(svg.querySelectorAll(".node, .cluster"));
    nodes.forEach((node, index) => {
      const label = node.querySelector(".nodeLabel, .cluster-label")
        || node.querySelector("text");
      const text = (label?.textContent || "").trim();
      if (!text) return;
      node.dataset.calangoMermaidIndex = String(index);
      const option = document.createElement("option");
      option.value = String(index);
      option.textContent = text;
      selector.append(option);
    });

    const button = (label, title, action) => {
      const element = document.createElement("button");
      element.type = "button";
      element.textContent = label;
      element.title = title;
      element.setAttribute("aria-label", title);
      element.addEventListener("click", action);
      return element;
    };

    toolbar.append(
      selector,
      button("−", "Diminuir zoom", () => {
        zoom(zoomStep, {
          x: currentViewBox.x + currentViewBox.width / 2,
          y: currentViewBox.y + currentViewBox.height / 2,
        });
      }),
      button("+", "Aumentar zoom", () => {
        zoom(1 / zoomStep, {
          x: currentViewBox.x + currentViewBox.width / 2,
          y: currentViewBox.y + currentViewBox.height / 2,
        });
      }),
      button("↺", "Restaurar diagrama", resetZoom),
    );

    diagram.insertBefore(toolbar, svg);
    diagram.classList.add("calango-mermaid-interactive");

    selector.addEventListener("change", () => {
      if (selected) selected.classList.remove("calango-mermaid-selected");
      selected = null;
      if (!selector.value) {
        resetZoom();
        return;
      }
      const node = nodes.find(
        (item) => item.dataset.calangoMermaidIndex === selector.value,
      );
      if (!node) return;
      selected = node;
      node.classList.add("calango-mermaid-selected");
      try {
        const box = node.getBBox();
        const padding = Math.max(box.width, box.height) * 0.25;
        applyViewBox({
          x: box.x - padding,
          y: box.y - padding,
          width: box.width + padding * 2,
          height: box.height + padding * 2,
        });
      } catch (error) {
        console.warn("Não foi possível ajustar o pipeline selecionado.", error);
      }
    });

    svg.addEventListener("pointerdown", (event) => {
      if (event.button !== 0) return;
      drag = {
        pointerId: event.pointerId,
        x: event.clientX,
        y: event.clientY,
        viewBox: { ...currentViewBox },
      };
      svg.setPointerCapture(event.pointerId);
    });

    svg.addEventListener("pointermove", (event) => {
      if (!drag || drag.pointerId !== event.pointerId) return;
      const bounds = svg.getBoundingClientRect();
      applyViewBox({
        ...drag.viewBox,
        x: drag.viewBox.x - ((event.clientX - drag.x) / bounds.width) * drag.viewBox.width,
        y: drag.viewBox.y - ((event.clientY - drag.y) / bounds.height) * drag.viewBox.height,
      });
    });

    const stopDrag = (event) => {
      if (!drag || drag.pointerId !== event.pointerId) return;
      drag = null;
    };
    svg.addEventListener("pointerup", stopDrag);
    svg.addEventListener("pointercancel", stopDrag);

    svg.addEventListener("wheel", (event) => {
      event.preventDefault();
      zoom(Math.exp(event.deltaY * 0.002), pointAt(event));
    }, { passive: false });

    svg.addEventListener("dblclick", resetZoom);

    nodes.forEach((node) => {
      node.setAttribute("tabindex", "0");
      node.setAttribute("role", "button");
      node.addEventListener("click", (event) => {
        event.stopPropagation();
        const index = node.dataset.calangoMermaidIndex;
        if (index === undefined) return;
        selector.value = index;
        selector.dispatchEvent(new Event("change"));
      });
      node.addEventListener("keydown", (event) => {
        if (event.key !== "Enter" && event.key !== " ") return;
        event.preventDefault();
        node.dispatchEvent(new Event("click"));
      });
    });
  }
})();
