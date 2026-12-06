from typing import Protocol

from enso_dashboard.domain.prediction import Prediction, PredictionQuery


class PredictionUnavailable(Exception):
    """Error que puede mostrarse en la interfaz de consulta."""


class PredictionGateway(Protocol):
    def predict(self, query: PredictionQuery) -> Prediction: ...
