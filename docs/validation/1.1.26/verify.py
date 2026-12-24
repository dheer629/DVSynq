"""Read the six UI suite results from an extracted DVSynq 1.1.26 E2E report."""
import json
from pathlib import Path

total = checks = 0
print('DVSynq AI  /  1.1.26\n')
print(f'{"Suite":18} {"Scenarios":>10} {"Checks":>8}')
print('─' * 38)
for folder, label in [('ui','Workspace'), ('dvsynq','Operations'), ('tunnels','SSH forwarding'),
                      ('rag','Document search'), ('npp_ocr','Files and OCR'), ('ai','AI protocol')]:
    root = Path(folder)
    report = json.loads((root / 'ui_results.json').read_text(encoding='utf-8'))
    steps = report['steps']
    if report['page_errors'] or not steps:
        raise ValueError(folder)
    count = 0
    for step in steps:
        if step['status'] != 'PASS' or not step['checks'] or not all(c['ok'] is True for c in step['checks']):
            raise ValueError((folder, step['id']))
        if not (root / 'screenshots' / step['shot']).is_file():
            raise FileNotFoundError(step['shot'])
        count += len(step['checks'])
    print(f'{label:18} {len(steps):10} {count:8}')
    total += len(steps)
    checks += count
print('─' * 38)
print(f'{"Passed":18} {total:10} {checks:8}')
