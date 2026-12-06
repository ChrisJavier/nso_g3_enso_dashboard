from enso_dashboard.application.ports.prediction_gateway import PredictionGateway
from enso_dashboard.domain.prediction import Prediction, PredictionQuery


class RequestPrediction:
    def __init__(self, gateway: PredictionGateway):
        self.gateway = gateway

    def execute(self, query: PredictionQuery) -> Prediction:
        query.validate()
        return self.gateway.predict(query)
