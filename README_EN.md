![AbfuhrInfoLokal](https://raw.githubusercontent.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/main/assets/abfuhrinfolokal-banner.png)

All integration-managed runtime files reside exclusively in `/config/custom_components/abfuhrinfolokal/data/`. HACS `persistent_directory: data` preserves this folder during normal updates. Earlier managed runtime directories are cleaned up after verified transfer; competing older files are kept separately in the migration archive inside `data/` and are never automatically adopted as current state. Unknown external files remain untouched. HA-managed storage/registry data and external calendar sources are retained. Independently back up the entire HA configuration before updates; during manual updates, do not replace or delete `data/`.

Manual backups use dated filenames (AbfuhrInfoLokal-Backup-YYYYMMDD.json). Backups from different days are retained; restore displays creation date, type and reason. Calendar monitoring evaluates consolidated dates per collection area. Warnings and reminders can be configured globally or for specific collection areas.


Collection areas are managed in one place. Assigned calendars and additional collections form the central waste collection calendar; cards and status badges use this shared schedule. 20 default waste types; existing mappings are retained. Imports and revocations require explicit confirmation; automatic settings can be saved only after a change.

# AbfuhrInfoLokal

**Version 0.1.5**

[Deutsch](https://github.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/blob/main/README.md)

## Keep track of your waste collection dates

AbfuhrInfoLokal is a Home Assistant integration for locally managing, displaying and monitoring waste collection dates.

Customisable dashboard cards, automatic collection reminders and calendar monitoring help you avoid missing a collection.

Setup and management take place entirely through the Home Assistant user interface. No additional helpers, automations or scripts are required for the core features.

## Features at a glance

- Optional import of verified URL calendars into existing local Home Assistant calendars, with preview and duplicate detection.
- Import collection calendars from ICS files, ZIP archives, URLs or existing Home Assistant calendars.
- Custom waste types, colours, bins, containers and your own images.
- Image catalogue with 40 classic and 3D bin/container images in ten colours, other symbols and custom images. Filter by type, colour and name.
- Three independently configurable dashboard cards.
- Customisable collection reminders.
- Monitoring of remaining collection dates.
- Optional automatic calendar checks and updates.
- Optional automatic data source switching.
- Confirmation of completed or missed collections.
- Data management → Backup lets you create, restore and delete backups. You can review and delete several manual daily backups together. Automatic backups are preserved.
- Under **Calendar and data sources → Manage data sources**, rename a source or confirm deletion of an imported file or URL calendar. Local Home Assistant calendars are protected. The central list is rebuilt from the remaining sources.
- During import, you can assign a new source to an existing collection area.
- You can import additional ICS files and URL calendars at any time, even while previous collections are pending. Add dates directly to connected local HA calendars. Assign related sources to one collection area: valid dates are combined across years, and an outdated URL alone does not trigger a warning when coverage is sufficient. Automatic URL checks run throughout the year when enabled.
- Under **Card settings → Status icons**, Show clock icon is off by default. While details are open, the highlight extends to the edges of the selected entry.
- Sensors and confirmation sensors without upcoming or pending dates are disabled and reactivated when needed. Manually disabled sensors stay disabled.
- Resource-conscious updates: on relevant changes, date boundaries and collection times, and at configured reminder or URL check times. Local HA calendars are read individually on changes, with an hourly safety read. On failure, each calendar entity gets at most three retries after 30, 60 and 120 seconds (measured from the end of the previous read). The next read is triggered by the hourly safety check or a relevant calendar change. Cached dates are retained; after the attempts are exhausted, one warning is logged per continuous outage.
- Local data processing without mandatory cloud services; optional URL analysis disabled by default.
- German and English language support and light and dark themes.

- Image position per card type and display size, aligned bin images, single-line date below the image area, subtle dividers between bins sharing a collection date, shared details on click/tap and individual mouse-over tooltips. Images align with the top of waste names; in Compact overview “After text – Left”, image placement is calculated per entry.
- Shared URL calendar discovery with selection of multiple valid calendars.
- Custom SVG, PNG, WebP, JPEG and GIF images, including raster animations.

- Additional collections, such as bulky waste, with an optional one-time reminder.
- Independent calendar warnings and internet calendar updates with configurable check intervals.

- Compact overview with sorting by collection date, name or remaining collections and selectable direction.
- Annual check period with day and month selectors; saved URL approvals per address.

- Multiple independent calendar sources and per-card multi-selection.

## Dashboard cards

**Minimal view**

A space-saving display of the next collection day and all waste types due for collection.

**Compact overview**

All waste types at a glance, each with its next collection date.

**Collection preview**

A chronological overview of all collections within a configurable time period.

Select the data sources in the card editor. Use Individual waste type selection to select individual or all waste types, specify counts in the compact overview and collection preview, and move entries with arrows. Source captions are optional and editable per card. Only selected sources are displayed. Select the central display size directly from its preview. Central appearance applies by default; explicitly disable it for local values, which are preserved when switching. The compact card highlights the earliest collection date without duplicate entries. Administrators can import unambiguous saved favourites directly; use the import wizard if mapping is required.

![AbfuhrInfoLokal – dashboard cards, status indicators, bin and container colours and shapes (examples)](https://raw.githubusercontent.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/main/assets/card-overview-en.png)

Coverage for each waste type is calculated across all assigned calendars. With few collections remaining, ! warns and A/X indicates available automatic continuation or its absence. Tap the bin image for current status badges, source names and remaining counts.


Calendars in the same area form a central waste collection calendar with chronological dates without duplicates. Additional collections can be assigned to an area. Map event names to waste types across sources. Cards use the combined list; individual sources remain available as explicit filters. Individual waste type entries default to all selected sources.

Data sources can have an optional custom name and can be renamed under **Calendar and data sources → Manage data sources → Rename data sources**. The card selection also determines the status of each waste type.

## Installation

[User manual (PDF)](AbfuhrInfoLokal-User-Manual-EN.pdf)

AbfuhrInfoLokal can be installed via HACS. After installation, set it up in Home Assistant under “Devices & services”.

## Privacy

All calendar data and settings are processed and stored locally. Internet access occurs as part of the configured online calendar features. Only after explicit consent, the specified public calendar URL (max. 255 characters) and the year-change recognition result are submitted to AbfuhrInfoLokal over HTTPS. No other Home Assistant, device or usage data are transmitted. The hosting provider may record the IP address for technical reasons. Consent can be revoked under Data sources; previously submitted URLs remain stored by the recipient. Submission failures do not affect calendar imports.

Assigned calendars restrict automatic continuation to approved sources. Exhausted assigned URL calendars are retained for discovering future dates. Cards can display several sources or areas. Special waste types and four-wheel containers are recognised separately; existing custom mappings are retained.

## Support and contributions

Questions, suggestions and bug reports can be submitted via [GitHub](https://github.com/Muschelschubser26/HA-Integration-AbfuhrInfoLokal/issues).

If you enjoy AbfuhrInfoLokal and would like to support its continued development, a coffee would be appreciated.

[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-Support%20Development-FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://buymeacoffee.com/muschelschubser26)
