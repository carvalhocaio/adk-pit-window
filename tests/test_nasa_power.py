import asyncio
import json
from pathlib import Path
from typing import Any

import httpx
import pytest

from adk_pit_window.fields import FARM_LOCATION
from adk_pit_window.nasa_power import (
    NasaPowerError,
    fetch_month_history,
    parse_samples,
)

FIXTURE = Path(__file__).parent / "fixtures" / "nasa_power_2025_05.json"


@pytest.fixture
def payload() -> dict[str, Any]:
    return json.loads(FIXTURE.read_text())


def test_parses_every_hour_of_a_real_response(payload: dict[str, Any]) -> None:
    assert len(parse_samples(payload)) == 31 * 24


def test_skips_missing_values(payload: dict[str, Any]) -> None:
    payload["properties"]["parameter"]["RH2M"]["2025050100"] = -999.0

    assert len(parse_samples(payload)) == 31 * 24 - 1


def test_unexpected_format_is_reported() -> None:
    with pytest.raises(NasaPowerError, match="unexpected format"):
        parse_samples({"messages": ["oops"]})


def test_second_call_uses_the_cache(payload: dict[str, Any], tmp_path: Path) -> None:
    requests: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=payload)

    def fetch() -> int:
        samples = asyncio.run(
            fetch_month_history(
                FARM_LOCATION,
                5,
                [2024, 2025],
                cache_dir=tmp_path,
                transport=httpx.MockTransport(respond),
            )
        )
        return len(samples)

    assert fetch() == fetch() == 2 * 31 * 24
    assert len(requests) == 2
    assert {r.url.params["end"] for r in requests} == {"20240531", "20250531"}


def test_http_failure_is_reported_and_not_cached(tmp_path: Path) -> None:
    transport = httpx.MockTransport(lambda _: httpx.Response(503))

    with pytest.raises(NasaPowerError, match="2025-05"):
        asyncio.run(
            fetch_month_history(
                FARM_LOCATION, 5, [2025], cache_dir=tmp_path, transport=transport
            )
        )

    assert list(tmp_path.iterdir()) == []
