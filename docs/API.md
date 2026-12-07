# Cloud API notes (unofficial, observed)

[Deutsch](API.de.md)

Observed on 5 Nov 2026 from the network requests of the TSUN Smart app on the author's own account.
This is **not documented by TSUN** and may change. Host: `https://pro.talent-monitoring.com`.

## Why not the web portals?
- `pro.talent-monitoring.com` (web UI) is for business/installer accounts: *"end users not allowed to log in"*.
- `www.talent-monitoring.com` uses an older backend (`/prod-api`) that does not know TSUN Smart app accounts.
- The **app API** on `pro.talent-monitoring.com` accepts private accounts.

## Login
`POST /oauth2-s/oauth/token`, `application/x-www-form-urlencoded`

```
grant_type=password&username=<e-mail>&password=<sha256 hex of password>
&client_id=sdl_client&identity_type=2&system=TSUN
```
Response: `access_token` (JWT), `refresh_token`, `expires_in` ≈ 60 days, `token_type=bearer`.
Later requests: `Authorization: bearer <access_token>`. A refresh with `grant_type=refresh_token` is assumed; the integration falls back to a new login.

## Endpoints used
| Purpose | Request |
|---|---|
| Stations | `POST /station-s/station/query/list?page=1&size=9999` body `{"region":{…null…},"returnTag":true,"powerTypeList":null}` |
| Current values | `GET /station-s/station/statistic/current/flow/{stationId}?year=Y&month=M&day=D` → `stationCurrentDto` |
| Device real-time values | `POST /device-s/device-monitor/current-data`, body `{"language":"en","siteId":"<stationId>","deviceId":"<storage deviceId>","needRealTimeDataFlag":true,"tag":"version"}` → `paramCategoryList[].fieldList[]` with `key`, `value`, `unit`, `storageName` (e.g. `BAT_V`, `BAT_C`, `BAT_MAX_T`, `BAT_P1_SOH`, `DC_V_PV1`); works with an end-user account |
| Logger and Wi-Fi signal | `GET /device-s/device-monitor/get-communication/{deviceId}` → list with `signalIntensity` and the child devices |
| Devices & battery packs | `GET /station-s/{stationId}/device/common?page=1&size=200` |

Other endpoints seen (not used yet): `…/summary/overview` (online counts), `…/electric/energy/analysis/{id}/day`, `…/chargeRatio/{id}`, `…/alert/list`.

## Fields (current/flow)
`batterySoc`, `batteryStatus` (`DISCHARGE`, …), `batteryPower`, `dischargePower`, `generationPower`, `generationValue`,
`chargeValue`, `dischargeValue`, `networkStatus` (`ALL_OFFLINE`, …), `updateTime` (Unix seconds, moves only about every 30 minutes), `lastUpdateTime` (Unix seconds, 5-minute grid, timestamp of the newest data point; the data lags real time by roughly 3-10 minutes).
`device/common`: `deviceType` 3 = storage (DCU), 18 = logger/gateway; `batteries[].soc/totalCapacity/remainingCapacity`
(`remainingCapacity` is kWh; `totalCapacity` looks like Ah).

Other device types seen in device reports (structure only, no values checked):
- `deviceType` 5 = smart meter that reports to the DCU. Seen with an EcoTracker IR (product `0_0084_5`, emulated by its owner) and, per a user report, a Shelly Pro 3EM (product `0_0517_5`).
- `deviceType` 15 = per a user report a TSUN micro-inverter (MS series) with its own logger (type 18, product `35_…`). It carries `generationPower` and `generationToday`. That system was excluded from the cloud by its owner, so both devices showed status 3; the fields have never been seen with values, and the integration creates no sensors for this type.

## Turbo WebSocket

Turbo uses two TSUN cloud hosts. The REST API at `https://pro.talent-monitoring.com` controls the measurement window. The WebSocket at `wss://push.talent-monitoring.com/` delivers the readings. Querying the normal REST measurement endpoints faster did not reproduce the live readings in the DCU2000Lite test.

### Opening a window

