from __future__ import annotations

from calendar import monthrange
from dataclasses import dataclass
from datetime import date
from math import isfinite
import re


MARKETS = {"Quito MMQ-EP": ("17", "1701"), "Guayaquil - TTV": ("09", "0901")}


def previous_month(month: date, count: int = 1) -> date:
    year, index = divmod(month.year * 12 + month.month - 1 - count, 12)
    return date(year, index + 1, 1)


def month_end(month: date) -> date:
    return month.replace(day=monthrange(month.year, month.month)[1])


@dataclass(frozen=True)
class EnsoMonth:
    month: date
    nino_1_2_c: float
    nino_3_4_c: float
    available_on: date


@dataclass(frozen=True)
class PredictionQuery:
    target: date
    province: str
    canton: str
    algorithm: str
    enso: tuple[EnsoMonth, EnsoMonth] | None = None

    @property
    def origin(self) -> date:
        return previous_month(self.target)

    def validate(self) -> None:
        if not re.fullmatch(r"[0-9]{2}", self.province) or not re.fullmatch(
            r"[0-9]{4}", self.canton
        ) or not self.canton.startswith(self.province):
            raise ValueError("Ingresa un código provincial de dos dígitos y un cantón de cuatro que empiece con ese código.")
        if self.enso is None:
            return
        for index, entry in enumerate(self.enso, start=1):
            expected = previous_month(self.origin, index)
            if entry.month != expected:
                raise ValueError("Revisa los meses que corresponden a los dos rezagos.")
            if not all(isfinite(value) for value in (entry.nino_1_2_c, entry.nino_3_4_c)):
                raise ValueError("Ingresa un número válido para cada anomalía.")
            if not month_end(expected) <= entry.available_on <= month_end(self.origin):
                raise ValueError(
                    f"La fecha de disponibilidad de {expected:%Y-%m} debe estar entre "
                    f"{month_end(expected):%d/%m/%Y} y {month_end(self.origin):%d/%m/%Y}."
                )


@dataclass(frozen=True)
class Prediction:
    market: str
    price: float
    observed: float | None
    unit: str
    model_version: str
    training_end: str
    origin: str
    target: str
