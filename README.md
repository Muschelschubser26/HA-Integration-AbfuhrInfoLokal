![AbfuhrInfoLokal](https://raw.githubusercontent.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/main/assets/abfuhrinfolokal-banner.png)

Alle eigenen Laufzeitdateien liegen ausschließlich in `/config/custom_components/abfuhrinfolokal/data/`. HACS `persistent_directory: data` schützt diesen Ordner bei regulären Updates. Frühere eigene Laufzeitverzeichnisse werden nach verifizierter Übernahme bereinigt; konkurrierende ältere Dateien bleiben getrennt im Migrationsarchiv innerhalb von `data/` erhalten und werden nicht automatisch als aktueller Stand übernommen. Unbekannte fremde Dateien bleiben unangetastet. HA-verwaltete Storage-/Registrierungsdaten und externe Kalenderquellen bleiben bestehen. Sichere vor Updates die gesamte HA-Konfiguration unabhängig; bei manueller Aktualisierung darf `data/` nicht ersetzt oder gelöscht werden.

Manuelle Datensicherungen werden mit Tagesdatum (AbfuhrInfoLokal-Backup-YYYYMMDD.json) angelegt. Sicherungen verschiedener Tage bleiben erhalten; Wiederherstellen zeigt Datum, Art und Grund an. Die Kalenderüberwachung bewertet die zusammengeführten Termine pro Abfuhrbereich. Warnungen und Erinnerungen können global oder für einzelne Abfuhrbereiche eingerichtet werden.


Abfuhrbereiche werden an einer Stelle verwaltet. Zugeordnete Kalender und eigene Abholtermine bilden den zentralen Abfuhrkalender; die Karten und Statussymbole verwenden diese Terminbasis. 20 Standardabfallarten, bestehende Zuordnungen bleiben erhalten. Import und Widerruf benötigen eine ausdrückliche Bestätigung; Speichern bei automatischen Einstellungen erst nach Änderung.

# AbfuhrInfoLokal

**Version 0.1.5**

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
- Datenverwaltung → Datensicherung bietet Erstellen, Wiederherstellen und Löschen. Du kannst mehrere manuelle Tagessicherungen nach Prüfung gemeinsam löschen. Automatische Sicherungen bleiben erhalten.
- Unter **Kalender und Datenquellen → Datenquellen verwalten** kannst Du Quellen umbenennen und importierte Dateien oder URL-Kalender nach Bestätigung löschen. Lokale Home-Assistant-Kalender sind geschützt. Die zentrale Liste wird aus den verbleibenden Quellen neu aufgebaut.
- Beim Import kannst Du eine neue Quelle direkt einem vorhandenen Abfuhrbereich zuordnen.
- Du kannst jederzeit zusätzliche ICS-Dateien und URL-Kalender importieren, auch wenn noch bisherige Abholtermine ausstehen. Ergänze Termine in eingebundenen lokalen HA-Kalendern direkt dort. Ordne zusammengehörige Quellen einem Abfuhrbereich zu: gültige Termine werden jahresübergreifend zusammengeführt; eine nicht aktualisierte URL allein löst keine Warnung bei ausreichender Terminversorgung aus. Die automatische URL-Prüfung arbeitet bei Aktivierung ganzjährig.
- Unter **Karten – Einstellungen → Statussymbole** ist „Uhrsymbol anzeigen“ standardmäßig aus. Die Markierung reicht bei geöffneten Details bis zum Rand des gewählten Eintrags.
- Die Integration deaktiviert Sensoren und Bestätigungssensoren ohne anstehende oder offene Termine und aktiviert sie bei Bedarf wieder. Manuelle Deaktivierungen bleiben erhalten.
- Ressourcenschonende Aktualisierung: bei relevanten Änderungen und Tageswechseln, zur Abfuhrzeit sowie zum eingestellten Erinnerungs- oder URL-Prüftermin. Lokale HA-Kalender werden gezielt bei Änderung gelesen; ein Sicherheitsabruf erfolgt stündlich. Bei einem Fehler werden je Kalenderentität höchstens drei Wiederholungen nach 30, 60 und 120 Sekunden geplant (jeweils nach Ende des vorherigen Abrufs). Danach erst beim stündlichen Sicherheitsabruf oder bei einer relevanten Kalenderänderung erneut lesen. Der letzte Datenstand bleibt erhalten; nach ausgeschöpften Versuchen wird einmal pro zusammenhängendem Ausfall gewarnt.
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

Die Terminversorgung wird je Abfallart aus allen zugeordneten Kalendern berechnet. Bei wenigen verbleibenden Abholungen zeigt ! die Warnung und A/X die verfügbare automatische Fortführung bzw. fehlende Möglichkeit. Tippe auf das Tonnenbild für die aktuellen Statussymbole, Quellen und Restterminzahlen.


Datenquellen desselben Abfuhrbereichs bilden einen zentralen Abfuhrkalender mit chronologischer Terminliste ohne doppelte Abholungen. Eigene Abholtermine kannst du einem Bereich zuordnen. Ordne Terminnamen quellenübergreifend den Abfallarten zu. Die Karten verwenden die gemeinsame Liste; einzelne Quellen bleiben als bewusste Filter verfügbar. Neue individuelle Abfallarteneinträge berücksichtigen standardmäßig alle ausgewählten Quellen.

Datenquellen können optional einen individuellen Namen erhalten und unter **Kalender und Datenquellen → Datenquellen verwalten → Datenquellen umbenennen** umbenannt werden. Die Kartenauswahl bestimmt auch den Status der jeweiligen Abfallart.

## Installation

[Bedienungsanleitung (PDF)](AbfuhrInfoLokal-Bedienungsanleitung-DE.pdf)

AbfuhrInfoLokal kann über HACS installiert werden. Die anschließende Einrichtung erfolgt in Home Assistant unter „Geräte & Dienste“.

## Datenschutz

Alle Kalenderdaten und Einstellungen werden lokal verarbeitet und gespeichert. Internetzugriffe erfolgen im Rahmen der eingerichteten Online-Kalenderfunktionen. Nur nach ausdrücklicher Freigabe werden die angegebene öffentliche Kalender-URL (max. 255 Zeichen) und das Ergebnis der Jahreswechsel-Erkennung per HTTPS an AbfuhrInfoLokal übermittelt. Keine weiteren Home-Assistant-, Geräte- oder Nutzungsdaten werden übermittelt. Der Hosting-Provider kann die IP-Adresse technisch bedingt protokollieren. Die Freigabe kann unter Datenquellen widerrufen werden; bereits übermittelte URLs bleiben beim Empfänger gespeichert. Übermittlungsfehler beeinträchtigen den Kalenderimport nicht.

Die Zuordnung der Kalender begrenzt die automatische Fortführung auf ausdrücklich zugelassene Quellen. Erschöpfte zugeordnete URL-Kalender bleiben für die Suche nach Folgeterminen gespeichert. Die Karten können mehrere Quellen oder Bereiche anzeigen. Besondere Abfallarten und 4-Rad-Container werden separat erkannt; vorhandene individuelle Zuordnungen bleiben erhalten.

## Support und Unterstützung

Fragen, Verbesserungsvorschläge und Fehlermeldungen können über [GitHub](https://github.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/issues) eingereicht werden.

Wenn dir AbfuhrInfoLokal gefällt und du die Weiterentwicklung unterstützen möchtest, freue ich mich über einen Kaffee.

[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-Support%20Development-FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://buymeacoffee.com/muschelschubser26)
