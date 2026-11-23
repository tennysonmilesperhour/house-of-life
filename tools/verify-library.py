"""Verify every recorded source file without network access."""
import csv
import hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
with (ROOT/'catalogues/library-manifest.csv').open() as f:
    count=0
    for row in csv.DictReader(f):
        p=ROOT/row['Local file'];h=hashlib.sha256()
        with p.open('rb') as source:
            for block in iter(lambda:source.read(1<<20),b''):h.update(block)
        if p.stat().st_size!=int(row['Bytes']) or h.hexdigest()!=row['SHA256']:raise SystemExit('Mismatch: '+str(p))
        count+=1
print('Verified',count,'files.')
