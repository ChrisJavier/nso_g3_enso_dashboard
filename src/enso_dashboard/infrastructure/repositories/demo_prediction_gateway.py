from enso_dashboard.domain.prediction import Prediction, PredictionQuery


class DemoPredictionGateway:
    """Precios ilustrativos para probar el flujo de interfaz."""

    def predict(self, query: PredictionQuery) -> Prediction:
        baseline = {"random_forest": 0.561, "xgboost": 0.574}[query.algorithm]
        adjustment = 0.0
        if query.enso is not None:
            adjustment = 0.03 + 0.01 * sum(
                (entry.nino_1_2_c / 4 + entry.nino_3_4_c / 4) for entry in query.enso
            )
        origin = query.origin.strftime("%Y-%m")
        return Prediction(
            f"Mercado de ejemplo · {query.canton_name}",
            round(baseline + adjustment, 3), 0.584, "USD/kg", "Demostración",
            origin, origin, query.target.strftime("%Y-%m"),
        )
