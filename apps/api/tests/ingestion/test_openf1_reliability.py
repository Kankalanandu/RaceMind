import json
import logging

import httpx
import pytest

from src.ingestion.providers.openf1 import OpenF1Adapter


def _build_adapter(handler, monkeypatch):
    delays = []

    async def fake_sleep(seconds: float):
        delays.append(seconds)

    monkeypatch.setattr("src.ingestion.providers.openf1.asyncio.sleep", fake_sleep)
    transport = httpx.MockTransport(handler)
    adapter = OpenF1Adapter(transport=transport)
    return adapter, delays


@pytest.mark.asyncio
async def test_openf1_successful_request(monkeypatch):
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        assert request.url.path == "/v1/drivers"
        return httpx.Response(200, json=[{"driver_number": 1, "name_acronym": "VER"}])

    adapter, delays = _build_adapter(handler, monkeypatch)
    data = await adapter.fetch_drivers()

    assert calls == 1
    assert delays == []
    assert data == [{"driver_number": 1, "name_acronym": "VER"}]


@pytest.mark.asyncio
async def test_openf1_429_respects_retry_after_and_succeeds(monkeypatch, caplog):
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(429, headers={"Retry-After": "2.5"}, json={"detail": "Rate limit"})
        return httpx.Response(200, json=[{"lap_number": 1, "driver_number": 1}])

    adapter, delays = _build_adapter(handler, monkeypatch)
    with caplog.at_level(logging.WARNING):
        data = await adapter.fetch_laps("9158")

    assert calls == 2
    assert delays == [2.5]
    assert len(data) == 1
    assert data[0]["lap_number"] == 1
    assert any("status=429" in rec.message for rec in caplog.records)


@pytest.mark.asyncio
async def test_openf1_429_caps_excessive_retry_after(monkeypatch):
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(429, headers={"Retry-After": "9999"})
        return httpx.Response(200, json=[])

    adapter, delays = _build_adapter(handler, monkeypatch)
    data = await adapter.fetch_weather("9158")

    assert calls == 2
    assert delays == [adapter.max_backoff]
    assert data == []


@pytest.mark.asyncio
async def test_openf1_503_exponential_backoff_then_success(monkeypatch):
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls <= 2:
            return httpx.Response(503, text="Service Unavailable")
        return httpx.Response(200, json=[{"stint_number": 1}])

    adapter, delays = _build_adapter(handler, monkeypatch)
    adapter.backoff_jitter = 0.0
    data = await adapter.fetch_stints("9158")

    assert calls == 3
    assert delays == [0.5, 1.0]
    assert data == [{"stint_number": 1}]


@pytest.mark.asyncio
async def test_openf1_repeated_503_raises_after_retry_limit(monkeypatch):
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(503, text="Still Unavailable")

    adapter, delays = _build_adapter(handler, monkeypatch)
    adapter.max_retries = 3
    adapter.backoff_jitter = 0.0

    with pytest.raises(httpx.HTTPStatusError) as exc_info:
        await adapter.fetch_pit_stops("9158")

    assert exc_info.value.response.status_code == 503
    assert calls == 4
    assert delays == [0.5, 1.0, 2.0]


@pytest.mark.asyncio
async def test_openf1_connection_timeout_retries_and_fails_cleanly(monkeypatch):
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        raise httpx.ConnectTimeout("Timed out connecting to OpenF1", request=request)

    adapter, delays = _build_adapter(handler, monkeypatch)
    adapter.max_retries = 2
    adapter.backoff_jitter = 0.0

    with pytest.raises(httpx.TimeoutException):
        await adapter.fetch_telemetry("9158", "1")

    assert calls == 3
    assert delays == [0.5, 1.0]


@pytest.mark.asyncio
@pytest.mark.parametrize("status_code", [400, 404])
async def test_openf1_permanent_4xx_does_not_retry(monkeypatch, status_code):
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(status_code, json={"detail": "Client error"})

    adapter, delays = _build_adapter(handler, monkeypatch)

    with pytest.raises(httpx.HTTPStatusError) as exc_info:
        await adapter.fetch_race_control("bad-session")

    assert exc_info.value.response.status_code == status_code
    assert calls == 1
    assert delays == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "body_bytes",
    [
        b"<html>bad gateway</html>",
        json.dumps({"error": "unexpected object instead of list"}).encode(),
    ],
)
async def test_openf1_invalid_provider_response_raises_without_fabrication(monkeypatch, body_bytes):
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(200, content=body_bytes, headers={"Content-Type": "application/json"})

    adapter, delays = _build_adapter(handler, monkeypatch)

    with pytest.raises(ValueError):
        await adapter.fetch_sessions("1219")

    assert calls == 1
    assert delays == []


@pytest.mark.asyncio
async def test_openf1_empty_response_returns_empty_list(monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=[])

    adapter, delays = _build_adapter(handler, monkeypatch)
    data = await adapter.fetch_meetings()

    assert data == []
    assert delays == []
