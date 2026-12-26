#!/usr/bin/env python3
"""Thicket launcher — the one-command entry point.

    python thicket.py            # the console (GUI)
    python thicket.py --dry-run  # readiness report, no GUI
    python thicket.py --ingest DIR --vault DIR   # headless batch

Every mode and flag is owned by ``thicket.cli``; this file only finds
the package and defers.

Dependencies live in one venv, <AI_ROOT>/runtime/thicket-venv
(AI_ROOT = $THICKET_AI_ROOT, default /mnt/AI), which
scripts/bootstrap_sources.sh builds; it also writes the
<AI_ROOT>/tools/bin/thicket and ~/.local/bin/thicket launchers.
"""

import sys
from pathlib import Path

# The in-tree package resolves when invoked by path or from another
# directory (sys.path[0] usually covers this; embedded interpreters may
# not set it).
sys.path.insert(0, str(Path(__file__).resolve().parent))

from thicket.cli import main

if __name__ == "__main__":
    sys.exit(main())
