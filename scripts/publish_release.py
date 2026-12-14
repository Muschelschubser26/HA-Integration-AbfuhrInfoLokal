"""Create new release, or accept an identical existing release; never replace assets."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.parse import quote
from build import metadata, ROOT

def existing(repo,tag,token):
    request=Request(f'https://api.github.com/repos/{repo}/releases/tags/{quote(tag,safe="")}',headers={'Authorization':f'Bearer {token}','Accept':'application/vnd.github+json','User-Agent':'AbfuhrInfoLokal-release'})
    try:
        with urlopen(request,timeout=30) as response: return json.load(response)
    except HTTPError as exc:
        if exc.code==404: return None
        raise

def main(tag):
    from release_gate import require_approval
    require_approval()
    expected,stage,revision=metadata()
    if tag!=expected: raise ValueError('Tag mismatch')
    repo=os.environ['GITHUB_REPOSITORY']; token=os.environ['GH_TOKEN']
    files=[ROOT/'build/HA-Integration-AbfuhrInfoLokal.zip',ROOT/f'build/Integration-AbfuhrInfoLokal-{revision}.zip']
    if not all(p.is_file() for p in files): raise ValueError('Missing release assets')
    r=existing(repo,tag,token)
    if r is not None:
        if r['draft'] or r['prerelease']!=(stage=='Beta') or {a['name'] for a in r['assets']}!={p.name for p in files}: raise RuntimeError('Conflicting existing release')
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(['gh','release','download',tag,'--dir',d,'--pattern','*.zip'],check=True)
            if any(p.read_bytes()!=(Path(d)/p.name).read_bytes() for p in files): raise RuntimeError('Existing release differs; never overwrite')
        return
    subprocess.run(['gh','release','create',tag,*map(str,files),'--verify-tag','--title',f'AbfuhrInfoLokal {revision}','--notes-file',str(ROOT/'RELEASE_NOTES.md'),*(['--prerelease','--latest=false'] if stage=='Beta' else ['--latest'])],check=True)
if __name__=='__main__': main(sys.argv[1])
