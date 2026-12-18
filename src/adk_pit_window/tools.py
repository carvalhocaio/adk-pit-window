from dataclasses import asdict
from datetime import datetime
from typing import Any

from pydantic import ValidationError

from .fields import (
    DATA_SOURCE,
    FARM_LOCATION,
    FARM_TIMEZONE,
    field_ids,
    find_reading,
)
from .inversion import has_inversion_risk
from .spray import NOT_ASSESSED, Weather, assess


def _success(weather: Weather, moment: datetime) -> dict[str, Any]:
    assessment = assess(
        weather, inversion_risk=has_inversion_risk(moment, FARM_LOCATION)
    )
    return {
        "status": "success",
        "verdict": assessment.verdict.value,
        "delta_t_c": assessment.delta_t_c,
        "reasons": list(assessment.reasons),
        "weather": asdict(weather),
        "not_assessed": list(NOT_ASSESSED),
    }


def _error(message: str) -> dict[str, Any]:
    return {"status": "error", "error_message": message}


def _farm_now() -> datetime:
    return datetime.now(FARM_TIMEZONE)


def _resolve_moment(local_time: str | None) -> datetime:
    now = _farm_now()
    if local_time is None:
        return now
    parsed = datetime.strptime(local_time, "%H:%M")
    return now.replace(hour=parsed.hour, minute=parsed.minute, second=0, microsecond=0)


def list_fields() -> dict[str, Any]:
    """Lists the cotton fields that have a weather reading available."""
    return {"status": "success", "field_ids": field_ids()}


def check_field_spray_window(field_id: str) -> dict[str, Any]:
    """Checks the spray window of a registered cotton field.

    Uses the latest weather reading stored for the field. Call this when the
    user names a field, instead of asking them for weather values.

    Args:
        field_id: Field identifier, such as "A12".

    Returns:
        The verdict ("go", "caution" or "no_go"), the reasons behind it, the
        weather used, when it was observed and which factors were not assessed.
    """
    reading = find_reading(field_id)
    if reading is None:
        return _error(
            f"Unknown field '{field_id}'. Available fields: {', '.join(field_ids())}."
        )
    return _success(reading.weather, reading.observed_at) | {
        "observed_at": reading.observed_at.isoformat(),
        "data_source": DATA_SOURCE,
    }


def check_weather_spray_window(
    temperature_c: float,
    relative_humidity_pct: float,
    wind_speed_kmh: float,
    local_time: str | None = None,
) -> dict[str, Any]:
    """Checks the spray window for weather values informed by the user.

    Call this only when the user provides all three values. Never estimate a
    missing one: ask for it.

    Args:
        temperature_c: Air temperature in degrees Celsius.
        relative_humidity_pct: Relative humidity as a percentage, such as 65.
        wind_speed_kmh: Wind speed in km/h. Convert it first if given in m/s.
        local_time: Farm local time of the values today, as 24-hour "HH:MM".
            Omit it when the values are from right now.

    Returns:
        The verdict ("go", "caution" or "no_go"), the reasons behind it, the
        weather used, the time evaluated and which factors were not assessed.
    """
    try:
        moment = _resolve_moment(local_time)
    except ValueError:
        return _error('local_time: use the 24-hour "HH:MM" format, such as "14:30".')
    try:
        weather = Weather(
            temperature_c=temperature_c,
            relative_humidity_pct=relative_humidity_pct,
            wind_speed_kmh=wind_speed_kmh,
        )
    except ValidationError as error:
        return _error(
            "; ".join(f"{issue['loc'][0]}: {issue['msg']}" for issue in error.errors())
        )
    return _success(weather, moment) | {
        "evaluated_for": moment.isoformat(timespec="minutes"),
    }
