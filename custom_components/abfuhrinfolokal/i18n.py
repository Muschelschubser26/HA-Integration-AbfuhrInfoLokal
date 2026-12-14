"""Central UI and notification text."""
WORDS={'calendar':('Lokaler Kalender','Local calendar'),'file':('Lokale Kalenderdatei','Local calendar file'),'url':('Kalender-URL','Calendar URL'),'ignore':('Ignorieren','Ignore'),'new_type':('Neue Abfallart','New waste type'),'either':('Zeit oder Bestätigung','Time or confirmation'),'time':('Uhrzeit','Time'),'confirmation':('Nur Bestätigung','Confirmation only'),'title':('Titel','Title'),'description':('Beschreibung','Description'),'categories':('Kategorie','Categories'),'location':('Ort','Location'),'all':('Alle Abfallarten','All waste types'),'persistent':('Dauerhafte Benachrichtigung','Persistent notification'),'event':('HA-Ereignis','HA event'),'both':('Beides','Both'),'warning':('Der Abfuhrkalender enthält nur noch wenige zukünftige Termine.','The collection calendar has few remaining future dates.'),'reminder':('Abfuhrerinnerung','Collection reminder'),'confirm':('Abholung bestätigen','Confirm collection'),'missed':('Abholung ausgefallen','Missed collection'),'undo':('Status zurücksetzen','Reset status'),'confirmed':('Bestätigt','Confirmed')}
WORDS.update({'standard_image':('Standardbild','Default image'),'current_image':('Aktuelles Bild','Current image'),'upload_image':('Eigenes Bild hochladen','Upload image'),'custom_image':('Eigenes Bild','Custom image'),'days':('Tage','days'),'weeks':('Wochen','weeks'),'months':('Monate','months'),'unlimited':('Unbegrenzt','Unlimited'),'date':('Nächster Abfuhrtermin','Next collection'),'alpha':('Alphabetisch','Alphabetical'),'custom':('Individuelle Reihenfolge','Custom order'),'mobile':('Mobile Benachrichtigung','Mobile notification'),'script':('Home-Assistant-Script','Home Assistant script'),'per_type':('Je Abfallart','Per waste type'),'once':('Einmalig','Once'),'daily':('Täglich','Daily'),'weekly':('Wöchentlich','Weekly'),'monthly':('Monatlich','Monthly')})
WORDS.update({'assumed':('Als abgeholt gewertet','Assumed collected'),'closed':('Abgeschlossen','Closed'),'pending_override':('Offen','Pending'),'replacement':('Ersatztermin','Replacement date')})
WORDS.update({'all_statuses':('Alle Status','All statuses'),'uploaded_calendar':('Hochgeladene Datei','Uploaded file')})
def language(hass): return 'de' if not getattr(hass.config,'language',None) or hass.config.language.startswith('de') else 'en' if hass.config.language.startswith('en') else 'de'
def tr(hass,key): return WORDS.get(key,(key,key))[0 if language(hass)=='de' else 1]

WORDS.update({'card_minimal':('Minimalansicht','Minimal view'),'card_compact':('Kompaktübersicht','Compact overview'),'card_preview':('Abfuhrvorschau','Collection preview'),'size_small':('Klein','Small'),'size_standard':('Standard','Standard'),'size_large':('Groß','Large'),'format_none':('Nicht anzeigen','Do not show'),'format_weekday':('Wochentag','Weekday'),'format_date':('Datum','Date'),'format_both':('Wochentag und Datum','Weekday and date')})

WORDS.update({'choose_favorite':('Bitte auswählen','Please select'), 'pulse_when_today':('Heutiger Abholung','Today'), 'pulse_when_tomorrow':('Morgiger Abholung','Tomorrow'), 'pulse_when_both':('Heutiger und morgiger Abholung','Today and tomorrow'), 'pulse_speed_fast':('Schnell (2 Sekunden)','Fast (2 seconds)'), 'pulse_speed_normal':('Normal (3 Sekunden)','Normal (3 seconds)'), 'pulse_speed_slow':('Langsam (4 Sekunden)','Slow (4 seconds)'), 'pulse_speed_very_slow':('Sehr langsam (6 Sekunden)','Very slow (6 seconds)'), 'pulse_strength_soft':('Dezent','Subtle'), 'pulse_strength_medium':('Mittel','Medium'), 'pulse_strength_strong':('Deutlich','Strong'), 'pulse_color_auto':('Automatisch – Farbe der Abfallart','Automatic – waste type colour'), 'pulse_color_red':('Rot','Red'), 'pulse_color_orange':('Orange','Orange'), 'pulse_color_yellow':('Gelb','Yellow'), 'pulse_color_blue':('Blau','Blue'), 'pulse_color_green':('Grün','Green')})
WORDS.update({'count':('Anzahl zukünftiger Abholungen','Number of future collections'),'all_devices':('Alle Geräte','All devices'),'all_settings':('Alle Einstellungen','All settings'),'reset_name':('Anzeigenamen','Display names'),'reset_color':('Farben','Colours'),'reset_image':('Tonnen- und Containerbilder','Bin and container images'),'reset_cutoff':('Abfuhrzeit','Collection time'),'reset_mode':('Abholbestätigung','Collection confirmation'),'reset_done':('Ausgewählte Einstellungen wurden zurückgesetzt.','Selected settings have been reset.')})

WORDS.update({'period_1w': ('1 Woche', '1 week'), 'period_2w': ('2 Wochen', '2 weeks'), 'period_3w': ('3 Wochen', '3 weeks'), 'period_1m': ('1 Monat', '1 month'), 'period_2m': ('2 Monate', '2 months'), 'period_3m': ('3 Monate', '3 months'), 'period_6m': ('6 Monate', '6 months'), 'period_12m': ('12 Monate', '12 months')})

WORDS.update({'backup':('Manuelle Datensicherung','Manual backup'),'before_full_reset':('Vor vollständigem Zurücksetzen','Before full reset'),'before_reset':('Vor Zurücksetzen','Before reset'),'before_restore':('Vor Wiederherstellen','Before restore'),'before_delete':('Vor Löschen','Before deletion'),'before_auto_update':('Vor Kalenderaktualisierung','Before calendar update'),'before_source_switch':('Vor Datenquellenwechsel','Before source switch')})


def collection_count(count,lang,kind='remaining'):
    """Localized singular/plural count for notifications and calendar imports."""
    if lang=='de':return f'{count} '+(('verbleibende Abholung' if count==1 else 'verbleibende Abholungen') if kind=='remaining' else ('neuer Abholtermin' if count==1 else 'neue Abholtermine'))
    return f'{count} '+('remaining ' if kind=='remaining' else 'new ')+('collection' if count==1 else 'collections')

WORDS.update({'remaining':('Anzahl verbleibender Abholungen','Number of remaining collections')})

WORDS.update({'before_import':('Vor Kalenderimport','Before calendar import')})


def collection_warning(count, lang):
    """One localized sentence; plural and zero are distinct, without changing warning thresholds."""
    if lang == 'de':
        if count == 0: return 'Der Abfuhrkalender enthält keine zukünftigen Abholtermine mehr.'
        if count == 1: return 'Der Abfuhrkalender enthält nur noch einen zukünftigen Abholtermin.'
        return f'Der Abfuhrkalender enthält nur noch {count} zukünftige Abholtermine.'
    if count == 0: return 'The collection calendar has no future collection dates left.'
    if count == 1: return 'The collection calendar has only one future collection date left.'
    return f'The collection calendar has only {count} future collection dates left.'

WORDS.update({'after_import':('Nach Kalenderimport','After calendar import')})
