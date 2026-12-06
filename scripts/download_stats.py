"""Read GitHub asset counts only. Keep historical IDs and observation periods."""
import argparse, collections, csv, datetime, html, io, json, os, re, tempfile
from pathlib import Path
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

HACS='HA-Integration-AbfuhrInfoLokal.zip'
PROJECT=re.compile(r'Integration-AbfuhrInfoLokal-(\d+\.\d+\.\d+)-(Beta|Prod)-R\d+\.zip')

def pages(url,token):
    for page in range(1,10001):
        request=Request(f'{url}?per_page=100&page={page}',headers={'Accept':'application/vnd.github+json','Authorization':f'Bearer {token}','User-Agent':'AbfuhrInfoLokal-release-tools'})
        with urlopen(request,timeout=30) as r: items=json.load(r)
        if not isinstance(items,list): raise ValueError('Unexpected API result')
        yield from items
        if len(items)<100: return
    raise RuntimeError('Page limit reached')

def classify(release,asset):
    if release['draft']: return None
    tag=release['tag_name']; env='Beta' if release['prerelease'] else 'Prod'; name=asset['name']
    pattern=r'\d+\.\d+\.\d+-beta\.\d+' if env=='Beta' else r'\d+\.\d+\.\d+'
    if not re.fullmatch(pattern,tag): return None
    if name==HACS: kind='HACS'
    elif (m:=PROJECT.fullmatch(name)) and m[2]==env and m[1]==tag.split('-')[0]: kind='Projekt'
    else: return None
    count=asset['download_count']
    if type(count) is not int or count<0: raise ValueError('Invalid count')
    return {'release_id':release['id'],'asset_id':asset['id'],'tag':tag,'environment':env,'name':name,'kind':kind,'count':count}

def fetch(repo,token):
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repo) or not token: raise ValueError('Missing repository or token')
    base=f'https://api.github.com/repos/{repo}/releases'; rows={}
    for release in pages(base,token):
        if release['draft']: continue
        for asset in pages(f'{base}/{int(release["id"])}/assets',token):
            if (row:=classify(release,asset)) is not None:
                key=row['asset_id']
                if key in rows and row!=rows[key]: raise ValueError('Conflicting asset ID')
                rows[key]=row
    return sorted(rows.values(),key=lambda x:x['asset_id'])

def accumulate(history):
    last={}; increases=collections.Counter(); byday=collections.Counter()
    for snap in history:
        stamp=datetime.datetime.fromisoformat(snap['date']); day=(stamp.astimezone(ZoneInfo('Europe/Berlin')).date().isoformat() if stamp.tzinfo else snap['date'][:10])
        seen=set()
        for a in snap['assets']:
            k=a['asset_id']; count=a['count']; old=last.get(k); previous=old['count'] if old else 0
            if k in seen: raise ValueError('Duplicate asset ID')
            seen.add(k)
            if old and any(a.get(f)!=old.get(f) for f in ('release_id','environment','kind','tag','name')): raise ValueError('Asset metadata changed')
            delta=max(0,count-previous)
            if count>=previous: last[k]=a
            increases[(a['environment'],a['kind'])]+=delta
            byday[(day,a['environment'])]+=delta
    return last,increases,byday

def periods(days):
    out=collections.Counter()
    for (day,env),n in days.items():
        d=datetime.date.fromisoformat(day); monday=d-datetime.timedelta(days=d.weekday())
        for kind,key in [('day',day),('week',monday.isoformat()),('month',day[:7]),('year',day[:4])]: out[kind,key,env]+=n
    return out

def atomic(p,s):
    p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile('w',encoding='utf-8',dir=p.parent,delete=False) as f: f.write(s); temp=f.name
    os.replace(temp,p)

def csv_text(header,rows):
    f=io.StringIO(); w=csv.writer(f,lineterminator='\n');w.writerow(header);w.writerows(rows);return f.getvalue()

def badge(label,count):
    label=html.escape(label);v=str(count);left=len(label)*7+16;right=max(34,len(v)*8+16);width=left+right
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="20" role="img"><title>{label}: {v}</title><rect width="{width}" height="20" rx="3" fill="#555"/><rect x="{left}" width="{right}" height="20" rx="3" fill="#2678a2"/><g fill="#fff" text-anchor="middle" font-family="Verdana,sans-serif" font-size="11"><text x="{left/2}" y="14">{label}</text><text x="{left+right/2}" y="14">{v}</text></g></svg>\n'

