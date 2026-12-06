"""Read-only, localized Assist attributes from the existing central model."""
from datetime import date

WEEKDAYS={'de':('Montag','Dienstag','Mittwoch','Donnerstag','Freitag','Samstag','Sonntag'),'en':('Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday')}

def time_text(days,lang):
    de=lang=='de'
    if days is None:return 'Kein Termin bekannt' if de else 'No known collection'
    if days<0:return 'Überfällig' if de else 'Overdue'
    if days==0:return 'Heute' if de else 'Today'
    if days==1:return 'Morgen' if de else 'Tomorrow'
    if days==2:return 'Übermorgen' if de else 'Day after tomorrow'
    return f'In {days} Tagen' if de else f'In {days} days'

def voice_attributes(rows,lang='de',offset=None):
    """For next pickup select only the earliest day, not the UI's combined today/tomorrow group."""
    de=lang=='de'; lang='de' if de else 'en'
    candidates=[r for r in rows if r.get('date') and r.get('days') is not None]
    if offset is not None:candidates=[r for r in candidates if r['days']==offset]
    elif candidates:
        first=min(r['date'] for r in candidates);candidates=[r for r in candidates if r['date']==first]
    candidates=sorted(candidates,key=lambda r:(r['name'].casefold(),r['type']))
    names=list(dict.fromkeys(r['name'] for r in candidates));days=candidates[0]['days'] if candidates else None
    stamp=candidates[0]['date'] if candidates else None
    weekday=WEEKDAYS[lang][date.fromisoformat(stamp).weekday()] if stamp else None
    when=time_text(days,lang)
    joined=(' und ' if de else ' and ').join([', '.join(names[:-1]),names[-1]]) if len(names)>1 else (names[0] if names else '')
    if names:
        if de: speech=f'{when} steht folgende Abholung an: {joined}.' if len(names)==1 else f'{when} stehen folgende Abholungen an: {joined}.'
        else:speech=f'{joined} '+('is' if len(names)==1 else 'are')+f' collected {when.lower()}.'
    elif offset is not None:
        speech=f'{time_text(offset,lang)} findet keine Abholung statt.' if de else f'No collection {time_text(offset,lang).lower()}.'
    else:speech='Kein Abholtermin bekannt.' if de else 'No known collection.'
    return {'abfallart':joined or None,'abfallarten':names,'datum':stamp,'wochentag':weekday,'tage':days,'zeitangabe':when,'sprechtext':speech,'abholstatus':[{'abfallart':r['name'],'status':r.get('status','pending')} for r in candidates]}
