"""Generate and validate the frontend labels from the central button catalog."""
from pathlib import Path
import json
import sys
import runpy
base = Path(__file__).resolve().parents[1]/'custom_components/abfuhrinfolokal'
config = json.loads((base/'ui_buttons.json').read_text())
module = base/'www/flow-navigation.mjs'
text = module.read_text()
start = text.index('// BEGIN GENERATED BUTTON LABELS')
end = text.index('// END GENERATED BUTTON LABELS', start)+len('// END GENERATED BUTTON LABELS')
rendered = '// BEGIN GENERATED BUTTON LABELS\nexport const labels = Object.freeze('+json.dumps(config['labels'],ensure_ascii=False,indent=2)+');\nconst primaryKeys = Object.freeze('+json.dumps(config['primary_keys'],ensure_ascii=False,indent=2)+');\n// END GENERATED BUTTON LABELS'
expected=text[:start]+rendered+text[end:]
start = expected.index('// BEGIN GENERATED CONFIRMATIONS')
end = expected.index('// END GENERATED CONFIRMATIONS', start)+len('// END GENERATED CONFIRMATIONS')
policy = runpy.run_path(str(base/'confirmations.py'))['CONFIRMATIONS']
rendered = '// BEGIN GENERATED CONFIRMATIONS\nconst CONFIRMATIONS='+json.dumps(policy,ensure_ascii=False,separators=(',',':'))+';\n// END GENERATED CONFIRMATIONS'
expected=expected[:start]+rendered+expected[end:]
if '--check' in sys.argv:
    if text != expected: raise SystemExit('Button constants out of sync')
else:
    module.write_text(expected)
for lang, labels in config['labels'].items():
    p=base/'translations'/f'{lang}.json';translations=json.loads(p.read_text())
    for scope in ('config','options'):
        for step_id, step in translations[scope]['step'].items():
            if 'submit' not in step: continue
            label=labels[config['primary_keys'][step_id]]
            if '--check' in sys.argv and step['submit'] != label:
                raise SystemExit(f'Submit translation out of sync: {lang}/{scope}/{step_id}')
            step['submit']=label
    if '--check' not in sys.argv:
        p.write_text(json.dumps(translations,ensure_ascii=False,indent=2)+'\n')
        if lang == 'en': (base/'strings.json').write_text(p.read_text())
