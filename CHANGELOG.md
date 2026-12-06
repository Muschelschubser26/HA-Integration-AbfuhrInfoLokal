# Changelog

## 0.1.0 – Prod

- Erste stabile Freigabe auf Basis R0013 nach erfolgreichen Nutzertests.
- HACS-Release-Asset, getrennte Downloadstatistik und Unterstützungsbereich in README DE/EN.

## 0.0.1-Beta-R0013

- Offizielles Icon (1254 × 1254 px, RGBA) und Banner (2172 × 724 px) im freigegebenen Master-Design. Im Banner wird das identische Original-Icon proportional skaliert eingebettet, nicht neu gezeichnet. Home-Assistant-Variante 256 × 256 px.
- Minimalansicht: äußeres Layout auf Grid umgestellt, native Abschnitts-Zeilenhöhe übernommen; bei HA-Grid-Einbindung wird die zugewiesene Höhe genutzt. Automatische Zeilenhöhe, Einzelrahmen und Innenlayout bleiben erhalten. Reale Dashboard-Ausrichtung noch zu prüfen.
- 223 Python-/Chromium-Regressionstests sowie separate Node- und UI-Prüfungen bestanden.

## 0.0.1-Beta-R0012

- „Aktive Datenquelle auswählen“ und „Automatischer Datenquellenwechsel“ bearbeiten dieselbe Einstellung. Speichern synchronisiert beide Dialoge; Abbrechen oder ein nicht verfügbarer Kalender verändert sie nicht. Benachrichtigungsarten bleiben im eigenen Dialog.
- Statussymbol A statt Aktualisierungspfeilen und Haken in allen Karten: weiß auf Grün bei aktivierter automatischer Prüfung (mit oder ohne Import), weiß auf Rot bei deaktivierter Prüfung. Nur gemeinsam mit dem Warnsymbol und entsprechend dem konfigurierten Grenzwert (Standard: weniger als zwei Abholungen je Abfallart). Tooltip unterscheidet Prüf- und Importmodus. Die bestehenden separaten Sichtbarkeitseinstellungen bleiben erhalten.
- Frist direkt unter der Eingabe: „Automatische Prüfung endet spätestens am 07.01.2027.“ (Beispiel). Jahr aus demselben Prüfzyklus wie der Scheduler, Tag dynamisch aus der Eingabe. Die Prüfzeitplanung bleibt unverändert.
- Minimalansicht: oberkantenbündiges, flexibles Kartenlayout ohne festen Pixelversatz, mit einem Rahmen, intrinsischer Höhe und dynamisch erweiterbaren Zeilen. Tonnenbild und Inhalte unverändert. Die tatsächliche Ausrichtung im produktiven HA-Dashboard muss noch geprüft werden.

## 0.0.1-Beta-R0011

- Minimalansicht mit einem Rahmen und kompakter Zeile; Uhrsymbol bei zukünftigen Terminen, nicht bei heutiger oder unbekannter Abholung. Optionale Statussymbole für wenige verbleibende Abholungen (Standard: weniger als 2 je Abfallart) und automatische Prüfung/Übernahme. Pulsierung und Live-Vorschau verwenden die Kartenlogik; Vorschau oberhalb der Parameter.
- Zusätzliche Steuerungsentitäten je Abfallart standardmäßig deaktiviert. Ausgefallen und Bestätigen kombinierbar; Zurücksetzen exklusiv und nie als Kartenschaltfläche. Allgemeine Bestätigung bleibt verfügbar. Kartenoptionen zeigen Schaltflächen nur bei freigegebenen Aktionen.
- Automatische Kalenderprüfung und Datenquellenwechsel mit unabhängiger Mehrfachauswahl der Benachrichtigungsarten. Ein passender konfigurierter URL-Kalender kann bei Freigabe auch als inaktive Quelle aktualisiert werden. Bei nachweislich leerer aktiver Quelle wird auf eine verfügbare konfigurierte Quelle gewechselt; bei Fehlern und ungelösten Abholungen kein Wechsel. Kein automatischer Rückwechsel. Adressprüfung vergleicht neue/geänderte Termine ohne Import.
- Direkte Bildauswahl mit aktueller Auswahl oben, gekürzten langen Namen, sechs speziellen SVG-Motiven und Farbvorschau. Vorschauzeiträume in Wochen und Kalendermonaten. Vollständiges Zurücksetzen mit Bestätigung und vorheriger Sicherung; Kalenderdaten löschen entfällt als Menüpunkt. Deinstallationsroutine für integrationseigene Daten und Ressourcen.
- Benutzerdateien liegen updatefest unter `/config/abfuhrinfolokal`, nicht im ausgetauschten Codeverzeichnis. Für die Bereinigung zuerst die HA-Konfiguration entfernen, dann die HACS-Dateien; statische Routen verschwinden beim HA-Neustart. Externe Kalender, fremde Dateien und Automationen bleiben unberührt. Statussymbole sind separat unter Karten – Einstellungen konfigurierbar.
- Live-HA-, HACS-, Anbieter- und reale Endgeräteprüfungen stehen aus. Die Tests verwenden HA-Doubles und Chromium.

