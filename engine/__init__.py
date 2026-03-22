"""
Core package for the sports betting analytics engine.

This module exposes a couple of convenience helpers that are re-used across the
engine (path discovery + optional dotenv loading).  The heavy lifting lives in
the `data` and `models` submodules.
"""
from __future__ import annotations

from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


def load_dotenv_if_available() -> None:
    """Lazily load environment variables from the project-level .env file."""
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        return

    try:
        from dotenv import load_dotenv  # type: ignore
    except ModuleNotFoundError:
        # Avoid raising if python-dotenv is not installed.  The rest of the
        # system can still rely on OS-level environment variables.
        for line in env_path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())
        return

    load_dotenv(env_path)


__all__ = ["BASE_DIR", "DATA_DIR", "load_dotenv_if_available"]
