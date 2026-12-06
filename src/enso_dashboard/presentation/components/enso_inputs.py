from __future__ import annotations

from datetime import date

import streamlit as st

from enso_dashboard.domain.prediction import EnsoMonth, month_end, previous_month


def render_enso_inputs(origin: date, demo: bool) -> tuple[EnsoMonth, EnsoMonth] | None:
    st.subheader("Datos de El Niño")
    st.write(
        "Cada valor indica cuántos grados más cálido (+) o más frío (−) estuvo el mar "
        "respecto de su promedio. 0 °C indica que la temperatura coincidió con el promedio."
    )
    with st.expander("¿Qué significan Niño 1+2 y Niño 3.4?"):
        st.write(
            "**Niño 1+2** mide la anomalía cerca de las costas de Ecuador y Perú. "
            "**Niño 3.4** mide la anomalía en el Pacífico ecuatorial central."
        )
        st.write(
            "El modelo usa ambos índices de los dos meses anteriores al mes de corte. "
            "Por ejemplo, +0.4 °C indica cuatro décimas por encima del promedio. "
            "La fecha disponible es el día en que ya se conocían ambos valores."
        )
        st.markdown("[Mapa de regiones Niño de NOAA](https://www.cpc.ncep.noaa.gov/products/CDB/CDB_Archive_pdf/PDF/CDB.may2024.color.pdf#page=13)")
    if demo:
        source = st.radio("Cómo ingresar los datos", ("Usar ejemplo", "Ingresar valores"), horizontal=True)
        if source == "Usar ejemplo":
            recent, earlier = previous_month(origin), previous_month(origin, 2)
            sample = (
                EnsoMonth(recent, 0.4, 0.2, month_end(recent)),
                EnsoMonth(earlier, 0.3, 0.1, month_end(earlier)),
            )
            st.caption("Valores ficticios para probar la consulta.")
            st.table([
                {
                    "Mes": entry.month.strftime("%Y-%m"),
                    "Niño 1+2 (°C)": f"{entry.nino_1_2_c:+.2f}",
                    "Niño 3.4 (°C)": f"{entry.nino_3_4_c:+.2f}",
                    "Disponibles desde": entry.available_on.strftime("%d/%m/%Y"),
                }
                for entry in sample
            ])
            return sample

    st.caption("Usa los valores de la serie climática con la que se entrenó el modelo.")
    entries = []
    for lag in (1, 2):
        month = previous_month(origin, lag)
        st.markdown(f"**Mes de observación · {month:%Y-%m}**")
        left, middle, right = st.columns(3)
        nino_12 = left.number_input("Niño 1+2 (°C)", value=None, step=0.01, format="%.3f", key=f"n12-{month}")
        nino_34 = middle.number_input("Niño 3.4 (°C)", value=None, step=0.01, format="%.3f", key=f"n34-{month}")
        available = right.date_input(
            "Disponibles desde", value=None, min_value=month_end(month),
            max_value=month_end(origin), format="DD/MM/YYYY", key=f"available-{origin}-{month}",
            help="Si los índices se publicaron en fechas distintas, selecciona la más reciente.",
        )
        if nino_12 is not None and nino_34 is not None and available is not None:
            entries.append(EnsoMonth(month, nino_12, nino_34, available))
    if len(entries) == 2:
        return entries[0], entries[1]
    return None
