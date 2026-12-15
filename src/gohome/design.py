"""The design standard's palettes, read from its copy in static/design.

``scripts/update_design_standard.py`` copies the standard, with its
``palettes.json``, into ``static/design/``.
"""

from __future__ import annotations

import json
from pathlib import Path

_PALETTES_JSON = Path(__file__).parent / "static" / "design" / "palettes.json"


def _read_palettes() -> tuple[str, ...]:
    data = json.loads(_PALETTES_JSON.read_text(encoding="utf-8"))
    return tuple(str(name) for name in data["palettes"])


PALETTES: tuple[str, ...] = _read_palettes()
"""The palette names the standard ships, in its order."""

FALLBACK_PALETTE = "classy"
"""The palette used when the configured one is not in :data:`PALETTES`."""
