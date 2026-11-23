"""Install the pinned Apple Silicon local inference runtime; no account required."""
import hashlib
import os
import platform
import subprocess
import tarfile
import tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
rt=ROOT/'.runtime'
URL='https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/a06e946bb6b655725eafa393f4a9745d460374c9/Qwen3-4B-Instruct-2507-Q4_K_M.gguf?download=true'
BIN='https://github.com/ggml-org/llama.cpp/releases/download/b8180/llama-b8180-bin-macos-arm64.tar.gz'
def download(url,p,expected):
    if p.exists():
        if checksum(p)==expected:return
        raise SystemExit('Existing file differs from the pinned checksum: '+str(p))
    with tempfile.NamedTemporaryFile(dir=rt,delete=False) as f:tmp=Path(f.name)
    try:
        subprocess.run(['curl','--fail','--location','--retry','2','--output',str(tmp),url],check=True)
        if checksum(tmp)!=expected:raise SystemExit('Download checksum mismatch.')
        tmp.replace(p)
    finally:tmp.unlink(missing_ok=True)
def checksum(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(2**20),b''):h.update(block)
    return h.hexdigest()
if __name__=='__main__':
    if platform.system()!='Darwin' or platform.machine()!='arm64':raise SystemExit('For other platforms, set GUIDE_RUNNER and GUIDE_MODEL as described in README.md.')
    rt.mkdir(exist_ok=True)
    print('Preparing the local Qwen3 model (2.50 GB) and llama.cpp for Apple Silicon.',flush=True)
    download(URL,rt/'guide.gguf','3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597')
    if not (rt/'llama-b8180/llama-server').is_file():
        download(BIN,rt/'runtime.tar.gz','3ffaaddfb62e6f45d4275106adc80e4806d07d4fc790e1784eec3b51e988213e')
        # Only extract the authenticated upstream release archive.
        subprocess.run(['tar','-xzf',str(rt/'runtime.tar.gz'),'-C',str(rt)],check=True)
        (rt/'runtime.tar.gz').unlink()
