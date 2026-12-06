from __future__ import annotations

from configparser import ConfigParser
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DashboardSettings:
    api_url: str
    sqlite_path: Path
    sqlite_url: str = ""


def load_settings(path: Path) -> DashboardSettings:
    path = path.expanduser().resolve()
    config = ConfigParser(interpolation=None)
    with path.open(encoding="utf-8-sig") as stream:
        config.read_file(stream)

    api_url = config["prediction"].get("api_url", "").strip()
    sqlite_path = config["data"]["sqlite_path"].strip()
    if not sqlite_path:
        raise ValueError("sqlite_path debe indicar la ruta de la base SQLite.")

    return DashboardSettings(
        api_url=api_url,
        sqlite_path=(path.parent / Path(sqlite_path).expanduser()).resolve(),
        sqlite_url=config["data"].get("sqlite_url", "").strip(),
    )
