"""Fail closed on stale evidence or missing local/user approval.

Remote HACS/hassfest and regression jobs are required by the release workflow's
needs: quality dependency. They cannot be certified in an offline approval.
Manual HTTP/UI publication must wait for the corresponding green GitHub run.
"""
import argparse,xml.etree.ElementTree as ET
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from build import ROOT,metadata,doc_json,allowed,FILES,DIRS

REQUIRED=('reference_backend','reference_cards','full_regression','historical_direct_upgrades',
          'privacy_review','package_validation','documentation_validation','workflow_validation')
REAL_CHECKS=('real_ha_install_update_reload_restart_remove','ipad_safari','native_dialogs','real_ha_backup_restore_abort')

def require_all_passed(path):
    root=ET.parse(path).getroot();cases=root.findall('.//testcase')
    if not cases or any(any(c.find(k) is not None for k in ('failure','error','skipped')) for c in cases):
        raise ValueError('Required regression test missing, failed or skipped')
    return len(cases)

def evidence_hash(root=ROOT):
    """Bind approval to the entire release, including public files and workflows.

    Exclude only the self-referential approval record in the documentation archive.
    """
    h=sha256()
    def feed(name,data):
        h.update(name.encode()+b'\0'+sha256(data).digest())
    paths=[*(root/f for f in FILES),*(p for d in DIRS for p in (root/d).rglob('*'))]
    for p in sorted(paths):
        if not allowed(p,root):continue
        rel=p.relative_to(root).as_posix()
        if rel=='Docs/Dokumentation.zip':
            with ZipFile(p) as docs:
                for n in sorted(docs.namelist()):
                    if n!='release_approval.json' and not n.endswith('/'):feed(rel+'!'+n,docs.read(n))
        else:feed(rel,p.read_bytes())
    return h.hexdigest()

def require_approval(root=ROOT):
    approval=doc_json(root,'release_approval.json');_,stage,revision=metadata(root)
    if approval.get('revision')!=revision or approval.get('evidence_sha256')!=evidence_hash(root):
        raise ValueError('No approval for exact implementation, documentation, workflows and test suite')
    checks=approval.get('checks',{});missing=[k for k in REQUIRED if checks.get(k) is not True]
    if approval.get('extended_tests_requested') is True and checks.get('extended_schema_validation') is not True:
        missing.append('extended_schema_validation')
    if stage=='Prod':
        # Explicit user release request is practical acceptance, not proof of
        # any particular separately unobserved hardware test.
        if approval.get('user_requested_prod') is not True:missing.append('explicit_prod_request')
        if not all(checks.get(k) is True for k in REAL_CHECKS) and approval.get('user_practical_acceptance') is not True:
            missing.append('user_practical_acceptance')
    if missing or approval.get('approved') is not True:
        raise ValueError('GitHub release blocked: '+', '.join(missing or ['approval']))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--junit',type=Path);args=p.parse_args()
    if args.junit:print(f'{require_all_passed(args.junit)} tests passed without skips')
    else:require_approval()
