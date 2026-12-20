## 0.1.5 – Begrenzte Kalenderwiederholungen / Bounded calendar retries

- Bei einem Fehler werden je Kalenderentität höchstens drei Wiederholungen nach 30, 60 und 120 Sekunden geplant (jeweils nach Ende des vorherigen Abrufs). Danach erst beim stündlichen Sicherheitsabruf oder bei einer relevanten Kalenderänderung erneut lesen. Der letzte Datenstand bleibt erhalten; nach ausgeschöpften Versuchen wird einmal pro zusammenhängendem Ausfall gewarnt. Unveränderte oder fachlich irrelevante Zustandsereignisse und erzwungene Aktualisierungen umgehen die Wartezeiten nicht. Das Zeitlimit von 15 Sekunden je Abruf bleibt bestehen.
- On failure, each calendar entity gets at most three retries after 30, 60 and 120 seconds (measured from the end of the previous read). The next read is triggered by the hourly safety check or a relevant calendar change. Cached dates are retained; after the attempts are exhausted, one warning is logged per continuous outage. Unchanged or irrelevant events and forced refreshes cannot bypass backoff. The 15-second read timeout remains unchanged.

## 0.1.4 – Kalender jederzeit ergänzen / Add calendars at any time

## Deutsch

- Ereignisgesteuerte Aktualisierung statt regelmäßiger Neuberechnung; stündlicher HA-Kalender-Sicherheitsabruf, einzelne Fehlerwiederholungen, genaue lokale Zeitpunkte und unveränderte Anzeige ohne Neurendern.

- **Kalender jederzeit ergänzen:** Importiere weitere ICS-Dateien oder URL-Kalender schon vor der letzten Abholung. Füge lokale Abholtermine direkt im eingebundenen HA-Kalender hinzu. Ordne zusammengehörige Quellen einem Abfuhrbereich zu.
- **Neue Prioritätslogik:** Gültige Termine aller zugeordneten Quellen haben Vorrang vor dem Status einer einzelnen URL. Der zentrale Abfuhrkalender führt die Termine jahresübergreifend und ohne Duplikate zusammen. Bei ausreichender Terminversorgung erzeugt eine noch nicht aktualisierte URL allein keine Warnung.
- Ganzjährige automatische URL-Prüfung und optionale automatische Übernahme eindeutig erkannter und zugeordneter Termine; häufigere Prüfungen zum Jahreswechsel bleiben optional.
- Lokale Kalenderabrufe mit Zeitlimit und automatischer Wiederholung bei vorübergehenden Störungen; vorhandene Termine bleiben bei Abruffehlern gespeichert.
- Verbesserte Karten-, Abholhistorie-, Abfallarten- und Datenquellenverwaltung; Kartenreset mit Sicherung und korrigierten Standardwerten. Vorhandene individuelle Einstellungen bleiben erhalten.
- Kontextbezogene Hilfen und beide Bedienungsanleitungen aktualisiert.

Vor dem Update eine vollständige Home-Assistant-Sicherung erstellen. Bei manuellen Updates den bestehenden Ordner `data` erhalten.

## English

- Event-driven updates instead of frequent recalculation; hourly HA calendar safety reads, targeted recovery, exact local scheduling and no redraw for unchanged display data.

- **Add calendars at any time:** Import additional ICS files or URL calendars before the last collection. Add dates directly to connected local HA calendars. Assign related sources to a collection area.
- **New priority logic:** Valid dates from all assigned sources take precedence over the status of an individual URL. The central collection calendar combines dates across years without duplicates. An outdated URL alone does not cause a warning when collection coverage is sufficient.
- Year-round automatic URL checks and optional automatic import of reliably recognised and mapped dates; more frequent checks at the year change remain optional.
- Local calendar timeouts and automatic retries for temporary outages; existing dates are retained when reads fail.
- Improved card, collection history, waste type and source management; card reset with backup and corrected defaults. Existing individual settings are retained.
- Updated context help and both user manuals.

