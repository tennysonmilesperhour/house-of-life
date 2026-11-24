"""Restore the unmodified edition PDFs omitted from ordinary Git history."""
import csv
import hashlib
import subprocess
import tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
with (ROOT/'catalogues/library-manifest.csv').open() as f:
    for r in csv.DictReader(f):
        if not r['Local file'].startswith(('library/plates/', 'library/scans/', 'library/corpus/')):continue
        p=ROOT/r['Local file']
        if p.exists():continue
        p.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:tmp=Path(f.name)
        try:
            subprocess.run(['curl','--fail','--location','--retry','2','--output',str(tmp),r['Source URL']],check=True)
            h=hashlib.sha256()
            with tmp.open('rb') as f:
                for block in iter(lambda:f.read(2**20),b''):h.update(block)
            if h.hexdigest()!=r['SHA256']:raise SystemExit('Publisher file differs from the recorded edition: '+str(p))
            tmp.replace(p)
        finally:tmp.unlink(missing_ok=True)
