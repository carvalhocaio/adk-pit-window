import pytest

from adk_pit_window.spray import Verdict, Weather, assess, wet_bulb_c


def test_wet_bulb_matches_stull_reference_value() -> None:
    assert wet_bulb_c(20, 50) == pytest.approx(13.7, abs=0.05)


@pytest.mark.parametrize(
    ("weather", "verdict", "reasons"),
    [
        (Weather(26, 65, 6), Verdict.GO, ()),
        (Weather(32, 45, 6), Verdict.CAUTION, ("delta_t_marginal",)),
        (Weather(36, 25, 6), Verdict.NO_GO, ("delta_t_too_high",)),
        (Weather(22, 95, 6), Verdict.NO_GO, ("delta_t_too_low",)),
        (Weather(26, 65, 1), Verdict.NO_GO, ("wind_too_low",)),
        (Weather(26, 65, 18), Verdict.NO_GO, ("wind_too_high",)),
        (
            Weather(32, 45, 18),
            Verdict.NO_GO,
            ("wind_too_high", "delta_t_marginal"),
        ),
    ],
)
def test_assess(weather: Weather, verdict: Verdict, reasons: tuple[str, ...]) -> None:
    result = assess(weather)

    assert result.verdict is verdict
    assert result.reasons == reasons


@pytest.mark.parametrize("values", [(60, 50, 5), (25, 120, 5), (25, 50, -1)])
def test_weather_rejects_impossible_readings(
    values: tuple[float, float, float],
) -> None:
    with pytest.raises(ValueError, match="must"):
        Weather(*values)
