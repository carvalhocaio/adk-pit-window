from dataclasses import asdict
from typing import Any

from pydantic import ValidationError

from .fields import DATA_SOURCE, field_ids, find_reading
from .spray import NOT_ASSESSED, Weather, assess


def _success(weather: Weather) -> dict[str, Any]:
    assessment = assess(weather)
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
    return _success(reading.weather) | {
        "observed_at": reading.observed_at.isoformat(),
        "data_source": DATA_SOURCE,
    }


def check_weather_spray_window(
    temperature_c: float,
    relative_humidity_pct: float,
    wind_speed_kmh: float,
) -> dict[str, Any]:
    """Checks the spray window for weather values informed by the user.

    Call this only when the user provides all three values. Never estimate a
    missing one: ask for it.

    Args:
        temperature_c: Air temperature in degrees Celcius.
        relative_humidity_pct: Relative humidity as a percentage, such as 65.
        wind_speed_kmh: Wind speed in km/h. Convert it first if given in m/s.

    Returns:
        The veridict ("go", "caution" or "no_go"), the reasons behind it, the
        weather used and which factors were not assessed.
    """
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
    return _success(weather)
