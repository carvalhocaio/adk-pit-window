from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from astral import Observer

from .spray import Weather

DATA_SOURCE = "fictional_demo"
FARM_TIMEZONE = ZoneInfo("America/Cuiaba")
FARM_LOCATION = Observer(latitude=-15.56, longitude=-54.30)


@dataclass(frozen=True, slots=True)
class FieldReading:
    observed_at: datetime
    weather: Weather


def _at(hour: int, minute: int) -> datetime:
    return datetime(2026, 5, 20, hour, minute, tzinfo=FARM_TIMEZONE)


READINGS = {
    "A12": FieldReading(_at(8, 40), Weather(26, 65, 6)),
    "B07": FieldReading(_at(13, 30), Weather(32, 48, 7)),
    "C03": FieldReading(_at(15, 10), Weather(35, 30, 8)),
    "D15": FieldReading(_at(6, 5), Weather(19, 94, 1)),
}


def field_ids() -> list[str]:
    return sorted(READINGS)


def find_reading(field_id: str) -> FieldReading | None:
    return READINGS.get(field_id.strip().upper())
