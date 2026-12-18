from enum import StrEnum
from math import atan, sqrt
from typing import Annotated

from pydantic import Field
from pydantic.dataclasses import dataclass

MIN_DELTA_T = 2.0
MAX_DELTA_T = 10.0
MIN_WIND_KMH = 3.0
MAX_WIND_KMH = 10.0
MAX_TEMPERATURE_C = 30.0
MIN_RELATIVE_HUMIDITY_PCT = 50.0

NOT_ASSESSED = (
    "thermal_inversion",
    "rain_forecast",
    "product_label",
    "buffer_zone",
)


class Verdict(StrEnum):
    GO = "go"
    CAUTION = "caution"
    NO_GO = "no_go"


@dataclass(frozen=True, slots=True)
class Weather:
    temperature_c: Annotated[float, Field(ge=-20, le=50)]
    relative_humidity_pct: Annotated[float, Field(ge=5, le=99)]
    wind_speed_kmh: Annotated[float, Field(ge=0, le=150)]


@dataclass(frozen=True, slots=True)
class SprayAssessment:
    verdict: Verdict
    delta_t_c: float
    reasons: tuple[str, ...]


def wet_bulb_c(temperature_c: float, relative_humidity_pct: float) -> float:
    """Stull (2011) approximation at sea-level pressure."""
    t, rh = temperature_c, relative_humidity_pct
    return (
        t * atan(0.151977 * sqrt(rh + 8.313659))
        + atan(t + rh)
        - atan(rh - 1.676331)
        + 0.00391838 * rh**1.5 * atan(0.023101 * rh)
        - 4.686035
    )


def delta_t_c(temperature_c: float, relative_humidity_pct: float) -> float:
    humidity = min(max(relative_humidity_pct, 5), 99)
    return round(temperature_c - wet_bulb_c(temperature_c, humidity), 1)


def has_suitable_air(temperature_c: float, relative_humidity_pct: float) -> bool:
    return (
        MIN_DELTA_T <= delta_t_c(temperature_c, relative_humidity_pct) <= MAX_DELTA_T
        and temperature_c <= MAX_TEMPERATURE_C
        and relative_humidity_pct >= MIN_RELATIVE_HUMIDITY_PCT
    )


def assess(weather: Weather, *, inversion_risk: bool) -> SprayAssessment:
    delta_t = delta_t_c(weather.temperature_c, weather.relative_humidity_pct)
    blockers: list[str] = []
    warnings: list[str] = []

    if delta_t < MIN_DELTA_T:
        blockers.append("delta_t_too_low")
    elif delta_t > MAX_DELTA_T:
        blockers.append("delta_t_too_high")

    if weather.wind_speed_kmh < MIN_WIND_KMH:
        blockers.append("wind_too_low")
    elif weather.wind_speed_kmh > MAX_WIND_KMH:
        blockers.append("wind_too_high")

    if weather.temperature_c > MAX_TEMPERATURE_C:
        warnings.append("temperature_too_high")
    if weather.relative_humidity_pct < MIN_RELATIVE_HUMIDITY_PCT:
        warnings.append("humidity_too_low")
    if inversion_risk:
        warnings.append("inversion_risk")

    if blockers:
        verdict = Verdict.NO_GO
    elif warnings:
        verdict = Verdict.CAUTION
    else:
        verdict = Verdict.GO

    return SprayAssessment(verdict, delta_t, tuple(blockers + warnings))
