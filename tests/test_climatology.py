import json
from datetime import datetime
from pathlib import Path

from adk_pit_window.climatology import typical_hours
from adk_pit_window.fields import FARM_LOCATION, FARM_TIMEZONE
from adk_pit_window.nasa_power import parse_samples

FIXTURE = Path(__file__).parent / "fixtures" / "nasa_power_2025_05.json"


def test_may_2025_trades_dry_air_for_inversion_risk() -> None:
    samples = parse_samples(json.loads(FIXTURE.read_text()))
    reference_day = datetime(2025, 5, 15, tzinfo=FARM_TIMEZONE)

    hours = {h.hour: h for h in typical_hours(samples, reference_day, FARM_LOCATION)}

    assert list(hours) == list(range(6, 18))
    assert (hours[6].suitable_air_pct, hours[6].inversion_risk) == (77, True)
    assert (hours[8].suitable_air_pct, hours[8].inversion_risk) == (19, False)
    assert (hours[12].suitable_air_pct, hours[12].inversion_risk) == (0, False)
    assert hours[16].inversion_risk is True
