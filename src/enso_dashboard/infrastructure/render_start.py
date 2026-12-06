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

from enso_dashboard.infrastructure.repositories.sqlite_catalog import list_cantons, list_products
from enso_dashboard.infrastructure.settings import load_settings


def validate_catalog(database: Path) -> None:
    products = list_products(database)
    if not products:
        raise ValueError("La base no contiene productos.")
    list_cantons(database, products[0])


def download_sqlite(url: str, destination: Path) -> None:
    if urlsplit(url).scheme != "https":
        raise ValueError("sqlite_url debe usar HTTPS.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp = NamedTemporaryFile(dir=destination.parent, delete=False)
    staged = Path(temp.name)
    try:
        with temp:
            with urlopen(url, timeout=60) as response:
                copyfileobj(response, temp)
        validate_catalog(staged)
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
        raise SystemExit("Render: sqlite_path está vacío o tiene una ruta inválida.") from None
    except OSError:
        raise SystemExit("Render: no se pudo leer dashboard.ini.") from None

    if settings.sqlite_url:
        try:
            download_sqlite(settings.sqlite_url, settings.sqlite_path)
        except (OSError, HTTPException, SQLiteError, ValueError):
            raise SystemExit("Render: falló la descarga o validación del catálogo SQLite.") from None
    else:
        if not settings.sqlite_path.is_file():
            raise SystemExit(
                "Render: no existe el archivo SQLite. Configura sqlite_url para descargarlo."
            )
        try:
            validate_catalog(settings.sqlite_path)
        except (OSError, SQLiteError, ValueError):
            raise SystemExit("Render: la base SQLite no contiene un catálogo válido.") from None

    execv(executable, [
        executable, "-m", "streamlit", "run", "src/streamlit_app.py",
        "--server.address=0.0.0.0", f"--server.port={args.port}", "--",
        "--config", str(args.config),
    ])


if __name__ == "__main__":
    main()
