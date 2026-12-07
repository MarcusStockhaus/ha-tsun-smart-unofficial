"""Exercise the Turbo session without Home Assistant or the TSUN cloud."""

import asyncio
import importlib
import json
from pathlib import Path
import sys
import types

import aiohttp
import pytest

package = types.ModuleType("tsun_turbo_test")
package.__path__ = [str(Path(__file__).resolve().parents[1] / "custom_components/tsun_smart_unofficial")]
sys.modules[package.__name__] = package
api = importlib.import_module(f"{package.__name__}.api")


class Socket:
    closed = False

    def __init__(self):
        self.incoming = asyncio.Queue()
        self.sent = []

    def push(self, message):
        self.incoming.put_nowait(aiohttp.WSMessage(aiohttp.WSMsgType.TEXT, json.dumps(message), None))

    async def send_json(self, message):
        code = message["reqCode"]
        self.sent.append(code)
        if code in {"auth", "update_status", "batch_subscribe"}:
            self.push({"requestCode": code, "code": 200, "data": {"sessionId": "test"}})

    async def receive(self, *, timeout):
        async with asyncio.timeout(timeout):
            return await self.incoming.get()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        self.closed = True


async def run_session(duration, on_restart, restart_delay, monkeypatch):
    monkeypatch.setattr(api, "_TURBO_STATUS_INTERVAL", 0.01)
    socket = Socket()
    client = api.TsunSmartApi(types.SimpleNamespace(ws_connect=lambda *a, **k: socket), "", "")
    client._access = "test-token"
    client._expires = float("inf")
    statuses = iter(["NOT_START", "ENABLE", "ENABLE", "NOT_START"])
    starts = 0

    async def request(method, uri, **kwargs):
        nonlocal starts
        if method == "GET":
            return {"status": next(statuses, "ENABLE")}
        starts += 1
        if starts == 2 and on_restart:
            raise api.TsunApiError("test response", http_status=on_restart)
        socket.push({"bizCode": "station", "data": [{"stationId": 2, "generationPower": 999}]})
        socket.push({"bizCode": "station", "data": [{"stationId": 1, "generationPower": starts}]})
        return {}

    monkeypatch.setattr(client, "_request", request)
    events = []
    error = None
    async with asyncio.timeout(2):
        try:
            async for event in client.turbo_updates(1, duration=duration, restart_delay=restart_delay):
                events.append(event)
        except api.TsunApiError as err:
            error = err.http_status
    assert socket.closed
    assert socket.sent == ["auth", "update_status", "batch_subscribe", "batch_unsubscribe"]
    return starts, events, error


@pytest.mark.parametrize(
    ("duration", "on_restart", "restart_delay", "expected_starts", "expected_values", "expected_error"),
    [
        (None, None, 0, 1, [1], None),
        (0.15, None, 0, 2, [1, 2], None),
        (0.15, 429, 0, 2, [1], 429),
        (0.15, None, 1, 1, [1], None),
    ],
)
def test_turbo_uses_server_boundary_and_honours_limit(
    monkeypatch, duration, on_restart, restart_delay, expected_starts, expected_values, expected_error
):
    starts, events, error = asyncio.run(run_session(duration, on_restart, restart_delay, monkeypatch))
    assert starts == expected_starts
    assert [event["generationPower"] for event in events if event] == expected_values
    assert events.count(None) == int(duration is not None)
    assert error == expected_error
