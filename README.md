<p align="center"><img src="assets/abfuhrinfolokal-banner.png" alt="AbfuhrInfoLokal" width="100%"></p>

# AbfuhrInfoLokal

**0.1.0 – Erste stabile Veröffentlichung**

[English](README_EN.md) · [Änderungen](CHANGELOG.md) · [Fehler melden](https://github.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/issues)

[Funktionen](#funktionen) · [Screenshots](#screenshots) · [HACS](#installation-über-hacs) · [Release Notes](RELEASE_NOTES.md) · [Dokumentation](Docs/Dokumentation.zip)

Lokale Abfuhrinformationen für Home Assistant. Verwendet einen vorhandenen lokalen Kalender oder importiert ICS/ZIP aus einer lokalen Datei oder explizit angegebenen HTTP(S)-URL. Keine Telemetrie. Importvorschau und bestätigte Zuordnung; Anzeigenamen unabhängig von Kalenderbezeichnungen.

## Funktionen

Lokale Kalender, ICS-/ZIP-Import mit Vorschau; konfigurierbare Abfallarten, Abfuhrzeiten, Erinnerungen, Bestätigung und Historie; drei eigenständige Dashboard-Karten.

## Neu in R0013

- Offizielles Icon (1254 × 1254 px, RGBA) und Banner (2172 × 724 px) im freigegebenen Master-Design. Im Banner wird das identische Original-Icon proportional skaliert eingebettet, nicht neu gezeichnet. Home-Assistant-Variante 256 × 256 px.
- Minimalansicht: äußeres Layout auf Grid umgestellt, native Abschnitts-Zeilenhöhe übernommen; bei HA-Grid-Einbindung wird die zugewiesene Höhe genutzt. Automatische Zeilenhöhe, Einzelrahmen und Innenlayout bleiben erhalten. Nutzertests für R0013 erfolgreich.

## Neu in R0012

- „Aktive Datenquelle auswählen“ und „Automatischer Datenquellenwechsel“ bearbeiten dieselbe Einstellung. Speichern synchronisiert beide Dialoge; Abbrechen oder ein nicht verfügbarer Kalender verändert sie nicht. Benachrichtigungsarten bleiben im eigenen Dialog.
- Statussymbol A statt Aktualisierungspfeilen und Haken in allen Karten: weiß auf Grün bei aktivierter automatischer Prüfung (mit oder ohne Import), weiß auf Rot bei deaktivierter Prüfung. Nur gemeinsam mit dem Warnsymbol und entsprechend dem konfigurierten Grenzwert (Standard: weniger als zwei Abholungen je Abfallart). Tooltip unterscheidet Prüf- und Importmodus. Die bestehenden separaten Sichtbarkeitseinstellungen bleiben erhalten.
- Frist direkt unter der Eingabe: „Automatische Prüfung endet spätestens am 07.01.2027.“ (Beispiel). Jahr aus demselben Prüfzyklus wie der Scheduler, Tag dynamisch aus der Eingabe. Die Prüfzeitplanung bleibt unverändert.
- Minimalansicht: oberkantenbündiges, flexibles Kartenlayout ohne festen Pixelversatz, mit einem Rahmen, intrinsischer Höhe und dynamisch erweiterbaren Zeilen. Tonnenbild und Inhalte unverändert. Die tatsächliche Ausrichtung im produktiven HA-Dashboard muss noch geprüft werden.

## Neu in R0011

- Minimalansicht mit einem Rahmen und kompakter Zeile; Uhrsymbol bei zukünftigen Terminen, nicht bei heutiger oder unbekannter Abholung. Optionale Statussymbole für wenige verbleibende Abholungen (Standard: weniger als 2 je Abfallart) und automatische Prüfung/Übernahme. Pulsierung und Live-Vorschau verwenden die Kartenlogik; Vorschau oberhalb der Parameter.
- Zusätzliche Steuerungsentitäten je Abfallart standardmäßig deaktiviert. Ausgefallen und Bestätigen kombinierbar; Zurücksetzen exklusiv und nie als Kartenschaltfläche. Allgemeine Bestätigung bleibt verfügbar. Kartenoptionen zeigen Schaltflächen nur bei freigegebenen Aktionen.
- Automatische Kalenderprüfung und Datenquellenwechsel mit unabhängiger Mehrfachauswahl der Benachrichtigungsarten. Ein passender konfigurierter URL-Kalender kann bei Freigabe auch als inaktive Quelle aktualisiert werden. Bei nachweislich leerer aktiver Quelle wird auf eine verfügbare konfigurierte Quelle gewechselt; bei Fehlern und ungelösten Abholungen kein Wechsel. Kein automatischer Rückwechsel. Adressprüfung vergleicht neue/geänderte Termine ohne Import.
- Direkte Bildauswahl mit aktueller Auswahl oben, gekürzten langen Namen, sechs speziellen SVG-Motiven und Farbvorschau. Vorschauzeiträume in Wochen und Kalendermonaten. Vollständiges Zurücksetzen mit Bestätigung und vorheriger Sicherung; Kalenderdaten löschen entfällt als Menüpunkt. Deinstallationsroutine für integrationseigene Daten und Ressourcen.
- Benutzerdateien liegen updatefest unter `/config/abfuhrinfolokal`, nicht im ausgetauschten Codeverzeichnis. Für die Bereinigung zuerst die HA-Konfiguration entfernen, dann die HACS-Dateien; statische Routen verschwinden beim HA-Neustart. Externe Kalender, fremde Dateien und Automationen bleiben unberührt. Statussymbole sind separat unter Karten – Einstellungen konfigurierbar.
- Live-HA-, HACS-, Anbieter- und reale Endgeräteprüfungen stehen aus. Die Tests verwenden HA-Doubles und Chromium.

## Neu in R0010

Die Kalenderüberwachung verwendet standardmäßig vier oder weniger ausstehende Abholungen, den gesamten Kalender und eine tägliche dauerhafte Benachrichtigung. Explizit gespeicherte Einstellungen bleiben erhalten; die bisherige implizite 28-Tage-Standardeinstellung wird durch die neue Vorgabe ersetzt. Die optionale automatische Kalenderprüfung beginnt bei weniger als vier Terminen (bei Anzahl-Überwachung: konfigurierter Schwellwert), einmal täglich zur gewählten Uhrzeit (08:00 Uhr), und endet bei ausreichend Terminen bzw. am 7. Januar des Folgejahres (konfigurierbar). Sie prüft alle Favoriten, danach eindeutige Jahresparameter. Automatischer Import ist separat freizugeben; er ist nur für die aktive URL-Datenquelle mit derselben Kalenderadresse (außer Jahresparameter), eindeutiger Kalenderdatei und bekannten Zuordnungen zulässig. Andere Favoriten und unbekannte Titel erfordern manuelle Übernahme. Die Jahresadresse wird bei zusätzlichen Terminen aktualisiert, ohne die Favoriten-ID zu ändern. Keine automatischen HTTP-Anfragen ohne Aktivierung. Prüfergebnisse können als dauerhafte Benachrichtigung angezeigt werden.

Abfuhrerinnerungen und Kalenderüberwachung unterstützen kombinierbare Benachrichtigungsarten und mehrere mobile Geräte bzw. Scripts. „Alle Geräte“ wird bei der Ausführung dynamisch aufgelöst. „Beides“ entspricht im Altbestand dauerhafter Benachrichtigung und HA-Ereignis. Die dynamischen Formulare filtern verfügbare Einträge und blenden abhängige Felder ein. Die Bildzuordnung erfolgt direkt über Tonnen, Container und weitere Bilder mit sichtbarer Auswahl; die Farbeingabe zeigt links eine dynamische Tonne bzw. einen Container. In der Datenverwaltung lassen sich Abfallarten selektiv auf Standardwerte zurücksetzen, mit Datensicherung und Bestätigung. Individuelle Daten, IDs und nicht ausgewählte Einstellungen bleiben erhalten.

## Neu in R0009

Unter „Kalender und Datenquellen“ können benannte URL-Favoriten hinzugefügt, bearbeitet und gelöscht werden. Die Adressprüfung zeigt einen blauen, grauen, grünen oder roten Zustand und zählt gültige Kalender in Archiven. Nur die bestätigte Übernahme speichert Termine; die Favoritenverwaltung verändert keine Kalenderdaten. URL- und Dateipfadfelder starten leer. Die Minimalansicht besitzt einen Rahmen, eine gemeinsame Zeitangabe und eine Zeile pro Abfallart. Optionales Pulsieren mit Zeitpunkt, Geschwindigkeit (2/3/4/6 s; Standard 3 s), Intensität und Farbe; standardmäßig deaktiviert. Die Live-Vorschau verwendet den echten Kartenrenderer, reduzierte Animationen werden berücksichtigt. Abfallarten ohne bekannten Termin sind standardmäßig sichtbar; gespeicherte Abweichungen bleiben erhalten. Je zehn farbige Tonnen- und Containerbilder, Signalgelb #FFD700. Die Zusatzfunktionen in den Optionsdialogen wurden mit Chromium und HA-Doubles geprüft, nicht auf einem laufenden Home Assistant.

## Screenshots

Original-Kartencode in Chromium mit festen Beispieldaten und simulierten HA-Elementen gerendert; keine Live-HA-Aufnahmen.

<table><tr><td width="33%" valign="top"><img src="assets/minimal.png" alt="Minimalansicht" width="100%"><br><strong>Minimalansicht</strong></td><td width="33%" valign="top"><img src="assets/compact.png" alt="Kompaktübersicht" width="100%"><br><strong>Kompaktübersicht</strong></td><td width="33%" valign="top"><img src="assets/preview.png" alt="Abfuhrvorschau" width="100%"><br><strong>Abfuhrvorschau</strong></td></tr></table>

## Installation über HACS

Repository in HACS als benutzerdefiniertes Repository der Kategorie Integration hinzufügen, Version 0.1.0 auswählen, installieren und Home Assistant neu starten.

`https://github.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal`

HACS-Datei (beide Umgebungen): `HA-Integration-AbfuhrInfoLokal.zip`. [Release Notes](RELEASE_NOTES.md).

## Manuelle Installation

1. `custom_components/abfuhrinfolokal` aus diesem Projekt vollständig nach `/config/custom_components/abfuhrinfolokal` kopieren. HA neu starten.
2. Einstellungen → Geräte & Dienste → Integration hinzufügen → AbfuhrInfoLokal. Datenquelle auswählen, Zuordnungen bestätigen und Import freigeben. Bei ICS/ZIP ggf. vollständigen Pfad angeben.
3. Dashboard bearbeiten → Karte hinzufügen → nach AbfuhrInfoLokal suchen. Es gibt drei unabhängig verwendbare Karten. Die Karten werden im Ressourcen-UI-Modus automatisch als JavaScript-Modul registriert. Falls sie nach dem Neustart nicht angeboten werden, Browser/App neu laden und unter Einstellungen → Dashboards → Ressourcen nach `/abfuhrinfolokal_static/cards.js` suchen. Im YAML-Ressourcenmodus ist die Ressource manuell als Modul einzutragen; die folgenden YAML-Konfigurationen können im manuellen Karteneditor eingefügt werden.

```yaml
type: custom:abfuhrinfolokal-minimal
```
```yaml
type: custom:abfuhrinfolokal-compact
```
```yaml
type: custom:abfuhrinfolokal-preview
use_global: false
days: 30
```

## Einstellungen und Datenquellen

Unter „Kalender und Datenquellen“ können lokaler HA-Kalender, lokale ICS-/ZIP-Datei (Upload oder Pfad) und URL unabhängig eingerichtet werden. Anschließend genau eine aktive Quelle auswählen. Beim Import werden Termine vor dem heutigen lokalen Datum ausgeschlossen; die Vorschau zeigt neue, vorhandene, geänderte und vergangene Termine. Ignorierte Originalbezeichnungen werden dauerhaft gespeichert und bei zukünftigen Importen ausgeschlossen; Vorschau und Import verwenden dieselbe gefilterte Terminliste. Die Zeitspanne zeigt die erste und letzte relevante Abholung, nicht den Beginn des Importzeitraums. „Vorhandene Termine ignorieren“ ist standardmäßig aktiv. Erst die Freigabe übernimmt Daten. Bestehende Historie bleibt erhalten. URL-Importe erfolgen ausschließlich manuell.

„Karten – Einstellungen“ verwaltet die zentralen Defaults. „Kartenansicht“ bietet Klein, Standard und Groß mit direkt auswählbaren Vorschaukarten (Rahmen und Häkchen) und Auswahl der betroffenen Kartentypen. Bei nicht unterstützter HA-Frontend-Struktur bleiben das native Dropdown und das statische Vorschaubild verfügbar. Gewöhnliche Einstellungen werden gespeichert, ohne die Integrationseinstellungen zu verlassen; das übergeordnete Menü öffnet sich wieder. Der Karteneditor zeigt wirksame Werte und erlaubt individuelle Abweichungen; die Übersichtsentität wird automatisch erkannt. Minimalansicht mit genau einem äußeren Rahmen; alle Karten standardmäßig mit Wochentag und Datum. Klein orientiert sich an einer nativen HA-Kachel (56 px bei einzeiligen Texten, mit Platz für drei Zeilen). Kompaktübersicht mit Datum und nächster Abholung, Vorschau 30 Tage ohne Monatsgruppierung. Tonnenbilder standardmäßig an, Aktionsschaltflächen aus. Minimalansicht mit einmaligem Zeitlabel und Tonnenname je Zeile; mehrere gleichzeitige Abholungen alphabetisch. Die Kompaktübersicht zeigt keine doppelte nächste Abholung für heute oder morgen.

**Kartenmigration:** Bestehende Karten ohne `use_global` folgen ab R0007 standardmäßig den zentralen Karteneinstellungen. Alte lokale Werte bleiben gespeichert, werden aber erst bei ausgeschalteter Option „Zentrale Karteneinstellungen verwenden“ wieder wirksam. Eine individuelle Änderung im Karteneditor schaltet den Modus auf individuell. Datum separat als Nicht anzeigen, Wochentag, Datum oder Wochentag und Datum; Standard für alle drei Karten: Wochentag und Datum. Explizit gespeicherte Einstellungen bleiben erhalten. Keine Karte muss neu angelegt werden.

**Sprachdaten:** `sensor.abfuhrinfolokal_naechste_abholung` und die Abfallartsensoren behalten ihren numerischen Tageswert. `sensor.abfuhrinfolokal_abholung_heute` und `sensor.abfuhrinfolokal_abholung_morgen` liefern die Abfallnamen bzw. „Keine Abholung“. Zusätzliche Attribute: `abfallart`, `abfallarten`, `datum`, `wochentag`, `tage`, `zeitangabe`, `sprechtext`, `abholstatus`. 0 = Heute, 1 = Morgen, 2 = Übermorgen, ab 3 = In X Tagen (Sprechtext; Karten behalten ihre bisherige Tagesanzeige). Entitäten bei Bedarf für Assist freigeben. Keine eigenen Sprach-Intents; VAPE-Laufzeittest steht aus. Sensor-IDs können durch die HA-Entity-Registry abweichen.

`button.abfuhrinfolokal_abholung_bestaetigen` bestätigt pro Betätigung eine heute offene Abholung alphabetisch; individuelle Entitäten bleiben verfügbar. Ersatztermin und Historie sind in der Verwaltung einsehbar bzw. bearbeitbar. Automatische Zuordnung und konfigurierte Typen bestimmen die Entitäten.

Eigene Bilder: `/config/abfuhrinfolokal/images/`, hochgeladene Kalender: `/config/abfuhrinfolokal/calendars/`, Sicherungen: `/config/abfuhrinfolokal/backups/<entry_id>/`. Alte unterstützte Rasterbilder werden kopiert, nicht gelöscht. Standardbilder gehören zum Integrationspaket. Sicherungen enthalten integrationsinterne Daten einschließlich eigener Bilder und hochgeladener Kalender; externe HA-Kalender und Dashboard-Konfigurationen nicht. Unbenutzte eigene Bilder können gelöscht werden. Vor Datenänderungen werden separate Sicherheitskopien angelegt. Bei Updates nur den Programmordner ersetzen, HA neu starten und das Frontend neu laden.

## Bekannte Grenzen dieses Teststands

- Kein Home-Assistant-Laufzeittest verfügbar; Menü, Einrichtung, Kartenregistrierung und reale Browser-/Geräteansichten müssen auf HA geprüft werden. Die HA-Mindestversion ist Zielvorgabe, nicht validierte Kompatibilität. Die Nutzertests für R0013 wurden erfolgreich abgeschlossen; unabhängige Live-HACS-Prüfung steht aus.
- Konfigurationsnavigation nach dem Quellcode von VerbrauchsMonitor R0256: native HA-Formulare, einheitliche Schaltflächen und Zurück-/Abbrechen-Logik. Live-Abgleich in Home Assistant noch erforderlich. Bei unbekannter Frontend-Struktur bleiben die nativen Bedienelemente erhalten.
- ICS-Parser unterstützt die enthaltenen Referenzfälle, nicht jede RFC-5545-Variante (insbesondere eingebettete benutzerdefinierte VTIMEZONE, RANGE-Änderungen, spezielle Kodierung). Importfenster ±730 Tage. Für neue Daten per Datei/URL Import manuell wiederholen. Keine periodische URL-Prüfung.
- Bild-Upload, Wiederherstellung und Menüführung müssen im echten HA geprüft werden. Keine eigenständige Kalenderentität. Import gleicht stabile Kalender-UIDs sowie Datum und Abfallart ab; entfernte Termine bleiben erhalten. Nicht standardkonforme Wiederverwendung einer UID kann zu Konflikten führen. Manuelle URL-Importe unterstützen maximal fünf HTTP(S)-Weiterleitungen, ohne HTTPS-Downgrade. Der Anwender hat den Friesland-Abruf für 2026 mit R0007 bis zur Importvorschau bestätigt. Für 2027 kam keine gültige ICS-Datei zurück; eine noch ausstehende Veröffentlichung ist möglich, aber nicht verifiziert. Der HTTP-Transport bleibt unverändert; die manuelle Adressprüfung validiert und puffert Kalenderdaten. Kein eigener Live-Abruf (DNS nicht verfügbar). Wiederherstellung über HA-Storage und Config Entry ist nicht vollständig transaktional.
- Referenzkalender Jever wurde anhand der im Gespräch genannten Termine rekonstruiert, ist nicht die Originaldatei. Golden-Master-Sollwerte sind fest hinterlegt.
- Veröffentlichungsworkflows und Statistik sind vorbereitet, nicht auf GitHub ausgeführt. HACS-Archiv wird separat aus der Integration gebaut.

Regressionstests: `Tests/Regressionstests.zip`; Ergebnisse: `Tests/Protokolle.zip`; technische Doku: `Docs/Dokumentation.zip`.

Support: Support@gehtdoch.eu · MIT

<!-- DOWNLOAD-STATS:START -->
## Downloadstatistik
[![Beta](https://raw.githubusercontent.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/download-statistics/beta.svg)](https://github.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/releases) [![Prod](https://raw.githubusercontent.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/download-statistics/prod.svg)](https://github.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/releases) [![Total](https://raw.githubusercontent.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/download-statistics/total.svg)](https://github.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/releases)
[![History](https://raw.githubusercontent.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/download-statistics/history.svg)](https://github.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/tree/download-statistics)

[Statistik je Release und Zeitraum](https://github.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/tree/download-statistics). Gezählt werden Downloads, keine Installationen; Badges erscheinen nach dem ersten erfolgreichen Workflow.
<!-- DOWNLOAD-STATS:END -->

Wenn die Integration hilfreich ist, kann das Projekt auf GitHub mit einem Stern unterstützt werden.

## ☕ Entwicklung unterstützen

Gefällt dir AbfuhrInfoLokal und hilft dir die Integration bei der Übersicht über deine Abfuhrtermine?

Wenn du die Weiterentwicklung unterstützen möchtest, freue ich mich über einen Kaffee. Deine Unterstützung hilft dabei, neue Funktionen zu entwickeln, Verbesserungen umzusetzen und die Integration weiter zu pflegen.

<p align="center">
  <a href="https://buymeacoffee.com/muschelschubser26">
    <img src="https://img.shields.io/badge/Buy%20Me%20a%20Coffee-Support%20Development-FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black" alt="Buy Me a Coffee">
  </a>
</p>

<p align="center">
  Vielen Dank für deine Unterstützung! ❤️
</p>
