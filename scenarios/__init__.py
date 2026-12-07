"""Deterministic host-side scenarios for the boat midsem software."""

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
for _path in (_ROOT, _ROOT / "boat" / "pi", _ROOT / "ground"):
    _str = str(_path)
    if _path.is_dir() and _str not in sys.path:
        sys.path.insert(0, _str)
