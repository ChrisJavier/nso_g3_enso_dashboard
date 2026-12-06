"""Prepara el catálogo SQLite y arranca Streamlit en Render."""

from argparse import ArgumentParser
from configparser import Error as ConfigError
from http.client import HTTPException
from os import execv
from pathlib import Path
from shutil import copyfileobj
from sqlite3 import Error as SQLiteError
from sys import executable
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit
from urllib.request import urlopen

from enso_dashboard.infrastructure.repositories.sqlite_catalog import load_catalog
from enso_dashboard.infrastructure.settings import load_settings


def download_sqlite(url: str, destination: Path, model_config: Path) -> None:
    if urlsplit(url).scheme != "https":
        raise ValueError("sqlite_url debe usar HTTPS.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp = NamedTemporaryFile(dir=destination.parent, delete=False)
    staged = Path(temp.name)
    try:
        with temp:
            with urlopen(url, timeout=60) as response:
                copyfileobj(response, temp)
        if not load_catalog(model_config, staged).markets:
            raise ValueError("La base descargada no contiene mercados configurados.")
        staged.replace(destination)
    finally:
        staged.unlink(missing_ok=True)


def main() -> None:
    parser = ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--port", type=int, required=True)
    args = parser.parse_args()
    try:
        settings = load_settings(args.config)
    except FileNotFoundError:
        raise SystemExit(
            "Render: falta dashboard.ini. Agrégalo en Environment → Secret Files."
        ) from None
    except KeyError as error:
        raise SystemExit(f"Render: falta {error.args[0]} en dashboard.ini.") from None
    except (ConfigError, UnicodeError):
        raise SystemExit(
            "Render: dashboard.ini debe ser un INI en UTF-8 con secciones [prediction] y [data]."
        ) from None
    except ValueError:
        raise SystemExit("Render: model_config está vacío o tiene una ruta inválida.") from None
    except OSError:
        raise SystemExit("Render: no se pudo leer dashboard.ini.") from None

    if settings.sqlite_url:
        if settings.sqlite_path is None:
            raise SystemExit("Render: define sqlite_path para guardar la base descargada.")
        try:
            download_sqlite(settings.sqlite_url, settings.sqlite_path, settings.model_config)
        except (OSError, HTTPException, SQLiteError, ConfigError, KeyError, ValueError):
            raise SystemExit("Render: falló la descarga o validación del catálogo SQLite.") from None
    else:
        try:
            if not load_catalog(settings.model_config, settings.sqlite_path).markets:
                raise ValueError("El catálogo no contiene mercados configurados.")
        except (OSError, SQLiteError, ConfigError, KeyError, ValueError):
            raise SystemExit("Render: revisa modeling.ini y la ruta del catálogo SQLite.") from None

    execv(executable, [
        executable, "-m", "streamlit", "run", "src/streamlit_app.py",
        "--server.address=0.0.0.0", f"--server.port={args.port}", "--",
        "--config", str(args.config),
    ])


if __name__ == "__main__":
    main()