- 210 Python-/Chromium-Regressionstests bestanden; separate Node-Tests und UI-Konsistenzprüfung.

## 0.0.1-Beta-R0010

- Kalenderüberwachung: Anzahl verbleibender Abholungen, neue Standardwerte und dynamische Felder.
- Opt-in: tägliche Favoritenprüfung, eindeutige Jahresparameter, aktualisierte URL, optionale automatische Übernahme, persistenter Prüfstatus und Jahresfrist.
- Mehrfachauswahl für Benachrichtigungsarten, mobile Geräte und Scripts; kontextbezogene Leermeldungen für Erinnerungen.
- Bildauswahl ohne Dropdown (Mülltonnen, Container, weitere Bilder); dynamische Farbtonne links neben Hex-Wert; selektiver Reset in Datenverwaltung mit Backup.
- 201 Regressionstests und separate Node-Karten-/Navigationstests bestanden; keine Live-HA- oder GitHub-Action-Ausführung.

## 0.0.1-Beta-R0009

Named URL favourites with add/edit/delete, explicit colour-coded address checks, valid archive member selection, verified download reuse with invalidation on edits, source-specific dialogs and menu return after import/delete. Single-border grouped minimal view, configurable optional pulse with live preview and reduced-motion support; retain unknown-date compact default and stored overrides. Twenty standard bin/container colour images, updated signal yellow. Expanded regression and Chromium tests; live HA and real device validation pending.

## 0.0.1-Beta-R0008

Import preview and commit share filtered collections; ignored titles persist and do not count as new appointments. Show first/last actual relevant dates, compact localized layout, alphabetical type totals, and an explicit choice for competing residual-waste collection cycles. The working URL transport is unchanged; invalid URL responses explain that a calendar may not yet be published. All cards default to weekday and date while retaining saved options. Ordinary saves return to the owning menu. Selectable size previews use the original card renderer and native form events, with a native dropdown fallback; Small Minimal targets 56 px. New simulated HA and Chromium regressions; real HA, VAPE and cross-device validation still pending.

## 0.0.1-Beta-R0007

Card appearance profiles (Small, Standard, Large), previews and selected-type application; compact standard spacing; corrected single-outline clock; four independent date display formats. Explicit central-settings mode across all three cards, live updates and individual overrides; legacy local values retained but inactive by default. Added numeric-day speech attributes and today/tomorrow sensors, no custom Assist intents. Manual URL imports now support bounded HTTP(S) redirects, safe localized diagnostics, retained URL and cached ZIP member data; no scheduled downloads. Expanded static, simulated HTTP, sensor and Chromium regressions. Live Friesland DNS/HA/VAPE tests unavailable.

## 0.0.1-Beta-R0006

Independent persisted calendar/file/URL sources and explicit active source; future-only preview with duplicate policy and manual imports; automatic overview entity selection, effective card defaults, clock overlays, alphabetical simultaneous pickups, compact minimal card; generic today-confirmation button; dynamic entities; image and calendar storage and comprehensive local backup migration; reminder dialog labels, menu order and single back navigation; history, replacement dates and unused image removal. Expanded regression suite and Chromium card test with HA element doubles. Live HA validation pending.

## 0.0.1-Beta-R0005

Separate dashboard defaults and per-card editor schemas; simultaneous next collections grouped in one tile; standard image selection and validated raster upload/preview; advanced rules add/remove/reset with separate confirmations; individual reminders and notification targets; calendar monitoring by scope, period, repeat and channel; history retention, manual backup/restore and pre-import/deletion safety snapshots. About title shortened in both languages. Expanded fixed regression cases. Actual HA runtime, upload and backup/restore still require user-environment validation.

## 0.0.1-Beta-R0004

Menu label Über/About. Release automation aligned with VerbrauchsMonitor R0256: validated tags, explicit Prod approval, identical HACS asset name, deterministic build, protected releases, statistics-only branch with history and aggregate badges, funding and bilingual installation instructions. GitHub execution pending.

## 0.0.1-Beta-R0003

Fix missing cards in the picker: register the shared JS as a Lovelace module in storage mode, load existing resources before writing, update only own URL, retry delayed startup. Preserve other resources. Six isolated registration tests added. Live HA validation pending.

## 0.0.1-Beta-R0002

Configuration menu and scoped navigation adapted from VerbrauchsMonitor R0256: native forms, menu close/back, step-specific buttons, per-flow draft restoration, cancel without saving, status indicators and localized version information. All three dashboard cards unchanged. No live HA or browser validation.

## 0.0.1-Beta-R0001

Initial technical beta: UI source selection and preview, normalized wildcard mapping, date and cutoff model, local occurrence status and history, persistent notifications and HA reminder events, three dashboard cards, standard bin illustrations, local custom image paths, German/English strings, fixed reference calendar tests. Remaining limitations are listed in README. No production release.
