import datetime
import gzip
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
first_path = ROOT / 'results/study.json.gz'
first_raw = first_path.read_bytes()
first = json.loads(gzip.decompress(first_raw))
checked = json.loads((ROOT / 'results/validation.json').read_text())
assert checked['passed'] and checked['study_sha256'] == hashlib.sha256(first_raw).hexdigest()
seal = json.loads((ROOT / 'results/freeze.json').read_text())
stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
saved = ROOT / 'analysis' / f'reproduction-{stamp}'
saved.mkdir(exist_ok=False)

with tempfile.TemporaryDirectory(prefix='answer-budget-reproduction-') as directory:
    dest = Path(directory)
    for name in [*seal['files'], 'results/freeze.json']:
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == (seal['files'].get(name) or hashlib.sha256((ROOT / name).read_bytes()).hexdigest())
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
    (dest / 'sources').symlink_to(ROOT / 'sources', target_is_directory=True)
    with (saved / 'execution.stdout').open('w') as stdout, (saved / 'execution.stderr').open('w') as stderr:
        subprocess.run([sys.executable, '-u', 'study.py'], cwd=dest, check=True, stdout=stdout, stderr=stderr)
    fresh_raw = (dest / 'results/study.json.gz').read_bytes()
    fresh = json.loads(gzip.decompress(fresh_raw))
    for result in [first, fresh]:
        result.pop('recorded')
        result.pop('seconds')
    matches = first == fresh
    shutil.copytree(dest / 'results', saved / 'results')
    assert first_path.read_bytes() == first_raw
    report = {'passed': matches, 'queries': len(fresh['cases']), 'comparison_rows': len(fresh['rows']),
              'first_result_preserved': True, 'first_sha256': hashlib.sha256(first_raw).hexdigest(),
              'fresh_sha256': hashlib.sha256(fresh_raw).hexdigest(), 'excluded_fields': ['recorded', 'seconds'],
              'scope': 'Fresh actual execution of all context-packing policies and fixed bootstrap; all scientific records match the independently validated first run. Does not rerun source retrieval, model generation or a GPU pipeline.'}
    (ROOT / 'results/reproduction.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2), flush=True)
    if not matches:
        raise RuntimeError('Scientific differences retained for review')
