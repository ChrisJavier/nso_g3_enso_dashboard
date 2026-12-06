from collections.abc import Callable
from dataclasses import replace

import streamlit as st

from enso_dashboard.application.ports.prediction_gateway import PredictionUnavailable
from enso_dashboard.application.use_cases.request_prediction import RequestPrediction
from enso_dashboard.domain.catalog import CantonCoverage
from enso_dashboard.domain.prediction import PredictionQuery
from enso_dashboard.presentation.components.enso_inputs import render_enso_inputs
from enso_dashboard.presentation.components.prediction_results import render_results


MONTHS = (
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
)
ALGORITHMS = {"Random Forest": "random_forest", "XGBoost": "xgboost"}


def render_forecast(
    request_prediction: RequestPrediction,
    products: tuple[str, ...],
    get_cantons: Callable[[str], tuple[CantonCoverage, ...]],
    demo: bool,
) -> None:
    st.title("Pronóstico mensual de precios")
    st.caption("Mercados SIPA · Precio por kilogramo")
    if not products:
        st.warning("El catálogo no contiene productos disponibles.")
        return
    if demo:
        st.info("Modo demostración. Los precios y los valores climáticos de ejemplo son simulados.")

    with st.container(border=True):
        st.subheader("Configura tu consulta")
        product = st.selectbox("Producto", products, index=None, placeholder="Busca un producto")
        if product is None:
            return
        try:
            cantons = get_cantons(product)
        except PredictionUnavailable as error:
            st.error(str(error))
            return
        if not cantons:
            st.info("La base SQLite del dashboard no tiene cobertura de precios para este producto.")
            return
        canton = st.selectbox(
            "Cantón", cantons,
            format_func=lambda option: f"{option.canton_name} · {option.province_name}",
            help="La API elige el mercado de referencia según el producto, el cantón y el mes de corte.",
        )
        left, middle, right = st.columns(3)
        years = tuple(sorted({month.year for month in canton.months}, reverse=True))
        year = left.selectbox("Año a pronosticar", years)
        months = tuple(month for month in reversed(canton.months) if month.year == year)
        target = middle.selectbox(
            "Mes a pronosticar", months, format_func=lambda month: MONTHS[month.month - 1],
            help="Los meses se basan en la cobertura de precios. La API verifica si existe un modelo para el corte.",
        )
        algorithm = right.selectbox(
            "Algoritmo", tuple(ALGORITHMS),
            help="La comparación usa el mismo algoritmo en ambas variantes.",
        )
        mode = st.radio(
            "Tipo de pronóstico", ("Sin ENSO", "Con ENSO", "Comparar ambas variantes"),
            index=2 if demo else 0, horizontal=True,
        )
        query = PredictionQuery(
            target, canton.province_code, canton.canton_code, ALGORITHMS[algorithm],
            product, canton.canton_name,
        )
        st.caption(f"Mes de corte · {MONTHS[query.origin.month - 1]} de {query.origin.year}")

    enso = None
    if mode != "Sin ENSO":
        with st.container(border=True):
            enso = render_enso_inputs(query.origin, demo)
        if enso is None:
            st.caption("Completa las dos anomalías y la fecha de disponibilidad para cada mes.")

    requests = {}
    if mode != "Con ENSO":
        requests["Sin ENSO"] = query
    if mode != "Sin ENSO" and enso is not None:
        requests["Con ENSO"] = replace(query, enso=enso)

    signature = (mode, tuple(requests.items()))
    if st.button(
        "Solicitar pronóstico", type="primary",
        disabled=mode != "Sin ENSO" and enso is None,
    ):
        outcomes = {}
        with st.spinner("Consultando pronóstico…"):
            for label, prediction_query in requests.items():
                try:
                    outcomes[label] = request_prediction.execute(prediction_query)
                except (ValueError, PredictionUnavailable) as error:
                    outcomes[label] = str(error)
        st.session_state["forecast_response"] = (signature, outcomes)

    saved = st.session_state.get("forecast_response")
    if saved is not None and saved[0] == signature:
        with st.container(border=True):
            render_results(saved[1], product)