Create a full Home Assistant backup before updating. For manual updates, retain the existing `data` folder.


## 0.1.4 Beta – Kalenderstabilität / Calendar reliability

- Lokale Kalender: unabhängige Wiederholung nach 30 Sekunden, spätestens nach 15 Sekunden Abbruch eines hängenden Abrufs. Ungültige Antworten ersetzen keine vorhandenen Kalenderdaten; nur anhaltende Störungen werden protokolliert.
- Kartenreset: Standard für die Hervorhebung der nächsten Abholung aus; ausdrücklich gespeicherte Einstellungen bleiben erhalten. Statussymbole direkt nach der allgemeinen Kartendarstellung.
- Diagnose: keine routinemäßigen Einträge und keine privaten Kalenderdetails im Protokoll; HA-Systemprotokoll statt eigener Logdateien.
- Local calendars: independent retry after 30 seconds; 15-second read timeout. Invalid responses do not replace cached data. Only persistent outages are logged.
- Card reset: next-collection highlight defaults to off; explicitly saved settings are preserved. Status icons follow general card appearance.
- Diagnostics: no routine entries or private calendar details; uses HA system logging instead of separate log files.

## 0.1.4 Beta – Datenquellen und Karten / Data sources and cards

- Unter **Kalender und Datenquellen → Datenquellen verwalten** kannst Du Quellen umbenennen und importierte Dateien oder URL-Kalender nach Bestätigung löschen. Lokale Home-Assistant-Kalender sind geschützt. Die zentrale Liste wird aus den verbleibenden Quellen neu aufgebaut.
- Beim Import kannst Du eine neue Quelle direkt einem vorhandenen Abfuhrbereich zuordnen.
- Unter **Karten – Einstellungen → Statussymbole** ist „Uhrsymbol anzeigen“ standardmäßig aus. Die Markierung reicht bei geöffneten Details bis zum Rand des gewählten Eintrags.
- Die Integration deaktiviert Sensoren und Bestätigungssensoren ohne anstehende oder offene Termine und aktiviert sie bei Bedarf wieder. Manuelle Deaktivierungen bleiben erhalten.

- Under **Calendar and data sources → Manage data sources**, rename a source or confirm deletion of an imported file or URL calendar. Local Home Assistant calendars are protected. The central list is rebuilt from the remaining sources.
- During import, you can assign a new source to an existing collection area.
- Under **Card settings → Status icons**, Show clock icon is off by default. While details are open, the highlight extends to the edges of the selected entry.
- Sensors and confirmation sensors without upcoming or pending dates are disabled and reactivated when needed. Manually disabled sensors stay disabled.

## Beta 0.1.4 – Datensicherung und Abfallarten / Backups and waste types

- Unter Datenverwaltung → Datensicherung kannst Du manuelle Sicherungen erstellen, wiederherstellen und nach Bestätigung löschen. / Under Data management → Backup you can create, restore and delete manual backups after confirmation.
- Beim Zurücksetzen erscheinen die Einstellungen erst nach der Auswahl von Abfallarten. / Select waste types to display reset options.
- Sensoren ohne anstehende Abholung werden deaktiviert. Bestehende IDs bleiben erhalten. / Sensors without upcoming collections are disabled. Existing IDs are preserved.

## Beta 0.1.4 – Abholhistorie und Dialoge / Collection history and dialogs

- Fehler beim Kartenreset mit schreibgeschützten HA-Einstellungen behoben. / Fixed card reset with read-only HA options.
- Bereits bekannte Termine nach Ausfall nachholen; frühere Quellen in der Historie berücksichtigen. / Recover previously known dates after downtime; include former sources in history.
- Zuordnungen mit tatsächlichen Quellenkennzeichnungen; einheitliche Abstände. / Mapping entries show actual source labels; consistent spacing.
- Temporäre Hervorhebung des angeklickten Eintrags und kompakte Bereichsinformation. / Temporary selected-entry highlight and concise area details.

