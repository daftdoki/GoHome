/* design-standards 0.2.0 */
// Applies the palette and mode before the first paint. Put it in <head>,
// before the first stylesheet: as a <script src>, or pasted inline.
// Order: a ?palette= or ?mode= query (this load only), then the user's saved
// choice, then a data-palette the page itself put on <html> (a server's
// default), then classy and the system's light or dark setting.
// data-mode-from on <html> records where the mode came from: query, saved or
// system; js/picker.js reads it.
(() => {
  const palettes = ["classy", "backdraft", "synthwave", "acid"];
  const modes = ["dark", "light"];
  /** @type {{ palette?: unknown, mode?: unknown }} */
  let saved = {};
  try {
    saved = JSON.parse(localStorage.getItem("design-standards") ?? "{}") ?? {};
  } catch {
    // no storage, or a broken value: use the defaults
  }
  const query = new URLSearchParams(location.search);
  /** @param {unknown} v @param {string[]} ok @returns {v is string} */
  const valid = (v, ok) => typeof v === "string" && ok.includes(v);
  const palette = [
    query.get("palette"),
    saved.palette,
    document.documentElement.dataset.palette,
  ].find((v) => valid(v, palettes));
  const [mode, modeFrom] = valid(query.get("mode"), modes)
    ? [query.get("mode"), "query"]
    : valid(saved.mode, modes)
      ? [saved.mode, "saved"]
      : [
          matchMedia("(prefers-color-scheme: light)").matches
            ? "light"
            : "dark",
          "system",
        ];
  Object.assign(document.documentElement.dataset, {
    palette: palette ?? "classy",
    mode,
    modeFrom,
  });
})();
