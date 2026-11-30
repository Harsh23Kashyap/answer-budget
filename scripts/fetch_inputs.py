import hashlib
import json
import struct
import urllib.request
import zipfile
from pathlib import Path
from remote_zip import RemoteZip

ROOT = Path(__file__).resolve().parents[1]


def fetch():
    target_dir = ROOT / 'sources'
    target_dir.mkdir(exist_ok=True)
    manifest = json.loads((ROOT / 'data/input-manifest.json').read_text())
    for asset in manifest['files']:
        target = target_dir / f"qampari_bm25_{asset['split']}.jsonl.gz"
        if target.exists():
            assert hashlib.sha256(target.read_bytes()).hexdigest() == asset['sha256']
            continue
        outer = RemoteZip()
        with zipfile.ZipFile(outer) as archive:
            member = archive.getinfo(asset['nested_member'])
        assert member.compress_type == zipfile.ZIP_STORED
        outer.seek(member.header_offset)
        header = outer.read(30)
        assert header[:4] == b'PK\x03\x04'
        name_size, extra_size = struct.unpack('<HH', header[26:30])
        start = member.header_offset + 30 + name_size + extra_size
        reader = RemoteZip(limit=55_000_000, start=start, length=member.file_size)
        with zipfile.ZipFile(reader) as archive:
            item = archive.getinfo(asset['file'])
            assert item.file_size == asset['bytes'] and item.CRC == asset['zip_crc32_verified']
            raw = archive.read(item)
        assert hashlib.sha256(raw).hexdigest() == asset['sha256']
        target.write_bytes(raw)
        print('Fetched checked', asset['split'], len(raw), flush=True)
    source = json.loads((ROOT / 'data/native-source.json').read_text())
    target = target_dir / 'RVR/inference/multi_round.py'
    if not target.exists():
        raw = urllib.request.urlopen(source['url'], timeout=45).read(150000)
        assert hashlib.sha256(raw).hexdigest() == source['sha256']
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    assert hashlib.sha256(target.read_bytes()).hexdigest() == source['sha256']
    print('Pinned inputs and private selected-native source verified; no evaluation executed')


if __name__ == '__main__':
    fetch()