## Beta 0.1.4 – Kartenstandard und Bedienung / Card defaults and usability

- Einheitliche logische Quellennamen, gemeinsame Darstellung im Terminmenü und auf dem Dashboard. / Consistent logical source names and shared rendering in the collection dialog and dashboard.
- Zentrale Karteneinstellungen als Standard; vollständiger Kartenreset mit Bestätigung und Sicherung. / Central card defaults; confirmed card reset with backup.
- Kompakte Mehrfachauswahl, unabhängige Statussymbole für Abholzeit, Warnung und Terminfortführung sowie verbesserte Informationsfenster. / Compact multi-selection, independent collection time indicator and combined warning and continuation indicators, improved information dialogs.
- Bestehende Einstellungen bleiben bei normalen Updates erhalten. / Existing settings are preserved on normal updates.

## 0.1.4 Beta – Karten und Datenquellen

- Optionale Datenquellennamen mit nachträglicher Umbenennung; stabile IDs.
- Bereichs- und Quellenauswahl, gefilterte Statusinformationen, vollständige Klickflächen und unabhängige Datums-/Quellenanzeige.
- Kontextabhängige Kalenderüberwachung und kleinere Dialogkorrekturen.

# 0.1.4 Beta – Zentraler Abfuhrkalender / Central waste collection calendar

- Abfuhrbereiche an einer Stelle verwalten; keine doppelte aktive Quellenauswahl. Verfügbare Quellen mit Terminanzahl, hinterlegte erschöpfte Quellen bleiben erhalten. / Manage areas in one place; no duplicate active-source selection. Show available sources with date counts, retain assigned exhausted sources.
- Eigene Abholtermine einem Bereich zuordnen, ohne Warnungen über fehlende Folgetermine für einmalige Abholungen. / Assign additional collections to an area without missing-future-date warnings for one-off collections.
- Bereichsweite Terminversorgung je Abfallart; aktuelle dezente Statussymbole im Informationsfenster, Quellennamen und URL-Host ohne Zugangsdaten. / Area-wide coverage per waste type; current small status badges, source names and URL host without credentials in the information panel.
- Bereichsbezogene URL-Aktualisierung; automatische interne Quellenübergänge und größere farbige Sortierschaltflächen. / Area-specific URL updates, automatic internal source transitions and larger coloured sorting controls.
- Gemeinsame, chronologische Termine je ausdrücklich eingerichtetem Abfuhrbereich, unabhängig von Kalenderart und Auswahlreihenfolge. / Combined chronological dates per explicitly configured collection area, regardless of source type or selection order.
- Quellenübergreifende Terminnamenzuordnung, Duplikaterkennung, stabile Abholhistorie und Erinnerungen. / Shared event-name mapping, deduplication, stable history and reminders.
- Automatischer Wechsel auf geeignete Folgequellen mit überprüfbaren Statusinformationen; überfällige Abholungen bleiben erhalten. / Automatic switching to eligible reserves with verified status information; overdue collections are retained.
- Gemeinsame Quellenverwaltung, kombinierte individuelle Abfallartenauswahl und relevante Quellenbezeichnungen. / Unified source management, combined individual waste type filters and relevant source labels.
- Kumulative Optionsmigration mit unveränderter Prod-Referenz und Erhaltung bestehender Einstellungen. / Cumulative options migration preserving existing settings and the production reference.
- Einheitliche Gruppierung aller Karteneditoren nach Datenquellen, Quellenangaben, Abfallarten und Darstellung; eindeutige Feldbezeichnungen und bedingtes Ausblenden ohne Einstellungsverlust. / Consistent editor sections for sources, source captions, waste types and appearance; clear labels and conditional visibility without losing settings.
- Karteneditoren: ausschließlich verfügbare Quellenoptionen und tatsächlich nutzbare abhängige Felder erzeugen; keine Platzhalter für erschöpfte oder fehlende Quellen. Gespeicherte Filter bleiben bis zur ausdrücklichen Änderung erhalten. / Card editors: generate only available source options and applicable dependent fields; retain saved filters until explicitly changed.
- Beta für Praxistests, keine Produktionsfreigabe. / Beta for practical testing, not approved for production.

