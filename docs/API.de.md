# Notizen zur Cloud-Schnittstelle (inoffiziell, beobachtet)

[English](API.md)

Am 05.11.2026 anhand der Netzwerkanfragen der TSUN-Smart-App im eigenen Konto des Autors beobachtet.
Das ist **von TSUN nicht dokumentiert** und kann sich ändern. Host: `https://pro.talent-monitoring.com`.

## Warum nicht die Webportale?
- `pro.talent-monitoring.com` (Weboberfläche) ist für Gewerbe-/Installateurkonten: *„end users not allowed to log in“*.
- `www.talent-monitoring.com` nutzt ein älteres Backend (`/prod-api`), das Konten der TSUN-Smart-App nicht kennt.
- Die **App-Schnittstelle** auf `pro.talent-monitoring.com` akzeptiert Privatkonten.

## Login
`POST /oauth2-s/oauth/token`, `application/x-www-form-urlencoded`

```
grant_type=password&username=<E-Mail>&password=<SHA-256-Hex des Passworts>
&client_id=sdl_client&identity_type=2&system=TSUN
```
Antwort: `access_token` (JWT), `refresh_token`, `expires_in` ≈ 60 Tage, `token_type=bearer`.
Folgeaufrufe: `Authorization: bearer <access_token>`. Ein Refresh mit `grant_type=refresh_token` ist angenommen; die Integration fällt auf einen neuen Login zurück.

## Genutzte Endpunkte
| Zweck | Aufruf |
|---|---|
| Anlagen | `POST /station-s/station/query/list?page=1&size=9999`, Body `{"region":{…null…},"returnTag":true,"powerTypeList":null}` |
| Aktuelle Werte | `GET /station-s/station/statistic/current/flow/{stationId}?year=J&month=M&day=T` → `stationCurrentDto` |
| Echtzeitwerte eines Geräts | `POST /device-s/device-monitor/current-data`, Body `{"language":"en","siteId":"<stationId>","deviceId":"<deviceId des Speichers>","needRealTimeDataFlag":true,"tag":"version"}` → `paramCategoryList[].fieldList[]` mit `key`, `value`, `unit`, `storageName` (z. B. `BAT_V`, `BAT_C`, `BAT_MAX_T`, `BAT_P1_SOH`, `DC_V_PV1`); funktioniert mit einem Endkunden-Konto |
| Logger und WLAN-Signal | `GET /device-s/device-monitor/get-communication/{deviceId}` → Liste mit `signalIntensity` und den Kindgeräten |
| Geräte und Akkupacks | `GET /station-s/{stationId}/device/common?page=1&size=200` |

Weitere gesehene, noch ungenutzte Endpunkte: `…/summary/overview` (Online-Zähler), `…/electric/energy/analysis/{id}/day`, `…/chargeRatio/{id}`, `…/alert/list`.

## Felder (current/flow)
`batterySoc`, `batteryStatus` (`DISCHARGE`, …), `batteryPower`, `dischargePower`, `generationPower`, `generationValue`,
`chargeValue`, `dischargeValue`, `networkStatus` (`ALL_OFFLINE`, …), `updateTime` (Unix-Sekunden, springt nur etwa alle 30 Minuten), `lastUpdateTime` (Unix-Sekunden, 5-Minuten-Raster, Zeitstempel des neuesten Datenpunkts; die Daten hinken der Echtzeit etwa 3-10 Minuten hinterher).
`device/common`: `deviceType` 3 = Speicher (DCU), 18 = Logger/Gateway; `batteries[].soc/totalCapacity/remainingCapacity`
(`remainingCapacity` in kWh; `totalCapacity` sieht nach Ah aus).

Weitere in Geräte-Berichten gesehene Gerätetypen (nur Struktur, keine Werte geprüft):
- `deviceType` 5 = Smart Meter, der an die DCU meldet. Gesehen mit einem EcoTracker IR (Produkt `0_0084_5`, vom Besitzer emuliert) und laut Nutzerbericht einem Shelly Pro 3EM (Produkt `0_0517_5`).
- `deviceType` 15 = laut Nutzerbericht ein TSUN-Mikrowechselrichter (MS-Serie) mit eigenem Logger (Typ 18, Produkt `35_…`). Er hat `generationPower` und `generationToday`. Dieses System war vom Besitzer aus der Cloud ausgeschlossen, daher zeigten beide Geräte Status 3; die Felder wurden nie mit Werten gesehen, und die Integration legt für diesen Typ keine Sensoren an.

## Turbo-WebSocket

Turbo nutzt zwei Hosts der TSUN-Cloud. Die REST-Schnittstelle unter `https://pro.talent-monitoring.com` steuert das Messfenster. Der WebSocket unter `wss://push.talent-monitoring.com/` liefert die Messwerte. Beim Test mit dem DCU2000Lite lieferte häufigeres Abfragen der üblichen REST-Messendpunkte keine vergleichbaren Livewerte.

### Messfenster öffnen

