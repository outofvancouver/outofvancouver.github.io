"""Project paths and the settings from config.toml."""

import tomllib
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

PROJECT_DIR = Path(__file__).parent.parent
DATA_DIR = PROJECT_DIR / "data"
SITE_DIR = PROJECT_DIR / "_site"


def load_config():
    return tomllib.loads((PROJECT_DIR / "config.toml").read_text(encoding="utf-8"))


def local_today(config):
    """Today's date in the site's time zone, wherever the code runs."""
    return datetime.now(ZoneInfo(config["timezone"])).date()
