"""Conservative release preflight for URLs in packaged examples and documents.

Only synthetic hosts and public project infrastructure are accepted. This does
not replace review of screenshots, arbitrary identifiers or remote Git history.
"""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, BadZipFile
import re
import ipaddress

PUBLIC_HOSTS={'github.com','raw.githubusercontent.com','api.github.com','img.shields.io','buymeacoffee.com','www.w3.org','abfuhrinfolokal.gehtdoch.eu','docs.pytest.org'}
EXAMPLE_HOSTS={'example.org','example.com','example.net','example.local','127.0.0.1','localhost','preview.local','x','raw','user'}
TEXT={'.md','.txt','.py','.js','.mjs','.cjs','.json','.ics','.yml','.yaml','.svg','.html','.csv','.toml','.ini','.xml','.log','.exit'}

def check_bytes(name,data,depth=0):
    suffix=Path(name).suffix.lower()
    if depth>8:raise ValueError('Nested archive too deep')
    if suffix=='.zip':
        try:
            with ZipFile(BytesIO(data)) as archive:
                for member in archive.infolist():
                    if not member.is_dir():check_bytes(name+'!'+member.filename,archive.read(member),depth+1)
        except BadZipFile:
            # Deliberately malformed archives in the regression fixtures.
            if 'Regressionstests.zip!fixtures/' not in name:raise
        return
    if suffix=='.pdf':
        import fitz
        with fitz.open(stream=data,filetype='pdf') as pdf:data=('\n'.join(page.get_text() for page in pdf)+'\n'+'\n'.join(str(v) for v in pdf.metadata.values() if v)).encode()
    elif suffix=='.png':
        # No camera, author, software text, location or other embedded metadata
        # in shipped images. All public raster illustrations are rendered PNGs.
        import struct
        if data.startswith(b'\x89PNG\r\n\x1a\n'):
            offset=8
            while offset+12<=len(data):
                size=struct.unpack_from('>I',data,offset)[0]
                kind=data[offset+4:offset+8]
                if kind in (b'tEXt',b'zTXt',b'iTXt',b'eXIf'):
                    raise ValueError(f'Embedded image metadata in {name}')
                offset+=size+12
                if kind==b'IEND':break
        return
    elif suffix not in TEXT:return
    # Bare private address literals and MACs are not covered by URL checks.
    # Documentation networks and loopback are allowed as synthetic fixtures.
    for raw in re.findall(rb'(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])',data):
        try:a=ipaddress.ip_address(raw.decode())
        except ValueError:continue
        if a.is_loopback or any(a in ipaddress.ip_network(n) for n in ('192.0.2.0/24','198.51.100.0/24','203.0.113.0/24')):continue
        if a.is_private or a.is_link_local:raise ValueError(f'Non-synthetic private address in {name}')
    if re.search(rb'(?i)\b(?:[a-f0-9]{2}:){5}[a-f0-9]{2}\b',data):
        raise ValueError(f'Hardware address in {name}')
    # Public test artifacts may not expose machine identity or raw environment data.
    if 'Tests/' in name or 'Docs/' in name:
        if suffix in {'.xml','.log','.txt'} and re.search(rb'(?i)\bhostname\s*=\s*[\"\'][^\"\']+',data):
            raise ValueError(f'Host identity in {name}')
        if re.search(rb'(?:/home/|/Users/)(?!example(?:/|\b))[A-Za-z0-9_.-]+(?:/|\b)',data):
            raise ValueError(f'User path in {name}')
        for mail in re.findall(rb'[A-Za-z0-9_.+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})',data):
            h=mail.decode().lower()
            if h in EXAMPLE_HOSTS or h.endswith(('.invalid','.example','.example.org','.example.com','.example.net')):continue
            raise ValueError(f'Non-synthetic email address in {name}')
    for host in re.findall(rb'https?://([a-zA-Z0-9._-]+)',data):
        h=host.decode().lower().rstrip('.')
        if h in PUBLIC_HOSTS or h in EXAMPLE_HOSTS or h.endswith(('.invalid','.example','.example.org','.example.com','.example.net')):continue
        raise ValueError(f'Unapproved URL host in {name}')

def check_archive(path):check_bytes(path.name,path.read_bytes())
