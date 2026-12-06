"""Punto de entrada de Streamlit para el dashboard SIPA."""

from argparse import ArgumentParser
from configparser import Error as ConfigError
from functools import partial
from pathlib import Path
from sqlite3 import Error as SQLiteError

import streamlit as st

from enso_dashboard.application.ports.prediction_gateway import PredictionUnavailable
from enso_dashboard.application.use_cases.request_prediction import RequestPrediction
from enso_dashboard.domain.catalog import CantonCoverage
from enso_dashboard.infrastructure.repositories.demo_prediction_gateway import (
    DemoPredictionGateway,
)
from enso_dashboard.infrastructure.repositories.prediction_api import PredictionAPI
from enso_dashboard.infrastructure.repositories.sqlite_catalog import list_cantons, list_products
from enso_dashboard.infrastructure.settings import load_settings
from enso_dashboard.presentation.views.forecast import render_forecast


@st.cache_data(ttl=300, show_spinner=False)
def catalog_products(database: Path, api_url: str) -> tuple[str, ...]:
    if api_url:
        return PredictionAPI(api_url).products()
    return list_products(database)


@st.cache_data(ttl=300, show_spinner=False)
def catalog_cantons(database: Path, product: str) -> tuple[CantonCoverage, ...]:
    try:
        return list_cantons(database, product)
    except (SQLiteError, OSError, ValueError) as error:
        raise PredictionUnavailable("No se pudo leer la cobertura de precios de la base SQLite.") from error


def main() -> None:
    st.set_page_config(page_title="Pronóstico mayorista | SIPA", layout="wide")
    parser = ArgumentParser()
    parser.add_argument(
        "--config", type=Path,
        default=Path(__file__).resolve().parents[1] / "config" / "dashboard.ini",
    )
    config_path = parser.parse_args().config
    try:
        settings = load_settings(config_path)
    except (OSError, SQLiteError, ConfigError, ValueError, KeyError):
        st.error(
            f"No se pudo leer la configuración. Revisa {config_path.name} y la ruta sqlite_path."
        )
        return
    api_url = settings.api_url
    try:
        with st.spinner("Cargando productos…"):
            products = catalog_products(settings.sqlite_path, api_url)
    except PredictionUnavailable as error:
        st.error(str(error))
        st.button("Reintentar")
        return
    except (SQLiteError, OSError, ValueError):
        st.error("No se pudo cargar el catálogo de productos de la base SQLite.")
        return
    gateway = PredictionAPI(api_url) if api_url else DemoPredictionGateway()
    render_forecast(
        RequestPrediction(gateway), products, partial(catalog_cantons, settings.sqlite_path),
        demo=not api_url,
    )


if __name__ == "__main__":
    main()