## Kontextbezogene Hilfe und Pulsier-Vorschau / Context help and pulse preview

- Lokale DE/EN-Hilfe je Dialog, Hauptmenü verlinkt auf GitHub. / Local bilingual help per dialog; main menu links to GitHub.
- Live-Pulsier-Vorschau im Karteneditor ohne Änderung realer Termine. / Live pulse preview in the card editor without changing actual collections.

## Bestätigungen und interne Meldungen / Confirmations and internal notifications

- Own runtime files use a single HACS-persistent `data/` directory within the integration. Verified migration retains conflicting historical bytes separately and removes only verified managed legacy files. HA-managed state and external sources are preserved.

Nur der vollständige Reset erfordert eine Worteingabe. Sonst Checkbox, normaler Beschriftungstext, bei bestätigter destruktiver Aktion roter Button. Keine technischen persistenten Meldungen; konfigurierte Kalenderwarnungen und Erinnerungen bleiben erhalten. Abstand vor Warnwiederholung erhöht. / Only the complete reset requires typed confirmation. All other confirmations use an unchecked checkbox, normal label colour, red button for approved destructive actions. No internal persistent notifications; configured warnings and reminders remain unchanged. Increased gap before warning repetition.

## Gemeinsame Bildspalte / Shared image column

Alle Bildpositionen rechts vom Text verwenden eine gemeinsame linke Bildkante über die gesamte Kartenansicht, auch bei unterschiedlichen Abholtagen, Bildbreiten und ausgeblendeten Statussymbolen. Links, Mitte und Rechts positionieren nur die gemeinsame Spalte. / All right-side image positions use a common reserved left edge across the entire card, even across collection dates, different image widths and hidden status badges. Left, center and right only position the shared column.

## Beta – update-safe storage and recovery

- Store runtime files outside the integration code directory. Migrate authoritative earlier layouts without overwriting conflicting files.
- If a committed legacy runtime directory is missing, retain HA-managed configuration and history and continue setup instead of aborting solely because of the missing folder (no technical recovery notification). Recover only explicitly referenced immutable files verified by their SHA-256 identity.
- No changes to the approved card layout or configuration schema.

# Changelog

## 0.1.3 (Prod) – Paketierung / Packaging

Übernahme des getesteten Beta-Stands ohne Logik- oder Layoutänderung. Versionsmetadaten, Dokumentation und Paketierung angepasst; technische Freigabeprüfung siehe Docs/Dokumentation.zip. / Promotion of the tested beta without logic or layout changes. Version metadata, documentation and packaging updated; see Docs/Dokumentation.zip for technical release status.

## Historischer Arbeitsstand / Historical work in progress

Aufgabenorientierte, synchronisierte Anleitungen DE/EN mit Einzelschritten, getrennten Hinweisen und verlinkter Navigation. Erweiterte Langzeit-Migrationsprüfungen und explizite Pflichtnachweise für echte Schema-Validierung und HA-Backup. / Task-oriented synchronized DE/EN manuals with individual steps, separate notes and linked navigation. Extended long-term migration tests and explicit evidence requirements for real schema validation and HA backup.

Gemeinsame gruppierte Tonnenkarten; Dateiauswahl und optional abgesicherte ICS-Löschung; Menü- und Abstandsänderungen; gemeinsamer URL-Zustimmungspfad; HA-Backup-Barriere und Langzeit-Migrationsrichtlinie. Prüfstatus siehe Projektdokumentation. Kein Production-Release.


Zentraler Bestätigungstext in 16 Dialogen; destruktive Aktionen erst nach exakter Eingabe aktiv. Einzeltonne links: drei Textzeilen rechts, sichtbare Bildkanten am Textblock, 12 px Abstand. HACS-geschützter Laufzeitordner mit verifizierter, wiederholbarer Migration und unabhängiger Alt-Sicherung. / Central text confirmation for 16 dialogs; destructive actions enabled only after exact input. Single left-image bin: three right-hand text lines, visible edges aligned, 12 px gap. HACS-preserved runtime folder with verified resumable migration and retained legacy safety copy.

