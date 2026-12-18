from datetime import datetime, timedelta

from astral import Observer
from astral.sun import sunrise, sunset

SAFE_AFTER_SUNRISE = timedelta(hours=1, minutes=30)
SAFE_BEFORE_SUNSET = timedelta(hours=1)


def has_inversion_risk(moment: datetime, location: Observer) -> bool:
    if moment.tzinfo is None:
        raise ValueError("moment must be timezone-aware")
    day = moment.date()
    safe_from = sunrise(location, date=day, tzinfo=moment.tzinfo) + SAFE_AFTER_SUNRISE
    safe_until = sunset(location, date=day, tzinfo=moment.tzinfo) - SAFE_BEFORE_SUNSET
    return not safe_from <= moment <= safe_until
