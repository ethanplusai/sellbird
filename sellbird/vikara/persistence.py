"""Vikara Marketing OS — lightweight JSON file persistence.

Stores proposals, approvals, product registry overrides, and other Vikara
state as JSON files under the Sellbird data directory. Keep it simple:
one file per entity type, atomic writes.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any


def _vikara_data_dir() -> Path:
    """Return the Vikara data directory, creating it if needed."""
    # Prefer SELLBIRD_HOME, then a data/ folder next to the checkout,
    # then ~/.local/share/sellbird.
    home = os.environ.get("SELLBIRD_HOME")
    if home:
        d = Path(home) / "data" / "vikara"
    else:
        # Try the checkout's data/ folder first
        checkout = Path(__file__).resolve().parents[2] / "data"
        if checkout.exists():
            d = checkout / "vikara"
        else:
            d = Path.home() / ".local" / "share" / "sellbird" / "data" / "vikara"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _atomic_write(path: Path, data: Any) -> None:
    """Write JSON atomically via temp file + rename."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(data, f, indent=2, default=str)
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def read_json(name: str) -> Any:
    """Read a JSON file by name (without .json extension). Returns None if
    missing or unreadable."""
    path = _vikara_data_dir() / f"{name}.json"
    if not path.exists():
        return None
    try:
        with open(path) as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return None


def write_json(name: str, data: Any) -> None:
    """Write a JSON file by name (without .json extension)."""
    _atomic_write(_vikara_data_dir() / f"{name}.json", data)
