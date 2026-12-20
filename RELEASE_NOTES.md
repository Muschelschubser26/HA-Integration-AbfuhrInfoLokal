# AbfuhrInfoLokal 0.1.5

## Deutsch

- **Kalender jederzeit ergänzen:** Importiere weitere ICS-Dateien oder URL-Kalender schon vor der letzten Abholung. Füge lokale Abholtermine direkt im eingebundenen HA-Kalender hinzu. Ordne zusammengehörige Quellen einem Abfuhrbereich zu.
- **Neue Prioritätslogik:** Gültige Termine aller zugeordneten Quellen haben Vorrang vor dem Status einer einzelnen URL. Der zentrale Abfuhrkalender führt die Termine jahresübergreifend und ohne Duplikate zusammen. Bei ausreichender Terminversorgung erzeugt eine noch nicht aktualisierte URL allein keine Warnung.
- Ganzjährige automatische URL-Prüfung und optionale automatische Übernahme eindeutig erkannter und zugeordneter Termine; häufigere Prüfungen zum Jahreswechsel bleiben optional.
- **Ressourcenschonende, ereignisgesteuerte Architektur:** Keine regelmäßige Neuberechnung im Sekundenbereich. Aktualisierung bei tatsächlichen Änderungen, Tageswechsel, Abfuhrzeit und fälligen Erinnerungen. URL-Prüfung nur zum konfigurierten Zeitpunkt; lokale Kalender werden bei Änderung sowie einmal pro Stunde zur Sicherheit gelesen. Bei einem Fehler werden je Kalenderentität höchstens drei Wiederholungen nach 30, 60 und 120 Sekunden geplant (jeweils nach Ende des vorherigen Abrufs). Danach erst beim stündlichen Sicherheitsabruf oder bei einer relevanten Kalenderänderung erneut lesen. Der letzte Datenstand bleibt erhalten; nach ausgeschöpften Versuchen wird einmal pro zusammenhängendem Ausfall gewarnt.
- Verbesserte Karten-, Abholhistorie-, Abfallarten- und Datenquellenverwaltung; Kartenreset mit Sicherung und korrigierten Standardwerten. Vorhandene individuelle Einstellungen bleiben erhalten.
- Kontextbezogene Hilfen und beide Bedienungsanleitungen aktualisiert.

Vor dem Update eine vollständige Home-Assistant-Sicherung erstellen. Bei manuellen Updates den bestehenden Ordner `data` erhalten.

## English

- **Add calendars at any time:** Import additional ICS files or URL calendars before the last collection. Add dates directly to connected local HA calendars. Assign related sources to a collection area.
- **New priority logic:** Valid dates from all assigned sources take precedence over the status of an individual URL. The central collection calendar combines dates across years without duplicates. An outdated URL alone does not cause a warning when collection coverage is sufficient.
- Year-round automatic URL checks and optional automatic import of reliably recognised and mapped dates; more frequent checks at the year change remain optional.
- **Resource-conscious, event-driven architecture:** No frequent recalculation. Updates on changes, midnight, collection times and due reminders. URL checks only when configured and due; local calendars are read on change and once per hour for safety. On failure, each calendar entity gets at most three retries after 30, 60 and 120 seconds (measured from the end of the previous read). The next read is triggered by the hourly safety check or a relevant calendar change. Cached dates are retained; after the attempts are exhausted, one warning is logged per continuous outage.
- Improved card, collection history, waste type and source management; card reset with backup and corrected defaults. Existing individual settings are retained.
- Updated context help and both user manuals.

Create a full Home Assistant backup before updating. For manual updates, retain the existing `data` folder.
