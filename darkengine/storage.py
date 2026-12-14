"""Save data as JSON in the user's data folder.

The folder follows each platform's convention::

    Windows   %APPDATA%\\<app name>
    macOS     ~/Library/Application Support/<app name>
    Linux     $XDG_DATA_HOME or ~/.local/share/<app name>

Example::

    save = Storage("my-game")
    data = save.load()
    data["best_time"] = 12.3
    save.save(data)
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def user_data_dir(app_name: str) -> Path:
    """The folder where ``app_name`` should keep its files on this system."""
    home = Path.home()
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or home / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        base = home / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or home / ".local" / "share")
    return base / app_name


class Storage:
    """A small dictionary persisted as JSON. Missing or damaged files read as ``{}``."""

    def __init__(self, app_name: str, filename: str = "save.json", folder: str | os.PathLike | None = None) -> None:
        self.path = Path(folder if folder is not None else user_data_dir(app_name)) / filename

    def load(self) -> dict:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def save(self, data: dict) -> bool:
        """Write ``data`` to disk, replacing the old file in one step. False if that failed."""
        temp = self.path.with_name(self.path.name + ".tmp")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temp.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
            temp.replace(self.path)
        except OSError:
            return False
        return True
