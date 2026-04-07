from __future__ import annotations

"""Configuration loading for beginners.

Order of loading:
1) `.env` (secrets)
2) `config/settings.yaml` (app behavior)
"""

from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv


def load_settings(path: str = "config/settings.yaml") -> dict[str, Any]:
    # Load developer/local environment values before reading config.
    load_dotenv(dotenv_path=Path(".env"), override=False)
    config_path = Path(path)
    if not config_path.exists():
        raise FileNotFoundError(f"Missing config file: {config_path}")
    with config_path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)
