## Kontextbezogene Hilfe und Pulsier-Vorschau / Context help and pulse preview

- Lokale DE/EN-Hilfe je Dialog, Hauptmenü verlinkt auf GitHub. / Local bilingual help per dialog; main menu links to GitHub.
- Live-Pulsier-Vorschau im Karteneditor ohne Änderung realer Termine. / Live pulse preview in the card editor without changing actual collections.

## Bestätigungen und interne Meldungen / Confirmations and internal notifications

- Own runtime files use a single HACS-persistent `data/` directory within the integration. Verified migration retains conflicting historical bytes separately and removes only verified managed legacy files. HA-managed state and external sources are preserved.

Nur der vollständige Reset erfordert eine Worteingabe. Sonst Checkbox, normaler Beschriftungstext, bei bestätigter destruktiver Aktion roter Button. Keine technischen persistenten Meldungen; konfigurierte Kalenderwarnungen und Erinnerungen bleiben erhalten. Abstand vor Warnwiederholung erhöht. / Only the complete reset requires typed confirmation. All other confirmations use an unchecked checkbox, normal label colour, red button for approved destructive actions. No internal persistent notifications; configured warnings and reminders remain unchanged. Increased gap before warning repetition.

## Gemeinsame Bildspalte / Shared image column

Tonnenbilder rechts vom Text stehen unabhängig von Abholgruppe und Statussymbolen linksbündig untereinander. Die Option Links nutzt den kleinsten freigegebenen Abstand zur längsten Textzeile, Mitte und Rechts verschieben die gemeinsame Spalte. / Bin images to the right of the text share the same left edge regardless of collection group or status badges. Left minimizes the approved gap to the longest text line; center and right reposition the shared column.

## Update safety

Runtime data now lives outside the installation directory. The migration retains the earlier directories and avoids adopting stale mutable files. A missing earlier runtime directory is not itself a notification trigger; independent backups may be required for actually missing files.

# AbfuhrInfoLokal 0.1.3 (Prod)

**Prod-Paket auf Basis des vom Anwender getesteten Beta-Stands. / Production package based on the user-tested beta.** Logik und Kartenlayout unverändert. Technische Pflichtnachweise und Freigabestatus siehe Projektdokumentation. / Logic and card layout unchanged. See project documentation for mandatory technical evidence and release status. Subsequent notes are historical.

Aufgabenorientierte, synchronisierte Anleitungen DE/EN mit Einzelschritten, getrennten Hinweisen und verlinkter Navigation. Erweiterte Langzeit-Migrationsprüfungen und explizite Pflichtnachweise für echte Schema-Validierung und HA-Backup. / Task-oriented synchronized DE/EN manuals with individual steps, separate notes and linked navigation. Extended long-term migration tests and explicit evidence requirements for real schema validation and HA backup.

Zentraler Bestätigungstext in 16 Dialogen; destruktive Aktionen erst nach exakter Eingabe aktiv. Einzeltonne links: drei Textzeilen rechts, sichtbare Bildkanten am Textblock, 12 px Abstand. HACS-geschützter Laufzeitordner mit verifizierter, wiederholbarer Migration und unabhängiger Alt-Sicherung. / Central text confirmation for 16 dialogs; destructive actions enabled only after exact input. Single left-image bin: three right-hand text lines, visible edges aligned, 12 px gap. HACS-preserved runtime folder with verified resumable migration and retained legacy safety copy.

Nach erfolgreicher URL-Prüfung: gemeinsamer, optionaler Import in einen vorhandenen lokalen HA-Kalender, mit Duplikatprüfung und Rückkehr zum unveränderten Dialog. / After a successful URL check: shared optional import into an existing local HA calendar, with duplicate detection and return to the unchanged dialog.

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

Direkte Größenauswahl über die Vorschau, gruppierte Abfallartenauswahl in der Konfiguration, explizite Bestätigung von Rücksetzungen und Wiederherstellung sowie kontextbezogener Abschluss in der Abholhistorie.

Direct size selection in previews, grouped waste type selection in configuration, explicit reset and restore confirmation, and contextual closing in collection history.

