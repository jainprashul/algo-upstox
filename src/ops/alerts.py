from __future__ import annotations

"""Operational helpers: append alerts and read kill-switch status."""

from datetime import datetime
from pathlib import Path


class Alerts:
    def __init__(self, alerts_file: str, kill_switch_file: str) -> None:
        self.alerts_file = Path(alerts_file)
        self.kill_switch_file = Path(kill_switch_file)
        self.alerts_file.parent.mkdir(parents=True, exist_ok=True)
        self.kill_switch_file.parent.mkdir(parents=True, exist_ok=True)

    def log(self, message: str) -> None:
        line = f"{datetime.now().isoformat()} | {message}\n"
        with self.alerts_file.open("a", encoding="utf-8") as f:
            f.write(line)

    def kill_switch_active(self) -> bool:
        return self.kill_switch_file.exists()
