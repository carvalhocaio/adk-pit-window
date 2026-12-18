from datetime import datetime

import pytest

from adk_pit_window.fields import FARM_LOCATION, FARM_TIMEZONE
from adk_pit_window.inversion import has_inversion_risk


@pytest.mark.parametrize(
    ("hour", "minute", "expected"),
    [
        (0, 0, True),
        (6, 30, True),
        (7, 15, True),
        (7, 45, False),
        (12, 0, False),
        (15, 45, False),
        (16, 30, True),
        (21, 0, True),
    ],
)
def test_risk_follows_sunrise_and_sunset(
    hour: int, minute: int, expected: bool
) -> None:
    moment = datetime(2026, 5, 20, hour, minute, tzinfo=FARM_TIMEZONE)

    assert has_inversion_risk(moment, FARM_LOCATION) is expected


def test_naive_datetime_is_rejected() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        has_inversion_risk(datetime(2026, 5, 20, 12), FARM_LOCATION)
