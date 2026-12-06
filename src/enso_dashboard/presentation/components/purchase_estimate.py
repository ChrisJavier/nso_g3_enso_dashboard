import streamlit as st

from enso_dashboard.domain.prediction import Prediction
from enso_dashboard.domain.purchase import purchase_total_usd, quantity_in_kg


def render_purchase_estimate(predictions: dict[str, Prediction]) -> None:
    st.markdown("#### Costo estimado de compra")
    amount, unit = st.columns(2)
    quantity = amount.number_input(
        "Cantidad a comprar", min_value=0.01, value=1.0, step=0.01, format="%.2f",
    )
    unit_name = unit.selectbox("Unidad", ("Kilogramos (kg)", "Quintales (100 lb)"))
    quintals = unit_name == "Quintales (100 lb)"
    kilograms = quantity_in_kg(quantity, quintals=quintals)
    if quintals:
        st.caption(f"Peso equivalente · {kilograms:,.3f} kg")

    for column, (variant, prediction) in zip(st.columns(len(predictions)), predictions.items()):
        total = purchase_total_usd(prediction.price, kilograms)
        column.metric(f"Total · {variant}", f"USD {total}", border=True)
