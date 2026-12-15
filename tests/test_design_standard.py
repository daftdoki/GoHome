"""Tests for the copy of the design standard under static/design."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from gohome.design import FALLBACK_PALETTE, PALETTES

if TYPE_CHECKING:
    from flask.testing import FlaskClient

DESIGN = Path(__file__).parent.parent / "src" / "gohome" / "static" / "design"


def _version() -> str:
    data = json.loads((DESIGN / "palettes.json").read_text(encoding="utf-8"))
    version = data["version"]
    assert isinstance(version, str)
    return version


def test_every_css_and_js_file_carries_the_palettes_json_version() -> None:
    stamp = f"/* design-standards {_version()} */"
    files = sorted(p for folder in ("css", "js") for p in (DESIGN / folder).iterdir())
    assert files
    unstamped = [
        p.relative_to(DESIGN).as_posix()
        for p in files
        if not p.read_text(encoding="utf-8").startswith(stamp)
    ]
    assert unstamped == []


@pytest.mark.parametrize(
    "path",
    [
        "css/tokens.css",
        "css/pico-theme.css",
        "css/components.css",
        "js/picker-head.js",
        "js/picker.js",
    ],
)
def test_the_standard_is_served_under_static_design(
    client: FlaskClient, path: str
) -> None:
    response = client.get(f"/static/design/{path}")
    assert response.status_code == 200
    assert response.get_data(as_text=True).startswith("/* design-standards ")


def test_the_fallback_palette_is_one_the_standard_ships() -> None:
    assert FALLBACK_PALETTE in PALETTES
