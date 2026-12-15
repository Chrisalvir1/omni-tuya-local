"""Adapt pinned upstream requirements for the explicit custom runtime."""
from pathlib import Path
import sys

nabu = Path(sys.argv[1]) / "pyproject.toml"
text = nabu.read_text()
if 'acme==5.7.0' not in text:
    raise SystemExit("Expected hass-nabucasa 2.9.1")
nabu.write_text(text.replace("acme==5.7.0", "acme==5.11.0").replace(
    'version = "0.0.0"', 'version = "2.9.1+omni.2"'))
botocore = Path(sys.argv[2])
setup = botocore / "setup.py"
text = setup.read_text()
if "python-dateutil>=2.1,<5" not in text:
    raise SystemExit("Expected botocore 1.45.0")
setup.write_text(text.replace("python-dateutil>=2.1,<5", "python-dateutil>=4,<5"))
version = botocore / "botocore/__init__.py"
version.write_text(version.read_text().replace(
    "__version__ = '1.45.0'", "__version__ = '1.45.0+omni.1'"))
