import asyncio
import json
from calendar import monthrange
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx
from astral import Observer

API_URL = "https://power.larc.nasa.gov/api/temporal/hourly/point"
CACHE_DIR = Path.home() / ".cache" / "adk-pit-window" / "nasa-power"
TIMEOUT_SECONDS = 30.0
MAX_CONCURRENT_REQUESTS = 3


class NasaPowerError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class AirSample:
    hour: int
    temperature_c: float
    relative_humidity_pct: float


def parse_samples(payload: dict[str, Any]) -> list[AirSample]:
    try:
        missing = payload["header"]["fill_value"]
        temperatures = payload["properties"]["parameter"]["T2M"]
        humidities = payload["properties"]["parameter"]["RH2M"]
        return [
            AirSample(int(key[-2:]), temperature, humidities[key])
            for key, temperature in temperatures.items()
            if missing not in (temperature, humidities[key])
        ]
    except (KeyError, TypeError, ValueError) as error:
        raise NasaPowerError("NASA POWER returned an unexpected format") from error


async def fetch_month_history(
    location: Observer,
    month: int,
    years: Iterable[int],
    *,
    cache_dir: Path = CACHE_DIR,
    transport: httpx.AsyncBaseTransport | None = None,
) -> list[AirSample]:
    slots = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)

    async with httpx.AsyncClient(
        timeout=TIMEOUT_SECONDS, transport=transport
    ) as client:

        async def load(year: int) -> list[AirSample]:
            async with slots:
                return await _load_month(client, location, year, month, cache_dir)

        results = await asyncio.gather(*map(load, years), return_exceptions=True)

    samples: list[AirSample] = []
    for result in results:
        if isinstance(result, BaseException):
            raise result
        samples.extend(result)
    return samples


async def _load_month(
    client: httpx.AsyncClient,
    location: Observer,
    year: int,
    month: int,
    cache_dir: Path,
) -> list[AirSample]:
    cache_file = (
        cache_dir / f"{location.latitude}_{location.longitude}_{year}_{month:02d}.json"
    )
    if cache_file.exists():
        return parse_samples(json.loads(cache_file.read_text()))

    payload = await _request_month(client, location, year, month)
    samples = parse_samples(payload)
    cache_dir.mkdir(parents=True, exist_ok=True)
    partial_file = cache_file.with_suffix(".tmp")
    partial_file.write_text(json.dumps(payload))
    partial_file.replace(cache_file)
    return samples


async def _request_month(
    client: httpx.AsyncClient, location: Observer, year: int, month: int
) -> dict[str, Any]:
    last_day = monthrange(year, month)[1]
    try:
        response = await client.get(
            API_URL,
            params={
                "parameters": "T2M,RH2M",
                "community": "AG",
                "latitude": location.latitude,
                "longitude": location.longitude,
                "start": f"{year}{month:02d}01",
                "end": f"{year}{month:02d}{last_day}",
                "format": "JSON",
                "time-standard": "LST",
            },
        )
        response.raise_for_status()
        return response.json()
    except (httpx.HTTPError, json.JSONDecodeError) as error:
        raise NasaPowerError(
            f"NASA POWER request failed for {year}-{month:02d}"
        ) from error
