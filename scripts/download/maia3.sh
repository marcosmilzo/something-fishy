#!/bin/bash
# Downloads Maia-3 23M: weights (92 MB, Hugging Face) and the authors' code (GitHub, AGPL-3.0). Both stay local, in models/maia3.
#     bash scripts/download/maia3.sh
# Weights are fixed to one revision; the code's commit is printed and written to models/maia3/versions.txt.
set -euo pipefail
cd "$(dirname "$0")/../.."
REV=51a0145a8178046f7de23119160b136672deeb2b
COMMIT=${MAIA3_COMMIT:-}   # set to repeat an earlier download exactly
mkdir -p models/maia3
[ -f models/maia3/maia3-23m.pt ] || { curl -fL --no-progress-meter -o models/maia3/part "https://huggingface.co/UofTCSSLab/Maia3-23M/resolve/$REV/maia3-23m.pt"; mv models/maia3/part models/maia3/maia3-23m.pt; }
[ -d models/maia3/code ] || git clone -q https://github.com/CSSLab/maia3.git models/maia3/code
[ -z "$COMMIT" ] || git -C models/maia3/code checkout -q "$COMMIT"
{ echo "weights UofTCSSLab/Maia3-23M $REV"; shasum -a 256 models/maia3/maia3-23m.pt; echo "code $(git -C models/maia3/code rev-parse HEAD)"; } | tee models/maia3/versions.txt
