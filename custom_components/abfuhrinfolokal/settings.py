"""Pure settings helpers, shared by UI and runtime."""
from datetime import date, timedelta
from calendar import monthrange
from uuid import uuid4
import re

DASHBOARD_DEFAULTS={
 'minimal':{'show_images':True,'show_date':True,'show_actions':False,'size':'standard','pulse':False,'pulse_when':'today','pulse_speed':'normal','pulse_strength':'soft','pulse_color':'auto'},
 'compact':{'show_images':True,'show_date':True,'show_actions':False,'highlight':True,'show_unknown':True,'sort':'date','sort_direction':'asc','size':'standard'},
 'preview':{'show_actions':False,'show_images':True,'show_weekday':True,'show_days':True,'group_month':False,'days':30,'size':'standard'},
}

PULSE_CHOICES={
    "pulse_when":("today","tomorrow","both"),
    "pulse_speed":("fast","normal","slow","very_slow"),
    "pulse_strength":("soft","medium","strong"),
    "pulse_color":("auto","red","orange","yellow","blue","green"),
}

CONTROL_KEYS=('confirm','missed','undo')
PREVIEW_PERIODS={'7':(7,'1w'),'14':(14,'2w'),'21':(21,'3w'),'30':(30,'1m'),'60':(60,'2m'),'90':(90,'3m'),'180':(180,'6m'),'365':(365,'12m')}
def controls(opts,key):
    value=opts.get('types',{}).get(key,{}).get('controls',[])
    return ['undo'] if 'undo' in value else [x for x in ('confirm','missed') if x in value]

def card_controls(opts):
    return any(set(controls(opts,k)) & {'confirm','missed'} for k in opts.get('types',{}))

def status_settings(opts):
    value=opts.get('status_icons',{})
    return {'show_warning':value.get('show_warning',True),'warning_limit':int(value.get('warning_limit',2)),'show_update':value.get('show_update',True)}

def dashboard_defaults(opts,mode):
    result=dict(DASHBOARD_DEFAULTS[mode]); saved=opts.get('dashboard_defaults',{}).get(mode,{})
    if mode=='preview': result['days']=int(opts.get('preview_days',30))
    else: result['show_actions']=opts.get('show_actions',False)
    result.update(saved)
    result['size']=result['size'] if result['size'] in ('small','standard','large') else 'standard'
    if mode=='compact':
        if result['sort'] not in ('date','alpha','remaining','custom'):result['sort']='date'
        if result['sort_direction'] not in ('asc','desc'):result['sort_direction']='asc'
    POSITIONS=('left','after_left','after_middle','after_right');SIZES=('small','standard','large')
    legacy={'left':'left','right':'after_middle'}.get(saved.get('image_position'),saved.get('image_position','after_left'))
    positions=saved.get('image_positions',{})
    result['image_positions']={}
    for k in SIZES:
        position=positions.get(k,legacy)
        result['image_positions'][k]=position if position in POSITIONS else 'after_left'
    result['image_position']=result['image_positions'].get(result['size'],'after_left')
    if 'date_format' not in saved:
        if mode=='preview': result['date_format']='both' if result.get('show_weekday',True) else 'date'
        else: result['date_format']='both' if result.get('show_date',False) else 'none'
    if result['date_format'] not in ('none','weekday','date','both'):result['date_format']='both'
    if mode=='minimal':
        for key,choices in PULSE_CHOICES.items():
            if result[key] not in choices:result[key]=DASHBOARD_DEFAULTS[mode][key]
        result['pulse']=result['pulse'] is True
    return result

def reminders(opts):
    """Normalize legacy rules without changing their scope or enabled status."""
    import hashlib
    out=[]
    for i,r in enumerate(opts.get('reminders',[])):
        v=dict(r); v.setdefault('id',hashlib.sha256(repr(sorted(r.items())).encode()+str(i).encode()).hexdigest()[:20]); v.setdefault('name',''); v.setdefault('types',[v.get('type','all')]); v.setdefault('enabled',True); v.setdefault('suppress_confirmed',True); out.append(v)
    return out

# Stable area identifiers follow the group rather than its currently active source.
ALL_AREAS = '__all__'
WARNING_FIELDS = ('warning_enabled','warning_unit','warning_amount','warning_days','warning_scope',
                  'warning_repeat','warning_channels','warning_channel','warning_mobile_targets',
                  'warning_script_targets','warning_target','warning_time','warning_weekday','warning_monthday')


