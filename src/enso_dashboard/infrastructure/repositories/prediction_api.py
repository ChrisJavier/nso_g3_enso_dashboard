import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from enso_dashboard.application.ports.prediction_gateway import PredictionUnavailable
from enso_dashboard.domain.prediction import Prediction, PredictionQuery


ERROR_MESSAGES = {
    "unsupported_series": "La API no tiene una serie para ese mercado y producto.",
    "insufficient_history": "Faltan datos históricos para pronosticar ese mes.",
    "model_not_available_for_cutoff": "No hay un modelo para esa variante y ese mes de corte.",
    "invalid_geography": "Revisa los códigos de provincia y cantón.",
    "invalid_enso": "Revisa las anomalías y fechas de disponibilidad de los dos meses.",
    "invalid_request": "Revisa los datos de la consulta.",
    "model_unavailable": "El modelo está temporalmente fuera de servicio. Intenta nuevamente.",
}


class PredictionAPI:
    def __init__(self, base_url: str):
        self.base_url = f"{base_url.rstrip('/')}/api/v1"

    def products(self) -> tuple[str, ...]:
        request = Request(f"{self.base_url}/products", headers={"Accept": "application/json"})
        try:
            with urlopen(request, timeout=12) as response:
                products = json.load(response)["products"]
            if not isinstance(products, list) or any(
                not isinstance(product, str) or not product.strip() for product in products
            ):
                raise ValueError("Invalid canonical product list.")
            return tuple(sorted(set(products), key=str.casefold))
        except (URLError, TimeoutError, OSError) as error:
            raise PredictionUnavailable("No se pudo consultar el catálogo de productos de la API.") from error
        except (ValueError, KeyError, TypeError) as error:
            raise PredictionUnavailable("La API devolvió un catálogo de productos con formato inesperado.") from error

    def predict(self, query: PredictionQuery) -> Prediction:
        payload = {
            "target_date": query.target.isoformat(),
            "province_code": query.province,
            "canton_code": query.canton,
            "product": query.product,
            "algorithm": query.algorithm,
        }
        if query.enso is not None:
            payload["enso"] = {
                f"lag_{index}": {
                    "month": entry.month.strftime("%Y-%m"),
                    "nino_1_2_c": entry.nino_1_2_c,
                    "nino_3_4_c": entry.nino_3_4_c,
                    "available_on": entry.available_on.isoformat(),
                }
                for index, entry in enumerate(query.enso, start=1)
            }
        request = Request(
            f"{self.base_url}/predictions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=12) as response:
                result = json.load(response)
            return Prediction(
                result["market_name"], result["predicted_price"], result["observed_price"],
                result["unit"], result["model_version"], result["training_end_month"],
                result["origin_month"], result["target_month"],
            )
        except HTTPError as error:
            try:
                code = json.load(error)["code"]
            except (ValueError, TypeError, KeyError):
                code = None
            raise PredictionUnavailable(
                ERROR_MESSAGES.get(code, f"No se pudo completar la consulta (HTTP {error.code}).")
            ) from error
        except (URLError, TimeoutError, OSError) as error:
            raise PredictionUnavailable("No se pudo conectar con la API de pronóstico.") from error
        except (ValueError, KeyError, TypeError) as error:
            raise PredictionUnavailable("La API devolvió una respuesta con formato inesperado.") from error
