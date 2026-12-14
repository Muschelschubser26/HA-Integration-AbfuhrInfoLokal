"""Fail closed: no GitHub release while any mandatory evidence is missing.
Internal test builds intentionally do not call this gate.
"""
import argparse,json,xml.etree.ElementTree as ET
from pathlib import Path
from hashlib import sha256
from build import ROOT,metadata,manual_fingerprint,doc_json

REQUIRED=('reference_backend','reference_cards','full_regression','historical_direct_upgrades','real_ha_install_update_reload_restart_remove','ipad_safari','native_dialogs','privacy_review','hacs_hassfest','real_schema_validation','real_ha_backup_restore_abort')
DEFERRABLE=frozenset(('historical_direct_upgrades','real_ha_install_update_reload_restart_remove','ipad_safari','native_dialogs','real_ha_backup_restore_abort'))

def require_all_passed(path):
    root=ET.parse(path).getroot();cases=root.findall('.//testcase')
    if not cases or any(any(c.find(k) is not None for k in ('failure','error','skipped')) for c in cases):raise ValueError('Required regression test missing, failed or skipped')
    return len(cases)

def evidence_hash(root=ROOT):
    h=sha256(manual_fingerprint(root).encode());h.update((root/'Tests/Regressionstests.zip').read_bytes());return h.hexdigest()

def require_approval(root=ROOT):
    approval=doc_json(root,'release_approval.json');revision=metadata(root)[2]
    if approval.get('revision')!=revision or approval.get('evidence_sha256')!=evidence_hash(root):raise ValueError('No approval for exact implementation and test suite')
    checks=approval.get('checks',{})
    deferred=approval.get('deferred',{})
    if not isinstance(deferred,dict) or any(k not in DEFERRABLE or checks.get(k) is not False or not isinstance(v,str) or not v.strip() for k,v in deferred.items()):raise ValueError('Invalid deferral')
    if deferred and approval.get('deferrals_authorized') is not True:raise ValueError('Deferrals not authorized')
    missing=[k for k in REQUIRED if checks.get(k) is not True and k not in deferred]
    if missing or approval.get('approved') is not True:raise ValueError('GitHub release blocked: '+', '.join(missing or ['approval']))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--junit',type=Path);args=p.parse_args()
    if args.junit:print(f'{require_all_passed(args.junit)} tests passed without skips')
    else:require_approval()
