#!/usr/bin/env bash
set -euo pipefail
runtime_stage=$(mktemp -d)
trap 'rm -rf "$runtime_stage"' EXIT
for name in core nabu botocore aiobotocore; do mkdir "$runtime_stage/$name"; done
curl -fsSL https://codeload.github.com/home-assistant/core/tar.gz/refs/tags/2026.12.2 | tar -xz --strip-components=1 -C "$runtime_stage/core"
curl -fsSL https://codeload.github.com/NabuCasa/hass-nabucasa/tar.gz/refs/tags/2.10.0 | tar -xz --strip-components=1 -C "$runtime_stage/nabu"
curl -fsSL https://codeload.github.com/boto/botocore/tar.gz/refs/tags/1.45.3 | tar -xz --strip-components=1 -C "$runtime_stage/botocore"
curl -fsSL https://codeload.github.com/aio-libs/aiobotocore/tar.gz/refs/tags/3.10.0 | tar -xz --strip-components=1 -C "$runtime_stage/aiobotocore"
python scripts/prepare_aiobotocore_runtime.py "$runtime_stage/aiobotocore"
python scripts/prepare_core_runtime.py "$runtime_stage/core"
python scripts/prepare_related_runtime.py "$runtime_stage/nabu" "$runtime_stage/botocore"
cp -R runtime_shims/orjson "$runtime_stage/orjson-adapter"
python -m pip wheel --no-deps "$runtime_stage/orjson-adapter" "$runtime_stage/core" "$runtime_stage/nabu" "$runtime_stage/botocore" "$runtime_stage/aiobotocore" --wheel-dir "$runtime_stage/wheels"
mkdir -p dist-runtime
find dist-runtime -maxdepth 1 -type f -name '*.whl' -delete
cp "$runtime_stage/wheels/"*.whl dist-runtime/
