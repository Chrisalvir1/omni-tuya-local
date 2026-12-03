#!/usr/bin/env bash
set -euo pipefail
aws_test_stage=$(mktemp -d)
trap 'rm -rf "$aws_test_stage"' EXIT
curl -fsSL https://codeload.github.com/aio-libs/aiobotocore/tar.gz/refs/tags/3.10.0 | tar -xz --strip-components=1 -C "$aws_test_stage"
# Run the unchanged unit assertions against the installed wheel, not the source.
# This subset needs no Moto service. Presigning gets a deliberately closed URL.
python - "$aws_test_stage" <<'PY'
from pathlib import Path
import sys
root = Path(sys.argv[1])
path = root / 'tests/conftest.py'
content = path.read_text().replace("pytest_plugins = ['tests.mock_server']", "")
content += "\n@pytest.fixture\ndef moto_server():\n    return 'http://127.0.0.1:9'\n"
path.write_text(content)
(root / 'aws-tests.ini').write_text('[pytest]\nasyncio_mode = auto\nasyncio_default_fixture_loop_scope = function\n')
PY
# The old retry subtree asserts the removed opt-in flag. The current behavior
# (429, async long polling, seeding) is covered by tests_core/test_aws_runtime.py.
python -m pytest -q -c "$aws_test_stage/aws-tests.ini" --import-mode=importlib \
  "$aws_test_stage/tests/botocore_tests/unit" \
  --ignore="$aws_test_stage/tests/botocore_tests/unit/retries"
