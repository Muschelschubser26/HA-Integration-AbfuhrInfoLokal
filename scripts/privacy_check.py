"""Conservative release preflight for URLs in packaged examples and documents.

Only synthetic hosts and public project infrastructure are accepted. This does
not replace review of screenshots, arbitrary identifiers or remote Git history.
"""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, BadZipFile
import re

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
        with fitz.open(stream=data,filetype='pdf') as pdf:data='\n'.join(page.get_text() for page in pdf).encode()
    elif suffix not in TEXT:return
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
