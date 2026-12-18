import pytest
from pydantic import ValidationError

from adk_pit_window.spray import (
    Verdict,
    Weather,
    assess,
    delta_t_c,
    has_suitable_air,
    wet_bulb_c,
)


def test_wet_bulb_matches_stull_reference_value() -> None:
    assert wet_bulb_c(20, 50) == pytest.approx(13.7, abs=0.05)


@pytest.mark.parametrize(
    ("weather", "verdict", "reasons"),
    [
        (Weather(26, 65, 6), Verdict.GO, ()),
        (Weather(30, 50, 3), Verdict.GO, ()),
        (Weather(30, 50, 10), Verdict.GO, ()),
        (Weather(32, 60, 6), Verdict.CAUTION, ("temperature_too_high",)),
        (Weather(28, 45, 6), Verdict.CAUTION, ("humidity_too_low",)),
        (
            Weather(36, 25, 6),
            Verdict.NO_GO,
            ("delta_t_too_high", "temperature_too_high", "humidity_too_low"),
        ),
        (Weather(22, 95, 6), Verdict.NO_GO, ("delta_t_too_low",)),
        (Weather(26, 65, 1), Verdict.NO_GO, ("wind_too_low",)),
        (Weather(26, 65, 18), Verdict.NO_GO, ("wind_too_high",)),
    ],
)
def test_assess(weather: Weather, verdict: Verdict, reasons: tuple[str, ...]) -> None:
    result = assess(weather, inversion_risk=False)

    assert result.verdict is verdict
    assert result.reasons == reasons


@pytest.mark.parametrize(
    "values",
    [(60, 50, 5), (25, 120, 5), (25, 50, -1), (25, 50, float("nan"))],
)
def test_weather_rejects_impossible_readings(
    values: tuple[float, float, float],
) -> None:
    with pytest.raises(ValidationError):
        Weather(*values)


def test_inversion_risk_downgrades_go_to_caution() -> None:
    result = assess(Weather(26, 65, 6), inversion_risk=True)

    assert result.verdict is Verdict.CAUTION
    assert result.reasons == ("inversion_risk",)


@pytest.mark.parametrize(
    ("temperature_c", "relative_humidity_pct", "expected"),
    [(26, 65, True), (32, 60, False), (28, 45, False), (22, 95, False)],
)
def test_suitable_air_ignores_wind(
    temperature_c: float, relative_humidity_pct: float, expected: bool
) -> None:
    assert has_suitable_air(temperature_c, relative_humidity_pct) is expected


def test_delta_t_accepts_saturated_air_from_reanalysis() -> None:
    assert delta_t_c(20, 99.79) < 1
