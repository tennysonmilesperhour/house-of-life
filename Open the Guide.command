#!/bin/zsh
cd -- "${0:A:h}"
# On the prepared Mac the persistent guide and model live outside cloud storage.
if [[ -f "$HOME/Library/LaunchAgents/local.house-of-life.guide.plist" ]] && python3 - <<'PYTHON'
import json
from pathlib import Path
from urllib.request import urlopen
try:
    with urlopen("http://127.0.0.1:18765/status", timeout=5) as response:
        status = json.load(response)
    installed = Path.home() / "Library/Application Support/House of Life/Guide"
    ready = status.get("app") == "house-of-life" and status.get("root") == str(installed)
except (OSError, ValueError):
    ready = False
raise SystemExit(0 if ready else 1)
PYTHON
then
  exec open 'http://127.0.0.1:18765/'
fi
if [[ ! -r ".runtime/guide.gguf" || ! -x ".runtime/llama-b8180/llama-server" ]]; then
  python3 tools/install-model.py || exit 1
fi
python3 tools/restore-library.py || exit 1
python3 tools/index-plates.py || echo "PDF page indexing is unavailable. The original PDFs are still in the library."
exec python3 app/guide.py --open
