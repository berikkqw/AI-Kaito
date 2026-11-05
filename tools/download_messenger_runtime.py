"""Fetch the pinned native WhatsApp gateway and verify both archive and binary."""
import hashlib
import io
import json
from pathlib import Path
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
record = json.loads((ROOT/'third_party/gowa/provenance.json').read_text(encoding='utf-8-sig'))
version = record['version'].removeprefix('v')
url = f'https://github.com/aldinokemal/go-whatsapp-web-multidevice/releases/download/v{version}/whatsapp_{version}_windows_amd64.zip'
with urllib.request.urlopen(url, timeout=60) as response:
    data = response.read(150 * 1024 * 1024 + 1)
assert len(data) <= 150 * 1024 * 1024
assert hashlib.sha256(data).hexdigest() == record['archive_sha256'].lower(), 'Archive hash mismatch'
with zipfile.ZipFile(io.BytesIO(data)) as archive:
    name = next(n for n in archive.namelist() if Path(n).name == 'windows-amd64.exe')
    assert archive.getinfo(name).file_size < 250 * 1024 * 1024
    binary = archive.read(name)
assert hashlib.sha256(binary).hexdigest() == record['binary_sha256'].lower(), 'Binary hash mismatch'
target = ROOT/'messenger-runtime/gowa.exe'
target.parent.mkdir(parents=True, exist_ok=True)
target.write_bytes(binary)
print('Verified native WhatsApp gateway', record['version'])