1. Open the WebSocket and send `auth` with the raw OAuth access token. The token goes in the JSON message without the `Bearer` prefix. A successful WebSocket upgrade or an OAuth header alone did not start delivery in the local test.
2. On the successful `auth` response, send `update_status` with the returned `data.sessionId` and `status: 1`. Then subscribe to `S_<stationId>_fast` using `batch_subscribe`. Acknowledgements use `requestCode` and `code` (success is `200`).
3. After the subscription is acknowledged, call `GET /station-s/station/{stationId}/refresh/status`. If it returns `NOT_START`, send `POST /station-s/station/{stationId}/refresh/publish` with the JSON body `{}`. These REST calls use the usual OAuth header. If the status is already `STARTING` or `ENABLE`, Home Assistant joins the existing window. The observed progression is `NOT_START → STARTING → ENABLE → NOT_START`.
4. While connected, send the application-level `heart_beat`. Home Assistant defaults to five seconds and uses a valid server-provided `data.heartBeatInterval` from the auth response when present. On exit, it attempts to unsubscribe if the socket is still open, then closes the WebSocket.

Example outgoing messages, with placeholders for the token, session and station ID:

```jsonl
{"reqCode":"auth","param":{"token":"<access_token>"}}
{"reqCode":"update_status","param":{"sessionId":"<session_id>","status":1}}
{"reqCode":"batch_subscribe","param":{"subscribeIds":["S_<stationId>_fast"]}}
{"reqCode":"heart_beat","param":{}}
{"reqCode":"batch_unsubscribe","param":{"subscribeIds":["S_<stationId>_fast"]}}
```

### Measurement frames and Home Assistant

- Station updates carry `bizCode: "station"`. The client accepts an object or array in `data`, including either encoded as a JSON string. It matches `stationId`, `station_id` or `station_id_str` to the subscribed station.
- A DCU2000Lite sent `generationPower`, `batteryPower`, `batteryStatus`, `chargePower`, `stationId`, `supplyStatus` and `systemId`. Version 0.4.0 uses the PV and battery power fields for the existing plant sensors. Battery power follows the usual convention, with positive values for charging and negative values for discharging. Other sensor values continue to come from REST.
- **Start Turbo** runs one window. **Start Turbo test run** keeps the socket and subscription open across windows and starts the next window only after `NOT_START` and the configured pause. Duplicate presses are ignored while the plant's task is running. HTTP 412 triggers a status recheck for a concurrent start. HTTP 429 ends the test with no renewal retry.
- The client checks window status about every four seconds. The subscription and activation deadlines are 15 and 25 seconds. The single-window mode has a 165-second overall limit. A test run instead uses the selected duration and ends if the stream goes 35 seconds without a station message while marked active.
- Home Assistant keeps the latest received power values during the pause and shows **Between windows**. At the end, on **Stop Turbo**, or after an error, it removes those live values and requests a regular refresh. The stop button closes the local session. TSUN may let the current server-side window finish.

### Test results and limits

On 1 December 2026, TSUN Smart Android 1.0.25 and a direct test on one DCU2000Lite confirmed the message sequence. Readings arrived roughly every 3–6 seconds in the initial samples. A boundary test received 25 station messages. The last arrived about 122 seconds from test start, and `NOT_START` was seen at about 124 seconds. The socket stayed open for another 15 seconds without station messages. A single restart returned HTTP 200 and a new station message arrived 3.6 seconds later on the same connection and subscription.

On 7 December, start attempts at about 60 and 110 seconds into an active window both returned HTTP 412. A start immediately after observing `NOT_START` succeeded. The first new message arrived after 3.06 seconds, with a 3.66-second gap between the last and first station messages on the same socket.

Limits on repeated activation, device or cloud load, and sustained operation remain unverified. Device-specific Turbo and live coverage for other models are also open. Keep access tokens, session IDs and real station IDs out of logs and issue reports.

See the [API client](../custom_components/tsun_smart_unofficial/api.py), [coordinator](../custom_components/tsun_smart_unofficial/coordinator.py) and [Issue #5](https://github.com/MarcusStockhaus/ha-tsun-smart-unofficial/issues/5).
