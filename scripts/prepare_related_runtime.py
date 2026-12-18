"""Adapt pinned upstream requirements for the explicit custom runtime."""
from pathlib import Path
import sys

nabu = Path(sys.argv[1]) / "pyproject.toml"
text = nabu.read_text()
if not all(pin in text for pin in ('acme==5.7.0', 'snitun==0.47.0', 'version = "0.0.0"')):
    raise SystemExit("Expected hass-nabucasa 2.10.0")
nabu.write_text(text.replace("acme==5.7.0", "acme==5.12.1").replace(
    "snitun==0.47.0", "snitun==0.48.0").replace(
    'version = "0.0.0"', 'version = "2.10.0+omni.1"'))
botocore = Path(sys.argv[2])
setup = botocore / "setup.py"
text = setup.read_text()
if "python-dateutil>=2.1,<5" not in text:
    raise SystemExit("Expected botocore 1.45.3")
setup.write_text(text.replace("python-dateutil>=2.1,<5", "python-dateutil>=4,<5"))
version = botocore / "botocore/__init__.py"
version.write_text(version.read_text().replace(
    "__version__ = '1.45.3'", "__version__ = '1.45.3+omni.1'"))
