from __future__ import annotations

from configparser import ConfigParser
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DashboardSettings:
    api_url: str
    model_config: Path
    sqlite_path: Path | None
    sqlite_url: str = ""


def load_settings(path: Path) -> DashboardSettings:
    path = path.expanduser().resolve()
    config = ConfigParser(interpolation=None)
    with path.open(encoding="utf-8-sig") as stream:
        config.read_file(stream)

    api_url = config["prediction"].get("api_url", "").strip()
    model_config = config["data"]["model_config"].strip()
    sqlite_path = config["data"].get("sqlite_path", "").strip()
    if not model_config:
        raise ValueError("model_config debe indicar la ruta de modeling.ini.")

    return DashboardSettings(
        api_url=api_url,
        model_config=(path.parent / Path(model_config).expanduser()).resolve(),
        sqlite_path=(path.parent / Path(sqlite_path).expanduser()).resolve() if sqlite_path else None,
        sqlite_url=config["data"].get("sqlite_url", "").strip(),
    )
