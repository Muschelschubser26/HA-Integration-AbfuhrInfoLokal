"""Switch only from a successfully read empty source to a verified alternative."""
from copy import deepcopy
from .sources import migrate, project, KINDS
from .engine import model
from .i18n import language,tr
from .local_storage import Backup
from .const import DOMAIN
from .settings import channels

async def check_switch(rt,now):
    opts=rt.options;cfg=opts.get('source_switch',{})
    if not cfg.get('enabled',True) or not rt.available or rt.data.get('upcoming') or getattr(rt,'switch_pending',False):return False
    o=migrate(opts); candidates=[]
    for kind in KINDS:
        if kind==opts.get('source') or not o['sources'].get(kind,{}).get('location'):continue
        target=project(o,kind)
        try:
            if kind=='calendar':
                from .source import load
                events,members=await load(rt.hass,target)
                if members:continue
            else:events=target.get('snapshot',[])
            data,_=model(events,now,target,rt.history,language(rt.hass))
            pending=[e for e in data['upcoming'] if e['days']>=0]
            if pending:candidates.append((pending[0]['date'], -len(pending),kind,target,len(pending)))
        except Exception:continue
    if not candidates:return False
    day,_,kind,target,count=min(candidates,key=lambda x:x[:3]);h=rt.hass
    if (dict(rt.entry.data)|dict(rt.entry.options))!=opts:return False
    backup=Backup(h.config.path(DOMAIN,'backups',rt.entry.entry_id,'before_source_switch.json'),h.config.path(DOMAIN,'images'),h.config.path(DOMAIN,'calendars'))
    await h.async_add_executor_job(backup.write,{'options':deepcopy(opts),'history':rt.history,'sent':rt.sent,'warnings':rt.warnings,'auto_check':rt.auto_check,'calendar_cache':rt.calendar_cache,'date':now.isoformat()})
    if (dict(rt.entry.data)|dict(rt.entry.options))!=opts:return False
    await rt.save()
    h.config_entries.async_update_entry(rt.entry,options=target)
    rt.switch_pending=True
    de=language(h)=='de';message=(f'Automatischer Datenquellenwechsel: {tr(h,opts["source"])} → {tr(h,kind)}. Verfügbare Abholtermine: {count}. Nächste Abholung: {day}.' if de else f'Automatic source switch: {tr(h,opts["source"])} → {tr(h,kind)}. Remaining collections: {count}. Next: {day}.')
    for channel,t in rt._delivery_targets(cfg.get('channels',['persistent']),cfg):
        try:await rt._deliver(channel,t,'AbfuhrInfoLokal',message,f'{DOMAIN}_{rt.entry.entry_id}_source_switch',{'event_kind':'source_switch','old_source':opts['source'],'new_source':kind,'count':count,'date':day})
        except Exception as exc:rt._delivery_warning('source_switch',exc)
    return True
