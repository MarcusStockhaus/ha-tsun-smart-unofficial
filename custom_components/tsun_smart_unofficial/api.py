"""Minimal client for the cloud API behind the TSUN Smart app (unofficial)."""
from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
import json
import time
from datetime import datetime
from typing import Any

import aiohttp

from .const import BASE_URL, CLIENT_ID, REQUEST_TIMEOUT, USER_AGENT
from .model import hash_password, is_auth_failure  # noqa: F401  (hash_password re-exported)


class TsunAuthError(Exception):
    """Login or token refresh was rejected."""


class TsunApiError(Exception):
    """Any other API or network error."""


class TsunSmartApi:
    """Talks to pro.talent-monitoring.com the way the mobile app does."""

    def __init__(self, session: aiohttp.ClientSession, username: str, password_hash: str) -> None:
        self._session = session
        self._username = username
        self._password_hash = password_hash
        self._access: str | None = None
        self._refresh: str | None = None
        self._expires = 0.0
        self._token_lock = asyncio.Lock()

    async def _token_request(self, data: dict[str, Any]) -> None:
        try:
            async with self._session.post(
                f"{BASE_URL}/oauth2-s/oauth/token",
                data=data,
                headers={"User-Agent": USER_AGENT},
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
            ) as resp:
                status = resp.status
                body = await resp.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise TsunApiError(f"Cannot reach the TSUN cloud: {err}") from err

        if not isinstance(body, dict) or "access_token" not in body:
            if is_auth_failure(status, body):
                raise TsunAuthError(str(body))
            raise TsunApiError(f"Unexpected login response (HTTP {status})")
        self._access = body["access_token"]
        self._refresh = body.get("refresh_token")
        self._expires = time.time() + int(body.get("expires_in", 3600)) - 300

    async def login(self) -> None:
        await self._token_request(
            {
                "grant_type": "password",
                "username": self._username,
                "password": self._password_hash,
                "client_id": CLIENT_ID,
                "identity_type": 2,
                "system": "TSUN",
            }
        )

    async def _ensure_token(self) -> None:
        async with self._token_lock:
            if self._access and time.time() < self._expires:
                return
            if self._refresh:
                try:
                    await self._token_request(
                        {"grant_type": "refresh_token", "refresh_token": self._refresh, "client_id": CLIENT_ID}
                    )
                    return
                except (TsunAuthError, TsunApiError):
                    self._refresh = None
            await self.login()

    async def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        for attempt in (1, 2):
            await self._ensure_token()
            access = self._access
            headers = {"Authorization": f"bearer {access}", "User-Agent": USER_AGENT}
            try:
                async with self._session.request(
                    method,
                    f"{BASE_URL}{path}",
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
                    **kwargs,
                ) as resp:
                    if resp.status == 401 and attempt == 1:
                        if self._access == access:
                            self._access = None
                        continue
                    if resp.status == 401:
                        raise TsunAuthError("Token rejected")
                    if resp.status != 200:
                        raise TsunApiError(f"{path}: HTTP {resp.status}")
                    return await resp.json(content_type=None)
            except (aiohttp.ClientError, asyncio.TimeoutError) as err:
                raise TsunApiError(f"{path}: {err}") from err
        raise TsunApiError(f"{path}: giving up")

    async def stations(self) -> list[dict[str, Any]]:
        body = {
            "region": {"nationId": None, "level1": None, "level2": None, "level3": None, "level4": None, "level5": None},
            "returnTag": True,
            "powerTypeList": None,
        }
        result = await self._request(
            "POST",
            "/station-s/station/query/list?order.direction=ASC&order.property=name&page=1&size=9999",
            json=body,
        )
        return [item["station"] for item in (result or {}).get("data", []) if "station" in item]

    async def current_flow(self, station_id: int) -> dict[str, Any]:
        now = datetime.now()
        result = await self._request(
            "GET",
            f"/station-s/station/statistic/current/flow/{station_id}"
            f"?year={now.year}&month={now.month}&day={now.day}",
        )
        return (result or {}).get("stationCurrentDto") or {}

    async def turbo_updates(self, station_id: int) -> AsyncIterator[dict[str, Any]]:
        """Join or start one fast-refresh window. Never restart it automatically."""
        route = f"/station-s/station/{station_id}/refresh"
        subscription = {"subscribeIds": [f"S_{station_id}_fast"]}
        clock = asyncio.get_running_loop().time
        try:
            async with asyncio.timeout(165), self._session.ws_connect(
                "wss://push.talent-monitoring.com/", max_msg_size=256 * 1024
            ) as socket:
                await self._ensure_token()
                await socket.send_json({"reqCode": "auth", "param": {"token": self._access}})
                heartbeat = 5.0
                connected_at = clock()
                next_heartbeat = connected_at + heartbeat
                next_status = None
                start_deadline = None
                active = False
                try:
                    while True:
                        now = clock()
                        if next_status is None and now - connected_at >= 15:
                            raise TsunApiError("TSUN Turbo subscription timed out")
                        if now >= next_heartbeat:
                            await socket.send_json({"reqCode": "heart_beat", "param": {}})
                            next_heartbeat = now + heartbeat
                        if next_status is not None and now >= next_status:
                            status = await self._turbo_status(route)
                            if status == "NOT_START" and active:
                                return
                            if status == "ENABLE" and not active:
                                active = True
                                yield {}
                            if not active and start_deadline is not None and now >= start_deadline:
                                raise TsunApiError("TSUN Turbo did not become active")
                            next_status = clock() + 4
                        wake = min(next_heartbeat, next_status) if next_status is not None else next_heartbeat
                        try:
                            frame = await socket.receive(timeout=max(0.01, wake - clock()))
                        except TimeoutError:
                            continue
                        if frame.type in {aiohttp.WSMsgType.CLOSE, aiohttp.WSMsgType.CLOSED, aiohttp.WSMsgType.ERROR}:
                            raise TsunApiError("TSUN Turbo disconnected")
                        if frame.type != aiohttp.WSMsgType.TEXT:
                            continue
                        message = json.loads(frame.data)
                        if not isinstance(message, dict):
                            continue
                        code, data = message.get("requestCode"), message.get("data")
                        if code in ("auth", "batch_subscribe", "update_status") and str(message.get("code")) != "200":
                            raise TsunApiError(f"TSUN Turbo rejected {code}")
                        if code == "auth":
                            if not isinstance(data, dict) or not data.get("sessionId"):
                                raise TsunApiError("TSUN Turbo did not provide a session")
                            interval = data.get("heartBeatInterval")
                            if isinstance(interval, (int, float)) and 0 < interval <= 60:
                                heartbeat = interval
                                next_heartbeat = clock() + heartbeat
                            await socket.send_json(
                                {"reqCode": "update_status", "param": {"sessionId": data["sessionId"], "status": 1}}
                            )
                            await socket.send_json({"reqCode": "batch_subscribe", "param": subscription})
                        elif code == "batch_subscribe" and next_status is None:
                            if await self._turbo_status(route) == "NOT_START":
                                await self._request("POST", f"{route}/publish", json={})
                            next_status = clock()
                            start_deadline = next_status + 25
                        elif next_status is not None and message.get("bizCode") == "station":
                            if isinstance(data, str):
                                data = json.loads(data)
                            for record in data if isinstance(data, list) else [data]:
                                if not isinstance(record, dict):
                                    continue
                                record_id = record.get("station_id") or record.get("stationId") or record.get("station_id_str")
                                if str(record_id) == str(station_id):
                                    active = True
                                    yield record
                finally:
                    if next_status is not None and not socket.closed:
                        try:
                            await socket.send_json({"reqCode": "batch_unsubscribe", "param": subscription})
                        except (aiohttp.ClientError, OSError):
                            pass
        except (aiohttp.ClientError, OSError, ValueError) as err:
            raise TsunApiError("Cannot receive TSUN Turbo updates") from err

    async def _turbo_status(self, route: str) -> str:
        result = await self._request("GET", f"{route}/status")
        status = result.get("status") if isinstance(result, dict) else None
        if status not in ("NOT_START", "STARTING", "ENABLE"):
            raise TsunApiError("Unrecognised TSUN Turbo status")
        return status

    async def device_data(self, station_id: int, device_id: int) -> dict[str, Any]:
        """Real-time values of one device (battery voltage, temperatures, ...), as the app's device screen shows them."""
        return (
            await self._request(
                "POST",
                "/device-s/device-monitor/current-data",
                json={
                    "language": "en",
                    "siteId": str(station_id),
                    "deviceId": str(device_id),
                    "needRealTimeDataFlag": True,
                    "tag": "version",
                },
            )
            or {}
        )

    async def logger_info(self, device_id: int) -> list[dict[str, Any]]:
        """Data logger (gateway) of a device, including its Wi-Fi signal strength."""
        result = await self._request("GET", f"/device-s/device-monitor/get-communication/{device_id}")
        return result if isinstance(result, list) else []

    async def devices(self, station_id: int) -> list[dict[str, Any]]:
        result = await self._request("GET", f"/station-s/{station_id}/device/common?page=1&size=200")
        return (result or {}).get("data", [])
