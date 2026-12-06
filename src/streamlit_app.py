"""Punto de entrada de Streamlit para el dashboard SIPA."""

from os import getenv

import streamlit as st

from enso_dashboard.application.use_cases.request_prediction import RequestPrediction
from enso_dashboard.infrastructure.repositories.demo_prediction_gateway import (
    DemoPredictionGateway,
)
from enso_dashboard.infrastructure.repositories.prediction_api import PredictionAPI
from enso_dashboard.presentation.views.forecast import render_forecast


def main() -> None:
    st.set_page_config(page_title="Pronóstico mayorista | SIPA", layout="wide")
    api_url = getenv("PREDICTION_API_URL", "").strip()
    gateway = PredictionAPI(api_url) if api_url else DemoPredictionGateway()
    render_forecast(RequestPrediction(gateway), demo=not api_url)


if __name__ == "__main__":
    main()
