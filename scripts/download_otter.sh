#!/usr/bin/env bash
# Otter weights (MIT, ~61 MB, safetensors) -> models/otter/
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p models/otter
curl -fL --retry 3 -o models/otter/model.safetensors.part \
  https://huggingface.co/peargentlabs/otter-chess/resolve/main/model.safetensors
mv models/otter/model.safetensors.part models/otter/model.safetensors
shasum -a 256 models/otter/model.safetensors