URL-Kalender können nach erfolgreicher Adressprüfung in einen vorhandenen lokalen HA-Kalender übernommen werden. Ein gemeinsames Popup zeigt vorhandene und fehlende Termine und verhindert Wiederholungsimporte. / After a successful URL check, calendars can be copied into an existing local HA calendar. A shared popup shows existing and missing dates and prevents repeated imports.

Menüs: Der bisherige Eintrag „Zurück“ wird nicht mehr an die Oberfläche geliefert. Die Navigation erfolgt über die separate Schaltfläche; die übrigen Menüpunkte und ihre Reihenfolge bleiben unverändert. / Menus: The former Back entry is no longer sent to the frontend. Navigation uses the separate button; all other menu entries and their order remain unchanged.

Neue Erinnerungen ohne vorausgewählte Abfallarten; die Auswahl ist vor dem Speichern erforderlich. Markierte Abstände in Erinnerungen und zusätzlichen Abholterminen um 60 % reduziert. Bestehende Regeln und Kartendarstellung unverändert. / New reminders have no preselected waste types; selection is required before saving. Targeted gaps in reminders and additional collections reduced by 60%. Existing rules and card layouts remain unchanged.

Gezielt kompaktere Konfigurationsdialoge, einheitlicher Datenquellenwechsel über beide Zugänge, unmittelbare Seitenwahl in der Abholhistorie, tatsächliche Sicherungsinformationen und voreingestellte Jahreswechselprüfung vom 15. Dezember bis 31. Januar. Bestehende gespeicherte Einstellungen bleiben erhalten. / Targeted compact configuration dialogs, shared source-switch configuration from both entry points, immediate collection history pagination, actual backup metadata and a default seasonal check from December 15 to January 31. Existing saved settings are retained.

Karten: sichtbare Oberkanten von Abfallname und Bild einschließlich Statussymbole ausrichten. Kompakt – Nach dem Text – Links: Bildposition je Eintrag, 12 Pixel Mindestabstand, 3 Pixel zum Datum; Hinweis ohne Termin an der sichtbaren Bildunterkante. Die Minimalansicht behält die gewählte Bildposition auch bei Einzelabholungen. / Cards: align visible tops of waste name and image including status badges. Compact – After text – Left: per-entry image position, 12-pixel minimum gap and 3 pixels to the date; no-date message aligned with the visible bottom of the image. Minimal view retains the selected image position for single collections.

Einheitliches Kartenlayout: einzeiliges Datum unter den Abfallbildern, feste Bild- und Textflucht, dezente Trennlinien bei mehreren Tonnen und 12 Pixel Abstand vor dem Text. / Consistent card layout: single-line date below waste images, aligned images and text, subtle dividers between bins and a 12-pixel gap before text.

Eigene Kalenderwarnungen und Erinnerungen je Datenquellenbereich, mit globaler Vorgabe. / Independent calendar warnings and reminders per data source area, with global defaults.

Kompakte gemeinsame Terminangabe unter aufeinanderfolgenden Abholungen am selben Tag, ohne Leerzeilen; Einzeltermine unverändert. Kalenderwarnungen mit Restanzahl als ein Satz. Langzeitupdates mit versionierten Datenschemata, kumulativen Migrationen und lokalem Sicherungspunkt. / Compact shared date footer for consecutive same-day collections without empty rows; single entries unchanged. Count-based calendar warnings in one sentence. Long-term upgrades with versioned data schemas, cumulative migrations and a local checkpoint.


URL-Kalenderaktualisierung nur im Quellenmenü, quellenbezogene grüne/rote A- und rote X-Symbole, typunabhängiger Quellenwechsel nach offenen Terminen. / URL calendar updates only in the source menu, scoped green/red A and red X badges, source-type independent switching based on pending dates.

