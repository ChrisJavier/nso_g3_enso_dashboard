"""Punto de entrada de Streamlit para el dashboard SIPA."""

from argparse import ArgumentParser
from configparser import Error as ConfigError
from pathlib import Path
from sqlite3 import Error as SQLiteError

import streamlit as st

from enso_dashboard.application.use_cases.request_prediction import RequestPrediction
from enso_dashboard.infrastructure.repositories.demo_prediction_gateway import (
    DemoPredictionGateway,
)
from enso_dashboard.infrastructure.repositories.prediction_api import PredictionAPI
from enso_dashboard.infrastructure.repositories.sqlite_catalog import load_catalog
from enso_dashboard.infrastructure.settings import load_settings
from enso_dashboard.presentation.views.forecast import render_forecast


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
        catalog = load_catalog(settings.model_config, settings.sqlite_path)
    except (OSError, SQLiteError, ConfigError, ValueError, KeyError):
        st.error(
            f"No se pudo cargar el catálogo. Revisa el archivo {config_path.name} "
            "y las rutas model_config y sqlite_path."
        )
        return
    api_url = settings.api_url
    gateway = PredictionAPI(api_url) if api_url else DemoPredictionGateway()
    render_forecast(RequestPrediction(gateway), catalog, demo=not api_url)


if __name__ == "__main__":
    main()
