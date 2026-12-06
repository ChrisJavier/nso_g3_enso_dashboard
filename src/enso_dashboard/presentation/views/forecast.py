from dataclasses import replace
from datetime import date

import streamlit as st

from enso_dashboard.application.ports.prediction_gateway import PredictionUnavailable
from enso_dashboard.application.use_cases.request_prediction import RequestPrediction
from enso_dashboard.domain.prediction import MARKETS, PredictionQuery
from enso_dashboard.presentation.components.enso_inputs import render_enso_inputs
from enso_dashboard.presentation.components.prediction_results import render_results


MONTHS = (
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
)
ALGORITHMS = {"Random Forest": "random_forest", "XGBoost": "xgboost"}


def render_forecast(request_prediction: RequestPrediction, demo: bool) -> None:
    st.title("Pronóstico mensual de precios")
    st.caption("Papa superchola · Mercado mayorista · Precio por kilogramo")
    if demo:
        st.info("Modo demostración. Los precios y los valores climáticos de ejemplo son simulados.")

    with st.container(border=True):
        st.subheader("Configura tu consulta")
        market = st.selectbox("Mercado", (*MARKETS, "Otro mercado (por código)"))
        if market in MARKETS:
            province, canton = MARKETS[market]
        else:
            left, right = st.columns(2)
            province = left.text_input("Código de provincia", max_chars=2, placeholder="17").strip()
            canton = right.text_input("Código de cantón", max_chars=4, placeholder="1701").strip()

        initial = date(2026, 11, 1) if demo else date.today()
        left, middle, right = st.columns(3)
        month = left.selectbox("Mes a pronosticar", range(1, 13), index=initial.month - 1,
                               format_func=lambda value: MONTHS[value - 1])
        year = middle.number_input("Año", min_value=1900, max_value=9999, value=initial.year, step=1)
        algorithm = right.selectbox(
            "Algoritmo", tuple(ALGORITHMS),
            help="La comparación usa el mismo algoritmo en ambas variantes.",
        )
        mode = st.radio(
            "Tipo de pronóstico", ("Sin ENSO", "Con ENSO", "Comparar ambas variantes"),
            index=2 if demo else 0, horizontal=True,
        )
        query = PredictionQuery(date(year, month, 1), province, canton, ALGORITHMS[algorithm])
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
            render_results(saved[1])