def notification_areas(options):
    from .source_switch import validate_groups
    # Validating group membership never needs to copy the calendar snapshots.
    cfg = options.get('source_switch', {})
    if not isinstance(cfg, dict) or not cfg.get('groups'):
        return []
    try:
        return validate_groups(cfg['groups'], options.get('sources', {}))
    except (ValueError, TypeError, AttributeError):
        return []


def source_area(options, source_id):
    return next(('area:'+g['id'] for g in notification_areas(options) if source_id in g['sources']), None)


def warning_profile(options, area):
    """Absent overrides inherit globals; never apply another area's settings."""
    if area is None or area == ALL_AREAS:
        return options
    profiles = options.get('area_warnings', {})
    profile = profiles.get(area) if isinstance(profiles, dict) else None
    if not isinstance(profile, dict):
        return options
    # A saved profile is independent of later global changes. Clear old global
    # targets and schedule keys before reading the explicitly saved profile.
    return {**{k:v for k,v in options.items() if k not in WARNING_FIELDS},
            **{k:v for k,v in profile.items() if k in WARNING_FIELDS}}


def reminder_applies(rule, area, manual=False):
    scope = rule.get('area_ids', [ALL_AREAS])
    return (isinstance(scope, list) and (ALL_AREAS in scope or
            (not manual and area is not None and area in scope)))


def new_reminder():
    # A new rule requires an explicit waste-type selection; legacy rules are unchanged.
    return {'id':uuid4().hex,'name':'','types':[],'lead':1,'time':'18:00:00','channel':'persistent','target':'','enabled':True,'suppress_confirmed':True}

def subtract_months(day,months):
    n=day.year*12+day.month-1-months; y,m=divmod(n,12); m+=1
    return date(y,m,min(day.day,monthrange(y,m)[1]))

def warning_due(today,last,amount,unit):
    if last is None:return True
    if unit=='months':return today>=subtract_months(last,amount)
    return today>=last-timedelta(days=amount*(7 if unit=='weeks' else 1))

def repeat_due(today,previous,repeat):
    if previous is None:return True
    if repeat=='once':return False
    old=date.fromisoformat(previous)
    if repeat=='monthly':return old<=subtract_months(today,1)
    return (today-old).days >= (7 if repeat=='weekly' else 1)

def normalized_types(values):
    return ['all'] if 'all' in values else list(dict.fromkeys(values))

def image_url(value):
    if isinstance(value,str) and re.fullmatch(r'/local/abfuhrinfolokal/[A-Za-z0-9_/-]+\.(?:png|jpe?g|webp|svg)',value,re.I) and '..' not in value:return value
    if isinstance(value,str) and re.fullmatch(r'/abfuhrinfolokal_images/[0-9a-f]{64}\.(?:png|webp|gif|jpe?g|svg)',value):return value
    if isinstance(value,str) and re.fullmatch(r'/abfuhrinfolokal_static/(?:[a-z_]+\.svg|three_d_(?:bin|container)_(?:gray|yellow|blue|brown|red|taupe|teal|green|olive|purple)\.png)',value):return value
    return ''


def warning_settings(opts):
    """New defaults only; preserve explicitly saved legacy settings."""
    legacy=opts.get('warning_days',28)
    if 'warning_amount' not in opts and 'warning_unit' not in opts and legacy==28:return 4,'count',opts.get('warning_repeat','daily')
    return (int(opts.get('warning_amount',legacy)),opts.get('warning_unit','days'),opts.get('warning_repeat','daily'))

def channels(value):
    if isinstance(value,str): value=['persistent','event'] if value=='both' else [value]
    return list(dict.fromkeys(x for x in (value or []) if x in ('persistent','mobile','script','event')))

def reset_types(opts,keys,fields):
    """Remove overrides, not identities, mappings or historical records."""
    from copy import deepcopy
    from .engine import CATALOG
    result=deepcopy(opts)
    for key in keys:
        item=result.get('types',{}).get(key,{})
        for field in ('name','color','image'):
            if field in fields:
                if field=='name' and key not in CATALOG:
                    item['name']=item.get('default_name',item.get('name',key))
                else:item.pop(field,None)
        for field,container in [('cutoff','cutoffs'),('mode','modes')]:
            if field in fields:result.get(container,{}).pop(key,None)
    return result
