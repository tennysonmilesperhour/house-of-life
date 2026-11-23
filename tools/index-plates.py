"""Cache the locally available text layer; plates with no text remain visual sources."""
from pathlib import Path
import subprocess
import shutil
ROOT=Path(__file__).resolve().parents[1]
cache=ROOT/'.cache/pages';cache.mkdir(exist_ok=True,parents=True)
for p in (ROOT/'library/plates').glob('*.pdf'):
    out=cache/(p.stem+'.jsonl')
    if out.exists() and out.stat().st_mtime>=p.stat().st_mtime:continue
    if not shutil.which('swift'):break
    tmp=out.with_suffix('.part')
    with tmp.open('w') as f:subprocess.run(['swift',str(ROOT/'tools/extract-pages.swift'),str(p)],stdout=f,check=True)
    tmp.replace(out)