Gemeinsame Steuerung für den Datenquellenwechsel, neu geordnetes Quellenmenü, bereinigte Bildauswahl ohne doppelte Symbole, synchronisierte zentrale Kartenformate und Live-Vorschau. Individuelle Quellennamen bleiben erhalten. Die Kompaktübersicht markiert die frühesten sichtbaren Abholungen ohne Duplikate. Lokale Kalender werden bei Zustandsänderung und zusätzlich im Minutenintervall abgefragt.

Shared source-switch configuration, reordered source menu, deduplicated image catalogue, synchronised central card appearance and live preview. Per-card source names are retained. The compact card highlights the earliest visible collections without duplicates. Local calendars are refreshed on state changes and at one-minute intervals.

Überarbeitete Live-Konfiguration der Karten, fehlende Quellen ohne technische IDs, dynamisch gekürzte Quellenangaben ohne Präfix und synchronisierte Schaltflächenzustände. Explizite Datenquellenbereiche begrenzen die automatische Umschaltung. Zusätzliche Abfallarten, Container- und Sonderabfallbilder; unbekannte Titel in der Vorschau neutral. Bestehende Zuordnungen bleiben erhalten. Interner Teststand ohne Veröffentlichungsfreigabe.

Reworked live card configuration, missing sources without technical identifiers, dynamically truncated source names without a prefix and synchronised button states. Explicit source areas restrict automatic switching. Additional waste types, container and special waste icons; neutral preview of unknown titles. Existing mappings are retained. Internal test build without publication approval.

Karteneditor mit nativen Eingabefeldern, kompakterer Anordnung und Abfallartenauswahl einschließlich aller Abfallarten; keine Quellenüberschriften; zentrale Darstellung standardmäßig aktiv, explizite Overrides erhalten. Favoritenimport korrigiert, direkter Import bei eindeutiger Zuordnung, freigegebene Wiedererkennungen getrennt gezählt. Interner Teststand, keine GitHub-Freigabe.

native card editor controls, more compact arrangement and waste type selection including all types; no source headings; central appearance enabled by default, explicit overrides retained. Corrected favourite import, direct import for unambiguous mappings, separate counting of consented recognition attempts. Internal test build, not approved for GitHub.

Lesende Terminvorschau, individuelle Tonnenauswahl mit Auf-/Abwärtspfeilen und optionaler Quellenangabe, getrennte Favoritenimporte und verbindliche Uhrzeiten. Feste synthetische Referenzdaten und automatische Veröffentlichungssperre. Nur für interne Tests, nicht zur Veröffentlichung freigegeben.

Read-only date preview, individual bin selection with up/down arrows and optional source caption, independent favourite imports and strict scheduled times. Frozen synthetic reference data and automatic release blocking. Internal testing only; not approved for publication.

Zusätzliche Abholtermine mit optionaler Erinnerung, flexible Kalenderprüfung und Warnzeiten, neue Bildpositionen und verbesserte Farbvorschau.

Additional collections with optional reminders, flexible calendar checks and warning times, new image positions and improved colour preview.

Freiwillige URL-Analyse (standardmäßig aus), vereinfachte Zuordnungen und Bildpositionsprüfung mit temporären Markern.

Optional URL analysis (off by default), simplified assignments and image-position validation with temporary markers.

Korrigierte URL-Freigabe und Folgejahres-Erkennung, kompaktere Formulare, Tages-/Monatsauswahl, konsistente Karteneinstellungen und zusätzliche Sortierung mit Richtung.

Corrected URL consent and successor-year recognition, more compact forms, day/month selection, consistent card settings and additional sorting with direction.

Mehrere unabhängige Kalenderquellen, Mehrfachauswahl pro Dashboard-Karte, getrennte Kalenderaktualisierung und neue Quellenauswahl; linksbündige Bildgruppen, bewusste Löschwahl und zweisprachige PDF-Bedienungsanleitungen.

Multiple independent calendar sources, per-card multi-selection, independent calendar updates and source selection; left-aligned image groups, explicit deletion selection and bilingual PDF user manuals.
