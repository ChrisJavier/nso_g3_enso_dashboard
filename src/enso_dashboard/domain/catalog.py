from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class CantonCoverage:
    province_code: str
    province_name: str
    canton_code: str
    canton_name: str
    months: tuple[date, ...]
