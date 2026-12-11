"""Small, dependency-free helpers for reading .env files.

We avoid depending on ``python-dotenv`` so the project works even before the
full requirements are installed. Only simple ``KEY=VALUE`` lines are supported.
"""

from __future__ import annotations

import os
from pathlib import Path


def load_env_file(path: Path | str) -> None:
    """Load a .env file into ``os.environ`` without overwriting real env vars."""
    env_path = Path(path)
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value
