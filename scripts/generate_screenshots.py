"""Generate screenshots of the root page in each palette and mode.

This script starts a local GoHome server using the sample configuration,
then uses Playwright to capture the root page in every palette the
design standard ships, in dark and light mode. It picks each one with the
standard's ``?palette=`` and ``?mode=`` query, which applies to one load
and saves nothing. Screenshots are saved to ``docs/screenshots/`` as
``PALETTE-MODE.png`` for use in README.md.

Usage::

    uv sync --extra screenshots
    uv run playwright install webkit
    uv run python scripts/generate_screenshots.py
"""

from __future__ import annotations

import threading
from pathlib import Path

from playwright.sync_api import ViewportSize, sync_playwright
from werkzeug.serving import make_server

from gohome import create_app
from gohome.design import PALETTES

REPO_ROOT = Path(__file__).parent.parent
SAMPLE_CONFIG = str(REPO_ROOT / "sample_config")
OUTPUT_DIR = REPO_ROOT / "docs" / "screenshots"
MODES = ("light", "dark")
VIEWPORT: ViewportSize = {"width": 1280, "height": 900}


def main() -> None:
    """Start a server on a free port, capture every screenshot, shut down."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    server = make_server("127.0.0.1", 0, create_app(SAMPLE_CONFIG), threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{server.server_port}"
    try:
        with sync_playwright() as pw:
            browser = pw.webkit.launch()
            page = browser.new_page(viewport=VIEWPORT)
            for palette in PALETTES:
                for mode in MODES:
                    path = OUTPUT_DIR / f"{palette}-{mode}.png"
                    print(f"  Capturing {path.name}")
                    page.goto(f"{base_url}/?palette={palette}&mode={mode}")
                    page.evaluate("document.fonts.ready")
                    page.screenshot(path=str(path))
            browser.close()
    finally:
        server.shutdown()
        thread.join()
    print(f"Wrote {len(PALETTES) * len(MODES)} screenshots to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