Manuelle Tagessicherungen, verständliche Wiederherstellungsauswahl, Bestätigung vor Sicherung, präzisere Hilfetexte und Kalenderhinweise, gezielte Dialogabstände und verhaltensneutrale Codebereinigung. / Daily manual backups, readable restore selection, backup confirmation, clearer help and calendar notifications, targeted dialog spacing and behavior-preserving cleanup.


Mehrere aktive Datenquellen mit unabhängigen Wechselbereichen; synchronisierte Kartenauswahl, keine roten Hilfsmarkierungen, quellenbezogene A-Statussymbole. 20 Standardabfallarten, bestehende Zuordnungen bleiben erhalten. Import und Widerruf benötigen eine ausdrückliche Bestätigung; Speichern bei automatischen Einstellungen erst nach Änderung.

Multiple active sources with independent switching areas; synchronised card selection, no red guides, source-specific A badges. 20 default waste types; existing mappings are retained. Imports and revocations require explicit confirmation; automatic settings can be saved only after a change.

## 0.1.3 (Beta)

- Kartengröße direkt über die Vorschau wählen; Minimalansicht ohne Anzahlfeld.
- Abfallarten kategorisiert und alphabetisch sortiert; Kalender-Anzeigenamen statt technischer IDs.
- Bedingte Kalender- und Erinnerungsfelder; einheitliche Bestätigung für Zurücksetzen und Wiederherstellen.
- Abholhistorie mit kontextbezogenem Abschluss ausgefallener Termine; keine Vorauswahl beim Zurücksetzen.

Direct size selection in previews; no count field in minimal view. Grouped and alphabetically ordered waste types, calendar display names, conditional update and reminder fields, consistent reset and restore confirmation, and contextual closing in collection history. Reset selection starts empty.


Gemeinsame Steuerung für den Datenquellenwechsel, neu geordnetes Quellenmenü, bereinigte Bildauswahl ohne doppelte Symbole, synchronisierte zentrale Kartenformate und Live-Vorschau. Individuelle Quellennamen bleiben erhalten. Die Kompaktübersicht markiert die frühesten sichtbaren Abholungen ohne Duplikate. Lokale Kalender werden bei Zustandsänderung und zusätzlich im Minutenintervall abgefragt.

Shared source-switch configuration, reordered source menu, deduplicated image catalogue, synchronised central card appearance and live preview. Per-card source names are retained. The compact card highlights the earliest visible collections without duplicates. Local calendars are refreshed on state changes and at one-minute intervals.

Überarbeitete Live-Konfiguration der Karten, fehlende Quellen ohne technische IDs, dynamisch gekürzte Quellenangaben ohne Präfix und synchronisierte Schaltflächenzustände. Explizite Datenquellenbereiche begrenzen die automatische Umschaltung. Zusätzliche Abfallarten, Container- und Sonderabfallbilder; unbekannte Titel in der Vorschau neutral. Bestehende Zuordnungen bleiben erhalten. Interner Teststand ohne Veröffentlichungsfreigabe.

Reworked live card configuration, missing sources without technical identifiers, dynamically truncated source names without a prefix and synchronised button states. Explicit source areas restrict automatic switching. Additional waste types, container and special waste icons; neutral preview of unknown titles. Existing mappings are retained. Internal test build without publication approval.

Karteneditor mit nativen Eingabefeldern, kompakterer Anordnung und Abfallartenauswahl einschließlich aller Abfallarten; keine Quellenüberschriften; zentrale Darstellung standardmäßig aktiv, explizite Overrides erhalten. Favoritenimport korrigiert, direkter Import bei eindeutiger Zuordnung, freigegebene Wiedererkennungen getrennt gezählt. Interner Teststand, keine GitHub-Freigabe.

native card editor controls, more compact arrangement and waste type selection including all types; no source headings; central appearance enabled by default, explicit overrides retained. Corrected favourite import, direct import for unambiguous mappings, separate counting of consented recognition attempts. Internal test build, not approved for GitHub.

