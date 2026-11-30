"""Verify the registered inputs and the identity of retained first results."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
seal=json.loads((ROOT/'results/freeze.json').read_text())
for name,expected in seal['files'].items():
    assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==expected,name
raw=(ROOT/'results/study.json.gz').read_bytes()
assert hashlib.sha256(raw).hexdigest()==json.loads((ROOT/'results/validation.json').read_text())['study_sha256']
reproduction=json.loads((ROOT/'results/reproduction.json').read_text())
assert reproduction['passed'] and reproduction['first_sha256']==hashlib.sha256(raw).hexdigest()
print(f"All {len(seal['files'])} registered inputs and first-result identity preserved")