def history_svg(days):
    dates=sorted({d for d,e in days}); maximum=max([1]+[sum(days[d,e] for e in ('Beta','Prod')) for d in dates]); dates=dates[-90:]; width=max(620,72+len(dates)*12);chart=[]
    for i,d in enumerate(dates):
        x=52+i*(width-76)/max(1,len(dates)); b=days[d,'Beta']*140/maximum;p=days[d,'Prod']*140/maximum
        chart.append(f'<g><title>{d}: Beta {days[d,"Beta"]}, Prod {days[d,"Prod"]}</title><rect x="{x:.1f}" y="{170-b:.1f}" width="8" height="{b:.1f}" fill="#2678a2"/><rect x="{x:.1f}" y="{170-b-p:.1f}" width="8" height="{p:.1f}" fill="#607d3b"/></g>')
    labels=f'{dates[0]} – {dates[-1]}' if dates else 'No observations'
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="220" viewBox="0 0 {width} 220" role="img"><title>Observed download increments</title><rect width="100%" height="100%" fill="#fff"/><g font-family="sans-serif" font-size="12" fill="#333"><text x="18" y="20">Downloads / observation day · Beta (blue) / Prod (green)</text><text x="8" y="40">{maximum}</text><path d="M45 32V170H{width-12}" fill="none" stroke="#aaa"/>{"".join(chart)}<text x="50" y="192">{labels}</text><text x="50" y="209">First observation includes existing counts; not exact download timestamps.</text></g></svg>\n'

def render(history):
    last,totals,days=accumulate(history); p=periods(days); outputs={}
    for env in ('Beta','Prod','Total'):
        n=sum(v for (e,k),v in totals.items() if env=='Total' or env==e);outputs[env.lower()+'.svg']=badge(env+'-Downloads',n)
    outputs['history.svg']=history_svg(days)
    outputs['downloads.csv']=csv_text(['observed_at','release_id','asset_id','tag','environment','kind','filename','cumulative','delta'],((s['date'],a['release_id'],a['asset_id'],a['tag'],a['environment'],a['kind'],a['name'],a['count'],delta) for s,a,delta in observations(history)))
    outputs['periods.csv']=csv_text(['period','start','environment','observed_downloads'],((*k,n) for k,n in sorted(p.items())))
    lines=['# Downloadstatistik / Download statistics','','GitHub release asset downloads, not installations. Observed increments, first observation includes existing counts. Europe/Berlin, weeks start Monday.','', 'Last changed observation: '+history[-1]['date'],'','![History](history.svg)','','| Environment | HACS | Project | Total |','|---|---:|---:|---:|']
    for env in ('Beta','Prod'):
        h,t=totals[env,'HACS'],totals[env,'Projekt'];lines.append(f'| {env} | {h} | {t} | {h+t} |')
    lines.append(f'| Total | {sum(totals[e,"HACS"] for e in ("Beta","Prod"))} | {sum(totals[e,"Projekt"] for e in ("Beta","Prod"))} | {sum(totals.values())} |')
    versions=collections.Counter(); release_totals=collections.Counter()
    for a in last.values():
        versions[a['tag'].split('-')[0],a['environment']]+=a['count'];release_totals[a['tag'],a['environment']]+=a['count']
    lines+=['','### Versions','','| Version | Beta | Prod |','|---|---:|---:|']
    for v in sorted({k[0] for k in versions},key=lambda v:tuple(map(int,v.split('.'))),reverse=True): lines.append(f'| {v} | {versions[v,"Beta"]} | {versions[v,"Prod"]} |')
    lines+=['','### Release totals','','| Release | Environment | Downloads |','|---|---|---:|']
    for (tag,env),n in sorted(release_totals.items()): lines.append(f'| {tag} | {env} | {n} |')
    lines+=['','| Release | Asset | Downloads |','|---|---|---:|']
    for a in sorted(last.values(),key=lambda x:(x['tag'],x['name'],x['asset_id'])): lines.append(f'| {a["tag"]} | {a["name"]} ({a["asset_id"]}) | {a["count"]} |')
    for kind in ('day','week','month','year'):
        lines+=['',f'### {kind.title()}','','| Period | Beta | Prod |','|---|---:|---:|']
        for d in sorted({k[1] for k in p if k[0]==kind},reverse=True)[:30]: lines.append(f'| {d} | {p[kind,d,"Beta"]} | {p[kind,d,"Prod"]} |')
    lines+=['','[All observation data](downloads.csv) · [All period data](periods.csv) · [JSON history](downloads.json)']
    outputs['README.md']='\n'.join(lines)+'\n';return outputs

def observations(history):
    last={}
    for s in history:
        for a in s['assets']:
            k=a['asset_id'];old=last.get(k,0);new=a['count'];yield s,a,max(0,new-old);last[k]=max(old,new)

def update(directory,repo,current,stamp):
    path=directory/'downloads.json';state=json.loads(path.read_text()) if path.exists() else {'repository':repo,'history':[]}
    if state['repository']!=repo: raise ValueError('Statistics repository mismatch')
    history=state['history']
    if not history or history[-1]['assets']!=current: history.append({'date':stamp,'assets':current})
    outputs=render(history);outputs['downloads.json']=json.dumps(state,ensure_ascii=False,indent=2)+'\n'
    for name,value in outputs.items():
        f=directory/name
        if not f.exists() or f.read_text()!=value: atomic(f,value)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--directory',type=Path,required=True);args=parser.parse_args();repo=os.environ['GITHUB_REPOSITORY'];current=fetch(repo,os.environ['GITHUB_TOKEN']);update(args.directory,repo,current,datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'))
