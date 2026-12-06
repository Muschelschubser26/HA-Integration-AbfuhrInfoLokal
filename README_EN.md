<p align="center"><img src="assets/abfuhrinfolokal-banner.png" alt="AbfuhrInfoLokal" width="100%"></p>

# AbfuhrInfoLokal

**0.1.0 — First stable release**

[Deutsch](README.md) · [Changes](CHANGELOG.md) · [Issues](https://github.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/issues)

[Features](#features) · [Screenshots](#screenshots) · [HACS](#installation-via-hacs) · [Release Notes](RELEASE_NOTES.md) · [Documentation](Docs/Dokumentation.zip)

Local waste collection information for Home Assistant. Select an existing Local Calendar or explicitly import an ICS/ZIP from a local path or HTTP(S) URL. No telemetry. Preview and approve mappings and imports; display names are independent of calendar labels.

## Features

Local calendars, ICS/ZIP import and preview; configurable waste types, collection cutoff, reminders, confirmation and history; three independent dashboard cards.

## New in R0013

- Approved master-design icon (1254 × 1254 px, RGBA) and banner (2172 × 724 px). The exact original icon is embedded in the banner at a proportional scale, not redrawn. Home Assistant variant: 256 × 256 px.
- Minimal view: outer grid layout uses native section row height and fills its allotted height in HA grid layouts. Automatic row height, single border and inner layout remain unchanged. User acceptance tests for R0013 passed.

## New in R0012

- “Select active data source” and “Automatic source switch” edit the same setting. Saving synchronizes both dialogs; cancelling or an unavailable calendar does not change it. Notification types remain in their dedicated dialog.
- A replaces the refresh arrows and check mark in all cards: white on green when automatic checking is enabled (with or without import), white on red when disabled. It is shown only alongside the warning, according to its configured threshold (default: fewer than two collections per waste type). Tooltips distinguish checking from importing. Existing separate visibility settings remain available.
- Deadline directly below the input, e.g. “Automatic checks end by 07.01.2027.” The year comes from the same cycle as the scheduler; the day updates as the input changes. Scheduling behavior remains unchanged.
- Minimal card: top-aligned flexible layout without a fixed pixel offset, retaining one outline, intrinsic height and expandable rows. Images and content unchanged. Alignment in a real HA dashboard still requires verification.

## New in R0011

- Single-outline compact minimal card; clock for future appointments, not today or unknown. Optional low-count warning (default: fewer than two pending collections per type) and automatic-check/import status icons. Pulse preview above its settings.
- Per-type control entities disabled by default; confirm and missed may coexist, undo is exclusive and is never a dashboard action. Global confirmation remains available. Card action settings appear only when relevant controls are enabled.
- Independently configurable multi-channel notifications for automatic calendar checks and source switching. With consent, a matching configured URL source can be updated while inactive. Switch only when the active source is known to have no outstanding collections, and an alternative configured source has upcoming dates; no switch on transient errors or unresolved pickups. No automatic switch back. Address validation reports new/changed dates without importing.
- Image selection summary at top, ellipsis for long labels, six special SVG motifs, live colour preview, and preview periods in weeks and calendar months. Full reset with confirmation and pre-reset backup. Removed separate calendar-delete menu. Uninstall cleanup for integration-owned files and resources.
- User data is stored in `/config/abfuhrinfolokal` to survive code updates. Remove the HA config entry before HACS files; static routes disappear after restarting HA. External calendars, unrelated files and automations are untouched. Status icons have a separate card settings menu.
- Tests use HA doubles and Chromium; live HA, HACS, provider and physical-device tests are pending.

## New in R0010

Calendar monitoring defaults to four or fewer pending collections, the whole calendar, and a daily persistent notification. Explicitly saved settings are retained; the previous implicit 28-day default is replaced. Opt-in automatic calendar checks run daily at a configurable time (08:00 by default) below the collection-count threshold, and stop once enough dates are available or on 7 January of the following year (configurable). All favourites are checked first, then an unambiguous year query parameter can be incremented. Automatic import requires separate consent and is limited to the active URL source with the same calendar address except for the year, a single unambiguous calendar and known mappings. Other favourites and unknown titles require manual import. A successful new-year address updates the same favourite ID. No automatic HTTP requests occur without opt-in. Results can be displayed as a persistent notification.

Collection reminders and monitoring support combined notification types, multiple mobile devices and scripts; all devices is resolved dynamically at delivery time. Legacy “Both” means persistent notification and HA event. Dynamic forms filter available entries and show relevant fields. Images are selected directly in bin/container/other galleries; the colour field includes a live bin or container on its left. Data management offers selective resetting of waste-type settings with backup and confirmation, keeping other data and identifiers intact.

## New in R0009

Manage named URL favourites from Calendar and data sources. Manual address verification shows blue, grey, green or red status and counts valid calendars in archives. Only confirmed imports save appointments; managing favourites does not change calendar data. URL and path fields start empty. The minimal view has one border, a shared relative-day label and one row per waste type. Optional pulsing offers timing, speed (2/3/4/6 s; default 3 s), intensity and colour; disabled by default. The live preview uses the actual card renderer and respects reduced motion. Waste types without a known date are shown by default; saved overrides remain intact. Ten coloured bins and ten containers, signal yellow #FFD700. The options dialog enhancements were tested with Chromium and HA doubles, not a running Home Assistant instance.

## Screenshots

Actual card code rendered in Chromium with fixed demo data and simulated HA elements; not live HA screenshots.

<table><tr><td width="33%" valign="top"><img src="assets/minimal.png" alt="Minimal view" width="100%"><br><strong>Minimal view</strong></td><td width="33%" valign="top"><img src="assets/compact.png" alt="Compact overview" width="100%"><br><strong>Compact overview</strong></td><td width="33%" valign="top"><img src="assets/preview.png" alt="Collection preview" width="100%"><br><strong>Collection preview</strong></td></tr></table>

## Installation via HACS

Add the repository as a custom integration repository in HACS, select version 0.1.0, install and restart Home Assistant.

`https://github.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal`

HACS asset (both channels): `HA-Integration-AbfuhrInfoLokal.zip`. [Release Notes](RELEASE_NOTES.md).

## Manual installation

Copy `custom_components/abfuhrinfolokal` to `/config/custom_components/abfuhrinfolokal`, restart HA, then add AbfuhrInfoLokal via Settings → Devices & services. Select a source and approve the mappings and preview. Edit the dashboard and search for AbfuhrInfoLokal in the card picker. The module is registered automatically in storage mode. Reload the browser/app if necessary and check Settings → Dashboards → Resources for `/abfuhrinfolokal_static/cards.js`. YAML resource mode requires manual module registration. Manual card YAML:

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

## Settings and sources

Configure the Local Calendar, local ICS/ZIP file (upload or path), and URL independently, then select exactly one active source. Imports exclude dates before today in HA's local timezone; review new, existing, changed and past entries before confirmation. Ignored original titles are remembered and excluded from subsequent imports. Preview and commit use the same filtered incoming collection list, with the first and last actual relevant collections. Ignore existing dates is enabled by default. Existing history is preserved. URL imports are manual only.

Cards – settings manages central defaults; Card appearance offers directly selectable Small, Standard and Large previews, highlighting the selection with a border and checkmark, and applies the size to selected card types. Unsupported frontend structures retain the native dropdown and static illustration. Saving ordinary settings returns to the parent menu. Card editors display effective values and allow per-card overrides. The overview entity is detected automatically. Minimal card has no outer frame; all cards default to weekday and date. Small targets the native tile height of 56 px when three text lines fit. Compact includes date and next pickup; preview defaults to 30 days without month grouping. Images on, action buttons off. Next collection uses the assigned bin image with a clock overlay; simultaneous types are alphabetical.

**Card migration:** Existing cards without `use_global` follow the central settings in R0007. Legacy local options are retained but inactive until "Use central card settings" is turned off. Editing an individual card option switches to individual mode. Collection date can be hidden or shown as weekday, date, or both. Default: weekday and date for all three cards. Explicitly saved options are retained. Existing cards need not be recreated.

**Voice data:** The next-collection sensor and waste-type sensors keep numeric days. `sensor.abfuhrinfolokal_abholung_heute` and `sensor.abfuhrinfolokal_abholung_morgen` provide waste names or No collection. Attributes: `abfallart`, `abfallarten`, `datum`, `wochentag`, `tage`, `zeitangabe`, `sprechtext`, `abholstatus`. 0 = Today, 1 = Tomorrow, 2 = Day after tomorrow, 3+ = In X days (speech; cards retain the original display). Expose entities to Assist as needed. No custom intents; VAPE runtime test pending. Entity registry may assign different IDs.

`button.abfuhrinfolokal_abholung_bestaetigen` confirms one pending collection today per press, alphabetically; individual buttons remain. Replacement dates and history management are available. Configured and detected waste types drive entities.

User images: `/config/abfuhrinfolokal/images/`; uploaded calendars: `/config/abfuhrinfolokal/calendars/`; backups: `/config/abfuhrinfolokal/backups/<entry_id>/`. Supported legacy raster images are copied without deleting originals. Standard images ship with the integration. Backups include integration data, uploaded images and calendars, but not external HA calendars or dashboard configuration. Unused user images can be deleted. Separate safety backups precede data changes. For updates replace only the program directory, restart HA and reload the frontend.

## Limitations

- No actual HA runtime or cross-device browser testing available; HA minimum version is a target, not verified compatibility. User acceptance tests for R0013 passed; independent live HACS verification remains pending.
- Configuration navigation adapted from VerbrauchsMonitor R0256: native HA forms, consistent buttons and back/cancel semantics. Live HA comparison remains necessary. Native controls are preserved if the frontend structure is unsupported.
- Parser supports reference cases, not every RFC 5545 variant (custom embedded VTIMEZONE, RANGE overrides, special encodings). Window ±730 days. File/URL refresh requires a manual import.
- Image upload, restore and navigation need live HA testing. No standalone calendar entity. Import matches stable UIDs and date/type; removed dates are retained. Nonstandard reuse of a UID may cause conflicts. Manual URL imports follow up to five HTTP(S) redirects without HTTPS downgrade. The user confirmed the Friesland 2026 URL through import preview in R0007; the 2027 URL returned no valid ICS data, and publication status is unverified. HTTP transport remains unchanged; manual address verification validates and caches calendar data. No independent live download (DNS unavailable). Restore across HA storage and config entry is not fully transactional.
- Jever fixture is reconstructed from dates provided in chat, not original bytes. Fixed independently specified expected results.
- GitHub workflows and statistics prepared, not run remotely; separate HACS build.

Tests: `Tests/Regressionstests.zip`; results: `Tests/Protokolle.zip`; technical docs: `Docs/Dokumentation.zip`.

Support: Support@gehtdoch.eu · MIT

<!-- DOWNLOAD-STATS:START -->
## Download statistics
[![Beta](https://raw.githubusercontent.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/download-statistics/beta.svg)](https://github.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/releases) [![Prod](https://raw.githubusercontent.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/download-statistics/prod.svg)](https://github.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/releases) [![Total](https://raw.githubusercontent.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/download-statistics/total.svg)](https://github.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/releases)
[![History](https://raw.githubusercontent.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/download-statistics/history.svg)](https://github.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/tree/download-statistics)

[Release and period statistics](https://github.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/tree/download-statistics). Counts downloads, not installations; badges appear after the first successful workflow.
<!-- DOWNLOAD-STATS:END -->

If useful, consider starring the project on GitHub.

## ☕ Support development

Do you find AbfuhrInfoLokal useful for keeping track of waste collection dates?

If you would like to support further development, you can buy me a coffee. Your support helps develop new features, implement improvements and maintain the integration.

<p align="center">
  <a href="https://buymeacoffee.com/muschelschubser26">
    <img src="https://img.shields.io/badge/Buy%20Me%20a%20Coffee-Support%20Development-FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black" alt="Buy Me a Coffee">
  </a>
</p>

<p align="center">
  Thank you for your support! ❤️
</p>
