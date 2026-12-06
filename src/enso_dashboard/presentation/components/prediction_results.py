from __future__ import annotations

import streamlit as st

from enso_dashboard.domain.prediction import Prediction
from enso_dashboard.presentation.components.purchase_estimate import render_purchase_estimate


def render_results(outcomes: dict[str, Prediction | str], product: str) -> None:
    st.subheader("Resultados")
    predictions = {label: value for label, value in outcomes.items() if isinstance(value, Prediction)}
    first = next(iter(predictions.values()), None)
    if first is not None:
        st.caption(f"{product} · Mercado de referencia {first.market} · Mes objetivo {first.target} · Corte {first.origin}")

    columns = st.columns(len(outcomes) + (1 if first is not None else 0))
    for column, (label, outcome) in zip(columns, outcomes.items()):
        with column:
            if isinstance(outcome, str):
                st.warning(f"{label} · {outcome}")
                continue
            st.metric(label, f"{outcome.price:.3f} {outcome.unit}", border=True)
            if outcome.observed is not None:
                st.caption(f"Error absoluto · {abs(outcome.price - outcome.observed):.3f} {outcome.unit}")

    if first is not None:
        observed = next((result.observed for result in predictions.values() if result.observed is not None), None)
        columns[-1].metric(
            "Precio observado",
            f"{observed:.3f} {first.unit}" if observed is not None else "Sin registro",
            border=True,
        )
    if len(predictions) == 2:
        difference = predictions["Con ENSO"].price - predictions["Sin ENSO"].price
        st.caption(f"Diferencia del pronóstico con ENSO frente al pronóstico sin ENSO · {difference:+.3f} {first.unit}")

    if predictions:
        render_purchase_estimate(predictions)
        with st.expander("Detalles del modelo"):
            st.table([
                {
                    "Variante": label,
                    "Versión": result.model_version,
                    "Fin del entrenamiento": result.training_end,
                    "Mes de corte": result.origin,
                }
                for label, result in predictions.items()
            ])
