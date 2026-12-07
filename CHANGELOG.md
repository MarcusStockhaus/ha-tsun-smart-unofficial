# Changelog / Änderungsprotokoll

## 0.5.0 – 2026-12-07
- EN: Adds an experimental, timed Turbo test run per plant. Set the duration and optional pause between windows. Home Assistant starts the next window once TSUN reports that the previous one has ended. The run can be stopped manually, and the status sensor and diagnostics report window counts and data gaps.
- DE: Ergänzt einen experimentellen, befristeten Turbo-Testlauf pro Anlage mit einstellbarer Dauer und optionaler Pause zwischen den Fenstern. Home Assistant startet das nächste Fenster nach der Ende-Meldung von TSUN. Der Lauf kann manuell beendet werden. Statussensor und Diagnose zeigen Fensterzahl und Datenlücken.

## 0.4.0 – 2026-12-01
- EN: Each plant has a **Start Turbo** button and a **Turbo status** sensor. Turbo starts or joins a short TSUN live window and updates the existing PV and battery power sensors. The integration returns to regular cloud updates when the window ends or the connection is interrupted.
- DE: Jede Anlage hat einen Button **Turbo starten** und einen Sensor **Turbo-Status**. Turbo startet oder übernimmt ein kurzes TSUN-Livefenster und aktualisiert die vorhandenen Sensoren für PV- und Batterieleistung. Nach Ablauf oder Verbindungsabbruch kehrt die Integration zur normalen Cloud-Abfrage zurück.

## 0.3.7 – 2026-11-18
- EN: Voltage and current of the PV inputs and of the output are now enabled by default. Before, they were disabled and easy to miss when turning them on by hand. On existing installations they are turned on once by the update; sensors you disabled yourself stay off.
- DE: Spannung und Strom der PV-Eingänge und des Ausgangs sind jetzt standardmäßig aktiviert. Bisher waren sie deaktiviert und beim Aktivieren von Hand leicht zu übersehen. Bei bestehenden Installationen schaltet das Update sie einmalig ein; Sensoren, die du selbst deaktiviert hast, bleiben aus.
- EN: Detail sensors of the device screen are now created as soon as the cloud lists the field, even if its value happens to be empty when Home Assistant starts; they show as unknown until a value arrives. Before, such a sensor was missing until the next start. The smart meter fields still need a value.
- DE: Detailsensoren vom Geräte-Bildschirm werden jetzt angelegt, sobald die Cloud das Feld nennt, auch wenn der Wert beim Start von Home Assistant gerade leer ist; bis ein Wert kommt, zeigen sie „unbekannt“. Bisher fehlte so ein Sensor bis zum nächsten Start. Die Felder des Smart Meters brauchen weiterhin einen Wert.
- EN: Docs: the grid power is negative on feed-in, confirmed by a second user with a Shelly Pro 3EM.
- DE: Doku: Die Netzleistung ist bei Einspeisung negativ, von einem zweiten Nutzer mit Shelly Pro 3EM bestätigt.

