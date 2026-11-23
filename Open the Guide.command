#!/bin/zsh
cd -- "${0:A:h}"
if [[ ! -r ".runtime/guide.gguf" || ! -x ".runtime/llama-b8180/llama-server" ]]; then
  python3 tools/install-model.py || exit 1
fi
python3 tools/restore-library.py || exit 1
python3 tools/index-plates.py || echo "PDF page indexing is unavailable. The original PDFs are still in the library."
exec python3 app/guide.py --open
