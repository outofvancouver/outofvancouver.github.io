"""Project paths and the settings from config.toml."""

import tomllib
from pathlib import Path

PROJECT_DIR = Path(__file__).parent.parent
DATA_DIR = PROJECT_DIR / "data"
SITE_DIR = PROJECT_DIR / "_site"


def load_config():
    return tomllib.loads((PROJECT_DIR / "config.toml").read_text(encoding="utf-8"))