## 0.3.6 – 2026-11-14
- EN: Further storage units also get their own battery power (from the device screen, positive = charging, sign from the unit's battery status) and PV power (total of the PV inputs). The main device is unchanged.
- DE: Weitere Speicher bekommen außerdem eigene Akkuleistung (vom Geräte-Bildschirm, positiv = Laden, Vorzeichen aus dem Akkustatus des Speichers) und PV-Leistung (Summe der PV-Eingänge). Das Hauptgerät bleibt unverändert.

## 0.3.5 – 2026-11-14
- EN: Further storage units of a plant are no longer linked to the plant device. Home Assistant showed them as "connected via" the first unit, which looked like an expansion battery; they are separate DCUs. Existing links are removed automatically.
- DE: Weitere Speicher einer Anlage sind nicht mehr mit dem Anlagengerät verknüpft. Home Assistant zeigte sie als „verbunden über“ den ersten Speicher, was wie ein Erweiterungsakku aussah; es sind eigenständige DCUs. Bestehende Verknüpfungen werden automatisch entfernt.
- EN: Further storage units also get their own PV energy and charged/discharged energy (today and total) and the device time of their values (diagnostic). Their state of charge now comes from the unit's device screen when available. On a system with one unit these device values are identical to the plant values; the main device is unchanged.
- DE: Weitere Speicher bekommen außerdem eigene PV-Energie und geladene/entladene Energie (heute und gesamt) sowie die Gerätezeit ihrer Werte (Diagnose). Ihr Ladestand kommt jetzt vom Geräte-Bildschirm des Speichers, wenn verfügbar. Bei einem System mit einem Speicher sind diese Gerätewerte identisch mit den Anlagenwerten; das Hauptgerät bleibt unverändert.

## 0.3.4 – 2026-11-14
- EN: Plants and storage units that the TSUN cloud no longer lists (for example a unit removed from the plant for a repair, moved to another plant, or a deleted plant) are now disabled in Home Assistant first and removed together with their entities only after 30 days. If the cloud lists them again, they are enabled again with their history. This only happens after a successful update that returned at least one plant. Stale devices can also be deleted by hand in the device page.
- DE: Anlagen und Speicher, die die TSUN-Cloud nicht mehr nennt (zum Beispiel ein Speicher, der für eine Reparatur aus der Anlage genommen, in eine andere Anlage verschoben oder eine gelöschte Anlage), werden in Home Assistant jetzt zuerst deaktiviert und erst nach 30 Tagen samt Entitäten entfernt. Nennt die Cloud sie wieder, werden sie mit ihrer Historie wieder aktiviert. Das passiert nur nach einem erfolgreichen Update, das mindestens eine Anlage geliefert hat. Veraltete Geräte lassen sich außerdem von Hand auf der Geräteseite löschen.
- EN: Storage units of a plant are now told apart by their cloud device id instead of their position in the list: the first unit seen stays the main device of the plant even if the list order changes, further units keep their number ("storage 2", …). Because of this the entities of "storage 2" from 0.3.3 are replaced by new ones (only relevant if you used 0.3.3 with two units in one plant). New devices and re-enabled ones are picked up automatically by a reload.
- DE: Speicher einer Anlage werden jetzt an ihrer Cloud-Geräte-ID erkannt statt an der Position in der Liste: Der zuerst gesehene Speicher bleibt das Hauptgerät der Anlage, auch wenn sich die Reihenfolge der Liste ändert, weitere Speicher behalten ihre Nummer („storage 2“, …). Deshalb werden die Entitäten von „storage 2“ aus 0.3.3 durch neue ersetzt (nur relevant, wenn du 0.3.3 mit zwei Speichern in einer Anlage genutzt hast). Neue und wieder aktivierte Geräte werden automatisch durch ein Neuladen übernommen.
- EN: Every further storage unit of a plant now also gets its own state of charge, remaining energy and battery status (from the device list), not only the detail sensors.
- DE: Jeder weitere Speicher einer Anlage bekommt jetzt auch eigenen Ladestand, eigene Restenergie und eigenen Akkustatus (aus der Geräteliste), nicht nur die Detailsensoren.

## 0.3.3 – 2026-11-13
- EN: Several storage units in one plant (for example two DCU2000Lite): every further unit now gets its own device ("storage 2", …) with the detail sensors (voltage, current, temperatures, cell voltages, SOH, …) and the logger signal level. Before, only the first unit's details were read. The entities of the first unit are unchanged. Not yet verified on a system with two units; new units appear after a reload of the integration.
- DE: Mehrere Speicher in einer Anlage (zum Beispiel zwei DCU2000Lite): Jeder weitere Speicher bekommt jetzt ein eigenes Gerät („storage 2“, …) mit den Detailsensoren (Spannung, Strom, Temperaturen, Zellspannungen, SOH, …) und der Signalstufe des Loggers. Bisher wurden nur die Details des ersten Geräts gelesen. Die Entitäten des ersten Geräts bleiben unverändert. An einem System mit zwei Geräten noch nicht geprüft; neue Geräte erscheinen nach einem Neuladen der Integration.

## 0.3.2 – 2026-11-09
- EN: Battery health (SOH), minimum/maximum cell voltage, remaining capacity (Ah) and depth of discharge are now regular sensors instead of diagnostic ones, so they show up in dashboards and device cards. Firmware, output state, logger signal level and meter type stay diagnostic. Suggested by a tester.
- DE: Zustand (SOH), min./max. Zellspannung, Restkapazität (Ah) und Entladetiefe sind jetzt normale Sensoren statt Diagnosewerte und erscheinen damit in Dashboards und auf der Geräteseite. Firmware, Ausgangszustand, Signalstufe des Loggers und Zählertyp bleiben Diagnose. Anregung eines Testers.

## 0.3.1 – 2026-11-09
- EN: Voltages and currents are displayed with two decimals (a voltage of 50.43 V was shown as 50 V in some views; the value itself was always exact).
- DE: Spannungen und Ströme werden mit zwei Nachkommastellen angezeigt (50,43 V erschien in manchen Ansichten als 50 V; der Wert selbst war immer exakt).
- EN: The house-connection totals (grid import / export / consumption) are now disabled by default for new installations: on the only system seen so far they were the smart meter's own counters divided by 1000 with import and export swapped. Not suitable for the energy dashboard. Existing entities are not changed.
- DE: Die Zähler zum Hausanschluss (Bezug / Einspeisung / Verbrauch gesamt) sind für neue Installationen jetzt standardmäßig deaktiviert: Beim einzigen bisher gesehenen System waren es die Zählerstände des Smart Meters geteilt durch 1000 mit vertauschtem Bezug und Einspeisung. Für das Energie-Dashboard nicht geeignet. Bestehende Entitäten bleiben unverändert.
- EN: New, disabled by default: smart meter type and per-phase power from the device screen.
- DE: Neu, standardmäßig deaktiviert: Zählertyp und Leistung je Phase vom Geräte-Bildschirm.
- EN: The logger signal sensor is renamed to "Logger signal level"; its scale is unclear (the app shows a different number). README: the PV temperatures are those of the MPPT inputs inside the DCU, and values of one update can come from slightly different moments.
- DE: Der Logger-Sensor heißt jetzt "Signalstufe des Loggers"; die Skala ist unklar (die App zeigt eine andere Zahl). README: Die PV-Temperaturen sind die der MPPT-Eingänge im Inneren der DCU, und Werte eines Updates können aus leicht unterschiedlichen Zeitpunkten stammen.

## 0.3.0 – 2026-11-08
- EN: New battery detail sensors from the app's device screen (voltage, current, min/max temperature, health SOH, min/max cell voltage, remaining capacity in Ah, depth of discharge, work mode), PV1/PV2 and output values, firmware versions and the logger's Wi-Fi signal. They are created only if the cloud delivers a value. This works with a normal (end-user) account.
- DE: Neue Akku-Detailsensoren vom Geräte-Bildschirm der App (Spannung, Strom, Min-/Max-Temperatur, Zustand SOH, min./max. Zellspannung, Restkapazität in Ah, Entladetiefe, Arbeitsmodus), PV1/PV2- und Ausgangswerte, Firmware-Versionen und das WLAN-Signal des Loggers. Sie werden nur angelegt, wenn die Cloud einen Wert liefert. Funktioniert mit einem normalen Endkunden-Konto.
- EN: Experimental house-connection sensors (consumption, grid power, grid import/export/consumption totals), only if a smart meter reports to the cloud. Grid power: positive = import; the sign for feed-in is still to be verified.
- DE: Experimentelle Sensoren zum Hausanschluss (Verbrauch, Netzleistung, Zähler für Bezug/Einspeisung/Verbrauch), nur wenn ein Smart Meter an die Cloud meldet. Netzleistung: positiv = Bezug; das Vorzeichen bei Einspeisung ist noch zu prüfen.

## 0.2.5 – 2026-11-08
- EN: Diagnostics now also redact station, device and gateway IDs, set-up dates, time zone and country code, and the station ID is no longer used as a key. README: delete the `home_assistant` / `custom_components` block (added by Home Assistant, lists all your integrations) before sharing a diagnostics file.
- DE: Die Diagnose schwärzt jetzt auch Stations-, Geräte- und Gateway-IDs, Einrichtungsdaten, Zeitzone und Ländercode; die Stations-ID dient nicht mehr als Schlüssel. README: Den Block `home_assistant` / `custom_components` (von Home Assistant ergänzt, listet alle Integrationen) vor dem Teilen der Diagnosedatei löschen.

## 0.2.4 – 2026-11-07
- EN: The device report is now available in the integration's *Configure* dialog (menu: *Create device report*), with the links and copyable text shown right in the dialog. The button remains and creates a notification.
- DE: Der Geräte-Bericht ist jetzt im *Konfigurieren*-Dialog der Integration verfügbar (Menü: *Geräte-Bericht erstellen*), mit Links und kopierbarem Text direkt im Dialog. Der Knopf bleibt und erzeugt eine Benachrichtigung.
- EN: Device report e-mail is now compact but complete: it lists device types, product IDs and only the fields that are new compared to a known DCU2000Lite, instead of being cut off. The GitHub issue and the copyable text in Home Assistant still contain the full structure.
- DE: Die E-Mail des Geräte-Berichts ist jetzt kompakt, aber vollständig: Sie nennt Gerätetypen, Produkt-IDs und nur die Felder, die gegenüber einem bekannten DCU2000Lite neu sind, statt abgeschnitten zu werden. Das GitHub-Issue und der kopierbare Text in Home Assistant enthalten weiterhin die volle Struktur.
- EN: The report dialog now explains that the e-mail holds only a short summary and that the full report text should be pasted into it if the device differs from a DCU2000Lite.
- DE: Der Berichts-Dialog erklärt jetzt, dass die E-Mail nur eine Kurzfassung enthält und bei Abweichung von einer DCU2000Lite der volle Berichtstext eingefügt werden sollte.

## 0.2.3 – 2026-11-07
- EN: Setup dialog: the password field is now masked, and the e-mail address is kept after a failed login (the password is never kept).
- DE: Einrichtungsdialog: Das Passwortfeld ist jetzt maskiert, und die E-Mail-Adresse bleibt nach einer fehlgeschlagenen Anmeldung stehen (das Passwort nie).

## 0.2.2 – 2026-11-07
- EN: *Last cloud update* now uses `lastUpdateTime` (moves every 5 minutes with the data) instead of `updateTime` (only about every 30 minutes). Measured over one hour; the data lags real time by roughly 3-10 minutes.
- DE: *Letzte Cloud-Aktualisierung* nutzt jetzt `lastUpdateTime` (läuft alle 5 Minuten mit den Daten) statt `updateTime` (nur etwa alle 30 Minuten). Über eine Stunde gemessen; die Daten hinken der Echtzeit etwa 3-10 Minuten hinterher.

## 0.2.1 – 2026-11-06
- EN: New sensors *PV energy total*, *Charged total*, *Discharged total* (lifetime counters from the cloud, `total_increasing`; suited for the Energy dashboard).
- DE: Neue Sensoren *PV-Energie gesamt*, *Geladen gesamt*, *Entladen gesamt* (Lebenszeitzähler aus der Cloud, `total_increasing`; geeignet für das Energie-Dashboard).
- EN: Fix: a wrong password is answered by the cloud with HTTP 412 (`AUTH_INVALID_USERNAME_OR_PASSWORD`); this now correctly triggers the re-authentication dialog instead of endless "unavailable". Verified: refresh tokens work.
- DE: Korrektur: Bei falschem Passwort antwortet die Cloud mit HTTP 412 (`AUTH_INVALID_USERNAME_OR_PASSWORD`); das löst jetzt korrekt den Neuanmelde-Dialog aus statt dauerhaft „nicht verfügbar“. Geprüft: Refresh-Tokens funktionieren.

## 0.2.0 – unreleased / unveröffentlicht
- EN: First public structure. Domain `tsun_smart_unofficial`, config flow with re-auth and options (update interval 5–60 min), sensors for SoC, battery power (signed), remaining energy, PV power, daily energy, status; *Online* binary sensor; redacted diagnostics; English and German translations. Tested on a DCU2000Lite only. Button *Prepare device report* creates a prefilled GitHub issue link (structure only, nothing sent automatically).
- DE: Erste öffentliche Struktur. Domain `tsun_smart_unofficial`, Config-Flow mit Neuanmeldung und Optionen (Intervall 5–60 min), Sensoren für SoC, Akkuleistung (mit Vorzeichen), verbleibende Energie, PV-Leistung, Tagesenergie, Status; Binärsensor *Online*; geschwärzte Diagnose; englische und deutsche Übersetzungen. Nur am DCU2000Lite getestet. Knopf *Geräte-Bericht vorbereiten* erzeugt einen vorausgefüllten GitHub-Issue-Link (nur Struktur, nichts wird automatisch gesendet).

## 0.1.0 – internal / intern
- EN/DE: Private prototype (`tsun_smart`) / Privater Prototyp (`tsun_smart`).
