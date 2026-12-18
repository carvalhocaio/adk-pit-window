from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta

from astral import Observer

from .inversion import has_inversion_risk
from .nasa_power import AirSample
from .spray import has_suitable_air

DAYTIME_HOURS = range(6, 18)


@dataclass(frozen=True, slots=True)
class TypicalHour:
    hour: int
    suitable_air_pct: int
    inversion_risk: bool


def typical_hours(
    samples: Iterable[AirSample], reference_day: datetime, location: Observer
) -> list[TypicalHour]:
    by_hour: dict[int, list[bool]] = defaultdict(list)
    for sample in samples:
        by_hour[sample.hour].append(
            has_suitable_air(sample.temperature_c, sample.relative_humidity_pct)
        )
    return [
        TypicalHour(
            hour=hour,
            suitable_air_pct=round(100 * sum(by_hour[hour]) / len(by_hour[hour])),
            inversion_risk=_hour_has_inversion_risk(reference_day, hour, location),
        )
        for hour in DAYTIME_HOURS
        if by_hour[hour]
    ]


def _hour_has_inversion_risk(day: datetime, hour: int, location: Observer) -> bool:
    start = day.replace(hour=hour, minute=0, second=0, microsecond=0)
    end = start + timedelta(minutes=59)
    return has_inversion_risk(start, location) or has_inversion_risk(end, location)
