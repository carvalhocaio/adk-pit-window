import asyncio
from datetime import datetime
from typing import Any

import pytest
from google.adk.tools import FunctionTool

from adk_pit_window import tools
from adk_pit_window.fields import FARM_TIMEZONE
from adk_pit_window.tools import (
    check_field_spray_window,
    check_weather_spray_window,
    list_fields,
)


@pytest.fixture(autouse=True)
def mid_morning(monkeypatch: pytest.MonkeyPatch) -> None:
    now = datetime(2026, 5, 20, 9, 0, tzinfo=FARM_TIMEZONE)
    monkeypatch.setattr(tools, "_farm_now", lambda: now)


def test_list_fields() -> None:
    assert list_fields()["field_ids"] == ["A12", "B07", "C03", "D15"]


@pytest.mark.parametrize(
    ("field_id", "verdict"),
    [("A12", "go"), (" b07 ", "caution"), ("C03", "no_go"), ("D15", "no_go")],
)
def test_check_field_returns_verdict(field_id: str, verdict: str) -> None:
    result = check_field_spray_window(field_id)

    assert result["status"] == "success"
    assert result["verdict"] == verdict
    assert result["observed_at"].endswith("-04:00")
    assert "thermal_inversion" in result["not_assessed"]
    assert result["data_source"] == "fictional_demo"


def test_unknown_field_tells_the_model_what_exists() -> None:
    result = check_field_spray_window("Z99")

    assert result["status"] == "error"
    assert "A12, B07, C03, D15" in result["error_message"]


@pytest.mark.parametrize("temperature_c", ["hot", 80])
def test_invalid_weather_becomes_an_error_for_the_model(temperature_c: Any) -> None:
    result = check_weather_spray_window(temperature_c, 60, 5)

    assert result["status"] == "error"
    assert result["error_message"].startswith("temperature_c:")


def test_adk_runs_the_tool_with_model_arguments() -> None:
    args = {"temperature_c": 26, "relative_humidity_pct": 65, "wind_speed_kmh": 6}

    result = asyncio.run(
        FunctionTool(check_weather_spray_window).run_async(
            args=args,
            tool_context=None,  # pyright: ignore[reportArgumentType]
        )
    )

    assert result["verdict"] == "go"


@pytest.mark.parametrize(
    ("local_time", "verdict"),
    [(None, "go"), ("10:00", "go"), ("00:15", "caution"), ("17:00", "caution")],
)
def test_time_of_day_changes_the_verdict(local_time: str | None, verdict: str) -> None:
    result = check_weather_spray_window(26, 65, 6, local_time)

    assert result["verdict"] == verdict


def test_invalid_local_time_becomes_an_error_for_the_model() -> None:
    result = check_weather_spray_window(26, 65, 6, "5 da tarde")

    assert result["status"] == "error"
    assert "HH:MM" in result["error_message"]
