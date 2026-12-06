from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Market:
    name: str
    province_code: str
    province_name: str
    canton_code: str
    canton_name: str
    months: tuple[date, ...]


@dataclass(frozen=True)
class ForecastCatalog:
    product: str
    markets: tuple[Market, ...]