Lesende Terminvorschau, individuelle Tonnenauswahl mit Auf-/Abwärtspfeilen und optionaler Quellenangabe, getrennte Favoritenimporte und verbindliche Uhrzeiten. Feste synthetische Referenzdaten und automatische Veröffentlichungssperre. Nur für interne Tests, nicht zur Veröffentlichung freigegeben.

Read-only date preview, individual bin selection with up/down arrows and optional source caption, independent favourite imports and strict scheduled times. Frozen synthetic reference data and automatic release blocking. Internal testing only; not approved for publication.

Mehrere unabhängige Kalenderquellen, Mehrfachauswahl pro Dashboard-Karte, getrennte Kalenderaktualisierung und neue Quellenauswahl; linksbündige Bildgruppen, bewusste Löschwahl und zweisprachige PDF-Bedienungsanleitungen.

Multiple independent calendar sources, per-card multi-selection, independent calendar updates and source selection; left-aligned image groups, explicit deletion selection and bilingual PDF user manuals.

Korrigierte URL-Freigabe und Folgejahres-Erkennung, kompaktere Formulare, Tages-/Monatsauswahl, konsistente Karteneinstellungen und zusätzliche Sortierung mit Richtung.

Corrected URL consent and successor-year recognition, more compact forms, day/month selection, consistent card settings and additional sorting with direction.

Freiwillige URL-Analyse mit Erkennungsstatus, unabhängiger Wiederholungslogik, vereinfachte Zuordnungsdialoge, einheitliche Bildausrichtung und Singular-/Plural-Anzeige.

Optional URL analysis with recognition result and independent retry logic, simplified assignment dialogs, consistent image alignment and singular/plural text.

Bildposition je Größe, verbesserte Farbvorschau, zusätzliche Abholtermine und Erinnerungen, flexible Kalenderwarnungen und Prüfintervalle, erweiterte Kalendererkennung.

Per-size image position, improved colour preview, additional collections and reminders, flexible calendar warnings and check intervals, extended calendar discovery.

eigenständiger Bildauswahldialog mit Entwurfserhalt, Touch-Kurzinfo und nativer Dialogdarstellung, konsistente Zuordnungs- und Menütitel, erweiterte sichere Jahres-URL-Erkennung und Dublettenprüfung.

separate image-selection dialog preserving drafts, touch details in a native modal, consistent assignment and menu labels, additional safe year-URL patterns and duplicate checks.

Kartendarstellung links/rechts, gemeinsame Kurzinfo, zentraler Bilderkatalog mit Upload-Grenzen und Animationen, verständlichere Abfallart-Zuordnung, vereinheitlichte Menüs und gemeinsame URL-Kalendererkennung mit Jahres- und Mehrfachauswahl.

Left/right card layout, shared details, central image catalogue with upload limits and animations, clearer waste-type assignments and menus, shared URL calendar discovery with year and multiple calendar selection.

## 0.1.2 (Beta)

Bilderkatalog mit 20 zusätzlichen 3D-Bildern, einheitlicher Farbpalette und Filtern. Schaltflächen auch in der Abfuhrvorschau; Abholbestätigung nur am Abholtag entsprechend der Abholzeit und Bestätigungsart.

Image catalogue with 20 additional 3D images, matching palette and filters. Buttons in the preview; confirmation only on collection day according to cutoff and confirmation mode.

## 0.1.1

Korrigierte Projektdarstellung, Integrationsmetadaten und GitHub-Prüfungen.

Corrected project presentation, integration metadata and GitHub validation.

## 0.1.0

Erste stabile Veröffentlichung von AbfuhrInfoLokal: lokale Abfuhrinformationen, drei Dashboard-Karten, Erinnerungen, Kalenderüberwachung und Datensicherung.

First stable release of AbfuhrInfoLokal: local waste collection information, three dashboard cards, reminders, calendar monitoring and backup.
