from dataclasses import dataclass
from enum import StrEnum
from math import atan, sqrt

MIN_DELTA_T = 2.0
IDEAL_MAX_DELTA_T = 8.0
MAX_DELTA_T = 10.0
MIN_WIND_KMH = 3.0
MAX_WIND_KMH = 10.0


class Verdict(StrEnum):
    GO = "go"
    CAUTION = "caution"
    NO_GO = "no_go"


@dataclass(frozen=True, slots=True)
class Weather:
    temperature_c: float
    relative_humidity_pct: float
    wind_speed_kmh: float

    def __post_init__(self) -> None:
        if not -20 <= self.temperature_c <= 50:
            raise ValueError("temperature_c must be between -20 and 50")
        if not 5 <= self.relative_humidity_pct <= 99:
            raise ValueError("relative_humidity_pct must be between 5 and 99")
        if self.wind_speed_kmh < 0:
            raise ValueError("wind_speed_kmh must not be negative")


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


def assess(weather: Weather) -> SprayAssessment:
    delta_t = round(
        weather.temperature_c
        - wet_bulb_c(weather.temperature_c, weather.relative_humidity_pct),
        1,
    )
    blockers: list[str] = []
    warnings: list[str] = []

    if delta_t < MIN_DELTA_T:
        blockers.append("delta_t_too_low")
    elif delta_t > MAX_DELTA_T:
        blockers.append("delta_t_too_high")
    elif delta_t > IDEAL_MAX_DELTA_T:
        warnings.append("delta_t_marginal")

    if weather.wind_speed_kmh < MIN_WIND_KMH:
        blockers.append("wind_too_low")
    elif weather.wind_speed_kmh > MAX_WIND_KMH:
        blockers.append("wind_too_high")

    if blockers:
        verdict = Verdict.NO_GO
    elif warnings:
        verdict = Verdict.CAUTION
    else:
        verdict = Verdict.GO

    return SprayAssessment(verdict, delta_t, tuple(blockers + warnings))
