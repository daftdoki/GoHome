"""Copy the design standard into src/gohome/static/design at a git ref.

Usage::

    uv run python scripts/update_design_standard.py REF [--from PATH]

REF is a tag or commit in the design-standards repository at PATH (default
``../design-standards``, beside this checkout). The script replaces
``src/gohome/static/design/`` with the standard's shipped files at REF. After
an upgrade, follow the Migrating steps in the standard's CHANGELOG.md.
"""

from __future__ import annotations

import argparse
import io
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent
DESIGN = REPO_ROOT / "src" / "gohome" / "static" / "design"
SHIPPED = ["css", "js", "fonts", "vendor", "palettes.json", "LICENSE"]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("ref", help="tag or commit in design-standards")
    parser.add_argument(
        "--from",
        dest="source",
        type=Path,
        default=REPO_ROOT.parent / "design-standards",
        help="the design-standards checkout (default: ../design-standards)",
    )
    args = parser.parse_args(argv)

    archive = subprocess.run(
        ["git", "-C", str(args.source), "archive", args.ref, *SHIPPED],
        check=True,
        capture_output=True,
    ).stdout

    # Extract beside the old copy, then swap, so a failure leaves it intact.
    with tempfile.TemporaryDirectory(dir=DESIGN.parent) as tmp:
        staged = Path(tmp) / "design"
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            tar.extractall(staged, filter="data")
        if DESIGN.exists():
            shutil.rmtree(DESIGN)
        staged.rename(DESIGN)

    print(f"Copied design-standards {args.ref} into {DESIGN.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
