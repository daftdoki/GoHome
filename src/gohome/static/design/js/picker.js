/* design-standards 0.2.0 */
// Wires every [data-picker] control. Its buttons carry data-palette="NAME"
// or data-mode="dark|light|system". A click sets the attribute on <html>,
// saves the choice in localStorage under "design-standards", and moves
// aria-pressed. "system" forgets the saved mode, so the page follows the
// system setting again, live. Needs js/picker-head.js in <head>; load this
// one with <script src defer>.
(() => {
  const key = "design-standards";
  const root = document.documentElement;
  const light = matchMedia("(prefers-color-scheme: light)");

  /** @returns {{ palette?: string, mode?: string }} */
  const load = () => {
    try {
      const v = JSON.parse(localStorage.getItem(key) ?? "{}");
      return v && typeof v === "object" ? v : {};
    } catch {
      return {};
    }
  };
  /** @param {{ palette?: string, mode?: string }} v */
  const save = (v) => {
    try {
      localStorage.setItem(key, JSON.stringify(v));
    } catch {
      // storage refused: the choice lasts for this page only
    }
  };

  // A head script pasted before data-mode-from existed leaves it unset: work it out the same way.
  if (!root.dataset.modeFrom) {
    const q = new URLSearchParams(location.search).get("mode");
    root.dataset.modeFrom =
      q === "dark" || q === "light"
        ? "query"
        : load().mode
          ? "saved"
          : "system";
  }

  const sync = () => {
    const mode =
      root.dataset.modeFrom === "system" ? "system" : root.dataset.mode;
    for (const b of document.querySelectorAll("[data-picker] button")) {
      if (!(b instanceof HTMLElement)) continue;
      const on = b.dataset.palette
        ? b.dataset.palette === root.dataset.palette
        : b.dataset.mode === mode;
      b.setAttribute("aria-pressed", String(on));
    }
  };

  document.addEventListener("click", (e) => {
    const b =
      e.target instanceof Element
        ? e.target.closest("[data-picker] button")
        : null;
    if (!(b instanceof HTMLElement)) return;
    const saved = load();
    const { palette, mode } = b.dataset;
    if (palette) {
      root.dataset.palette = saved.palette = palette;
    } else if (mode === "system") {
      delete saved.mode;
      root.dataset.modeFrom = "system";
      root.dataset.mode = light.matches ? "light" : "dark";
    } else if (mode) {
      root.dataset.mode = saved.mode = mode;
      root.dataset.modeFrom = "saved";
    } else return;
    save(saved);
    sync();
  });

  light.addEventListener("change", () => {
    // another tab may have saved a mode since this page loaded
    if (root.dataset.modeFrom !== "system" || load().mode) return;
    root.dataset.mode = light.matches ? "light" : "dark";
    sync();
  });

  sync();
})();
