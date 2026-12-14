![AbfuhrInfoLokal](https://raw.githubusercontent.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/main/assets/abfuhrinfolokal-banner.png)

Alle eigenen Laufzeitdateien liegen ausschließlich in `/config/custom_components/abfuhrinfolokal/data/`. HACS `persistent_directory: data` schützt diesen Ordner bei regulären Updates. Frühere eigene Laufzeitverzeichnisse werden nach verifizierter Übernahme bereinigt; konkurrierende ältere Dateien bleiben getrennt im Migrationsarchiv innerhalb von `data/` erhalten und werden nicht automatisch als aktueller Stand übernommen. Unbekannte fremde Dateien bleiben unangetastet. HA-verwaltete Storage-/Registrierungsdaten und externe Kalenderquellen bleiben bestehen. Sichere vor Updates die gesamte HA-Konfiguration unabhängig; bei manueller Aktualisierung darf `data/` nicht ersetzt oder gelöscht werden.

Manuelle Datensicherungen werden mit Tagesdatum (AbfuhrInfoLokal-Backup-YYYYMMDD.json) angelegt. Sicherungen verschiedener Tage bleiben erhalten; Wiederherstellen zeigt Datum, Art und Grund an. Die Kalenderüberwachung betrachtet aktive Quellen einzeln. Warnungen und Erinnerungen können global oder für einzelne Datenquellenbereiche eingerichtet werden.


Mehrere aktive Datenquellen mit unabhängigen Wechselbereichen; synchronisierte Kartenauswahl, keine roten Hilfsmarkierungen, quellenbezogene A-Statussymbole. 20 Standardabfallarten, bestehende Zuordnungen bleiben erhalten. Import und Widerruf benötigen eine ausdrückliche Bestätigung; Speichern bei automatischen Einstellungen erst nach Änderung.

# AbfuhrInfoLokal

**Version 0.1.3 – Prod**

[English](https://github.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/blob/main/README_EN.md)

## Abfuhrtermine einfach im Blick behalten

AbfuhrInfoLokal ist eine Integration für Home Assistant zur lokalen Verwaltung, Anzeige und Überwachung von Abfuhrterminen.

Individuell gestaltbare Dashboard-Karten, automatische Abfuhrerinnerungen und die Überwachung der verfügbaren Kalenderdaten helfen dabei, keine Abholung zu verpassen.

Die Einrichtung und Verwaltung erfolgen vollständig über die Benutzeroberfläche von Home Assistant. Zusätzliche Helfer, Automationen oder Scripts sind für die grundlegenden Funktionen nicht erforderlich.

## Funktionen im Überblick

- Optionaler Import geprüfter URL-Kalender in bestehende lokale Home-Assistant-Kalender mit Vorschau und Duplikatprüfung.
- Import von Abfuhrkalendern über ICS-Dateien, ZIP-Archive, Internetadressen oder vorhandene Home-Assistant-Kalender.
- Individuelle Abfallarten, Farben, Tonnen, Container und eigene Bilder.
- Bilderkatalog mit 40 klassischen und 3D-Tonnen-/Containerbildern in zehn Farben, weiteren Symbolen und eigenen Bildern. Filter nach Typ, Farbe und Name.
- Drei unabhängig konfigurierbare Dashboard-Karten.
- Individuell einstellbare Abfuhrerinnerungen.
- Überwachung der verbleibenden Abfuhrtermine.
- Optionale automatische Kalenderprüfung und Aktualisierung.
- Optionaler automatischer Datenquellenwechsel.
- Bestätigung erfolgter oder ausgefallener Abholungen.
- Datensicherung und Wiederherstellung.
- Lokale Datenverarbeitung ohne verpflichtende Cloud-Dienste; freiwillige URL-Analyse standardmäßig deaktiviert.
- Unterstützung von Deutsch und Englisch sowie hellen und dunklen Designs.

- Bildposition je Kartentyp und Darstellungsgröße, ausgerichtete Tonnenbilder, einzeiliges Datum unter dem Bildbereich, dezente Trennlinien bei mehreren Tonnen mit gleichem Termin, Kurzinfo beim Anklicken oder Antippen und individuelle Mouse-over-Hinweise. Bild und Abfallname sind oben bündig; bei der Kompaktübersicht „Nach dem Text – Links“ wird der Bildabstand je Eintrag bestimmt.
- Zentrale URL-Kalendererkennung mit Auswahl mehrerer gültiger Kalender.
- Eigene SVG-, PNG-, WebP-, JPEG- und GIF-Bilder einschließlich Rasteranimationen.

- Zusätzliche Abholtermine, etwa Sperrmüll, mit optionaler einmaliger Erinnerung.
- Unabhängige Kalenderüberwachung und Internetkalender-Aktualisierung mit einstellbaren Prüfintervallen.

- Kompaktübersicht mit Sortierung nach Termin, Name oder verbleibenden Abholungen und wählbarer Richtung.
- Jährlicher Prüfzeitraum mit Tages- und Monatsauswahl; gespeicherte URL-Freigaben je Adresse.

- Mehrere unabhängige Kalenderquellen und Mehrfachauswahl pro Dashboard-Karte.

## Dashboard-Karten

**Minimalansicht**

Platzsparende Anzeige des nächsten Abholtages mit allen anstehenden Abfallarten.

**Kompaktübersicht**

Alle Abfallarten mit ihrem jeweils nächsten Abholtermin auf einen Blick. Alle Einträge des nächsten Abholtages können ohne doppelte Einträge hervorgehoben werden.

**Abfuhrvorschau**

Chronologische Übersicht aller Abholtermine innerhalb eines individuell einstellbaren Zeitraums.

Wähle die Datenquellen im Karteneditor aus. Unter „Individuelle Abfallartenauswahl“ kannst Du Abfallarten oder „Alle Abfallarten“ auswählen, bei Kompaktübersicht und Abfuhrvorschau die Anzahl festlegen und Einträge über Pfeile verschieben. Quellenangaben sind optional und pro Karte benennbar. Nur ausgewählte Quellen werden angezeigt. Wähle die zentrale Darstellungsgröße direkt über die Größenvorschau. Zentrale Darstellungswerte gelten standardmäßig; deaktiviere die zentrale Steuerung ausdrücklich für individuelle Werte, die beim Umschalten erhalten bleiben. Nicht importierte Favoriten können bei eindeutiger Zuordnung durch einen Administrator direkt importiert werden, andernfalls über den Importassistenten.

![AbfuhrInfoLokal – Dashboard-Karten, Statussymbole, Behälterfarben und Bauformen (Beispiele)](https://raw.githubusercontent.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/main/assets/card-overview-de.png)

Die automatische URL-Kalenderaktualisierung ist von der Quellenumschaltung unabhängig. Bei wenigen verbleibenden Abholungen zeigt A den Aktivierungsstatus; ein rotes X meldet eine fehlende geeignete URL-Quelle im selben Bereich.

## Installation

[Bedienungsanleitung (PDF)](AbfuhrInfoLokal-Bedienungsanleitung-DE.pdf)

AbfuhrInfoLokal kann über HACS installiert werden. Die anschließende Einrichtung erfolgt in Home Assistant unter „Geräte & Dienste“.

## Datenschutz

Alle Kalenderdaten und Einstellungen werden lokal verarbeitet und gespeichert. Internetzugriffe erfolgen im Rahmen der eingerichteten Online-Kalenderfunktionen. Nur nach ausdrücklicher Freigabe werden die angegebene öffentliche Kalender-URL (max. 255 Zeichen) und das Ergebnis der Jahreswechsel-Erkennung per HTTPS an AbfuhrInfoLokal übermittelt. Keine weiteren Home-Assistant-, Geräte- oder Nutzungsdaten werden übermittelt. Der Hosting-Provider kann die IP-Adresse technisch bedingt protokollieren. Die Freigabe kann unter Datenquellen widerrufen werden; bereits übermittelte URLs bleiben beim Empfänger gespeichert. Übermittlungsfehler beeinträchtigen den Kalenderimport nicht.

Datenquellenbereiche begrenzen den automatischen Quellenwechsel auf ausdrücklich zugeordnete Kalender. Die Karten können mehrere Quellen oder Bereiche anzeigen. Besondere Abfallarten und 4-Rad-Container werden separat erkannt; vorhandene individuelle Zuordnungen bleiben erhalten.

## Support und Unterstützung

Fragen, Verbesserungsvorschläge und Fehlermeldungen können über [GitHub](https://github.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/issues) eingereicht werden.

Wenn dir AbfuhrInfoLokal gefällt und du die Weiterentwicklung unterstützen möchtest, freue ich mich über einen Kaffee.

[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-Support%20Development-FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://buymeacoffee.com/muschelschubser26)