1. WebSocket öffnen und `auth` mit dem OAuth-Zugriffstoken als JSON-Nachricht senden. Der Token steht ohne den Präfix `Bearer` im JSON. Ein erfolgreicher WebSocket-Handshake oder ein OAuth-Header allein startete im lokalen Test keine Datenübertragung.
2. Nach erfolgreicher Anmeldung `update_status` mit der gelieferten `data.sessionId` und `status: 1` senden. Anschließend den Kanal `S_<stationId>_fast` per `batch_subscribe` abonnieren. Bestätigungen verwenden `requestCode` und `code` (bei Erfolg `200`).
3. Nach der Abobestätigung `GET /station-s/station/{stationId}/refresh/status` aufrufen. Bei `NOT_START` startet `POST /station-s/station/{stationId}/refresh/publish` mit dem JSON-Body `{}` ein Fenster. Die REST-Aufrufe verwenden den üblichen OAuth-Header. Bei `STARTING` oder `ENABLE` übernimmt Home Assistant das laufende Fenster. Die beobachtete Folge lautet `NOT_START → STARTING → ENABLE → NOT_START`.
4. Während der Verbindung sendet Home Assistant `heart_beat` als Anwendungsnachricht. Standardmäßig geschieht das alle fünf Sekunden. Liefert die Authentifizierung ein gültiges `data.heartBeatInterval`, übernimmt HA dieses Intervall in Sekunden. Ist der Socket beim Beenden noch offen, versucht HA das Abo abzumelden und schließt anschließend die Verbindung.

Beispielnachrichten mit Platzhaltern für Token, Sitzung und Anlage:

```jsonl
{"reqCode":"auth","param":{"token":"<access_token>"}}
{"reqCode":"update_status","param":{"sessionId":"<session_id>","status":1}}
{"reqCode":"batch_subscribe","param":{"subscribeIds":["S_<stationId>_fast"]}}
{"reqCode":"heart_beat","param":{}}
{"reqCode":"batch_unsubscribe","param":{"subscribeIds":["S_<stationId>_fast"]}}
```

### Messpakete und Home Assistant

- Anlagenpakete tragen `bizCode: "station"`. Der Client akzeptiert ein Objekt oder Array in `data`, auch als JSON-Zeichenkette. Er gleicht `stationId`, `station_id` oder `station_id_str` mit der abonnierten Anlage ab.
- Der getestete DCU2000Lite lieferte `generationPower`, `batteryPower`, `batteryStatus`, `chargePower`, `stationId`, `supplyStatus` und `systemId`. Version 0.4.0 aktualisiert damit die bestehenden Anlagensensoren für PV- und Batterieleistung. Für die Batterieleistung gilt weiterhin positiv beim Laden und negativ beim Entladen. Die übrigen Sensorwerte kommen weiter per REST.
- **Turbo starten** öffnet ein einzelnes Fenster. **Turbo-Testlauf starten** hält WebSocket und Abo über die Fenstergrenzen hinweg offen und startet das nächste Fenster erst nach `NOT_START` und der eingestellten Pause. Weitere Tastendrücke für dieselbe Anlage werden während des Vorgangs ignoriert. Bei HTTP 412 prüft HA den Status erneut, falls ein anderer Client gleichzeitig gestartet hat. HTTP 429 beendet den Testlauf ohne weiteren Startversuch.
- Der Client prüft den Fensterstatus etwa alle vier Sekunden. Die Fristen für Abo und Aktivierung betragen 15 und 25 Sekunden. Das einzelne Fenster ist clientseitig auf insgesamt 165 Sekunden begrenzt. Ein Testlauf endet nach der gewählten Dauer oder wenn bei aktivem Fenster 35 Sekunden lang kein Anlagenpaket eintrifft.
- In der Pause zeigt HA den letzten Livewert und den Status **Zwischen zwei Fenstern**. Bei Ablauf, **Turbo stoppen** oder einem Fehler entfernt HA die Livewerte und stößt eine reguläre Abfrage an. Beim Stoppen wird die lokale Verbindung beendet. Ein aktives Fenster kann auf dem TSUN-Server regulär auslaufen.

### Testergebnisse und Grenzen

Am 1. Dezember 2026 bestätigten die Android-App TSUN Smart 1.0.25 und ein Direktversuch an einem DCU2000Lite die Nachrichtenfolge. In den ersten Stichproben kamen etwa alle 3–6 Sekunden neue Daten. Beim Grenztest trafen 25 Anlagenpakete ein. Das letzte kam rund 122 Sekunden nach Testbeginn, bei etwa 124 Sekunden wurde `NOT_START` erkannt. In den folgenden 15 Sekunden blieb der WebSocket offen und es kamen keine weiteren Anlagenpakete. Ein einmaliger Neustart lieferte HTTP 200. Auf derselben Verbindung und demselben Abo kam 3,6 Sekunden später wieder ein Anlagenpaket.

Am 7. Dezember lehnte TSUN zwei Startversuche im aktiven Fenster nach rund 60 und 110 Sekunden mit HTTP 412 ab. Der direkte Neustart nach erkanntem `NOT_START` gelang. Das erste neue Anlagenpaket kam nach 3,06 Sekunden. Zwischen letztem und erstem Paket auf derselben Verbindung lagen 3,66 Sekunden.

Limits für wiederholte Starts, Auswirkungen auf Gerät und Cloud sowie Dauerbetrieb sind offen. Turbo für einzelne Geräte und der Umfang der Livewerte bei anderen Modellen sind ebenfalls offen. Zugriffstoken, Sitzungs-IDs und echte Anlagen-IDs gehören weder in Logs noch in öffentliche Issues.

Siehe [API-Client](../custom_components/tsun_smart_unofficial/api.py), [Coordinator](../custom_components/tsun_smart_unofficial/coordinator.py) und [Issue #5](https://github.com/MarcusStockhaus/ha-tsun-smart-unofficial/issues/5).
