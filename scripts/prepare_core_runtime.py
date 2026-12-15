"""Prepare the explicitly versioned Core runtime used by the latest dependency job."""
from pathlib import Path
import sys
import re

root = Path(sys.argv[1])
project = root / "pyproject.toml"
source = project.read_text()
if 'version = "2026.12.2"' not in source:
    raise SystemExit("Expected the unmodified Home Assistant 2026.12.2 source")
replacements = {
    "cryptography==50.0.2": "cryptography==51.0.1",
    "pyopenssl==26.4.0": "pyopenssl==26.5.1",
    "av==19.0.2": "av==19.1.0",
    "numpy==2.3.2": "numpy==2.5.5",
    "PyTurboJPEG==1.8.3": "PyTurboJPEG==2.6.1",
    "acme==5.7.0": "acme==5.11.0",
    "astral==2.2": "astral==3.2",
    "bcrypt==5.0.0": "bcrypt==5.1.0",
    "cronsim==2.8": "cronsim==2.9",
    "httpx2==2.14.0": "httpx2==2.18.1",
    "httpcore2==2.14.0": "httpcore2==2.18.1",
    "python-dateutil==2.9.0.post0": "python-dateutil==4.0.0",
    "PyYAML==6.0.3": "PyYAML==6.0.5",
    "truststore==0.10.4": "truststore==0.10.5",
    "uv==0.13.8": "uv==0.13.15",
    "pyotp==2.10.0": "pyotp==2.12.5",
    "hass-nabucasa==2.9.1": "hass-nabucasa==2.9.1+omni.2",
    "boto3==1.43.117": "boto3==1.45.0",
    "aiobotocore==3.10.0": "aiobotocore==3.10.0+omni.2",
    "botocore==1.43.117": "botocore==1.45.0+omni.1",
}
files = [
    project, root / "requirements.txt", root / "requirements_all.txt",
    root / "homeassistant/package_constraints.txt",
    *sorted((root / "homeassistant/components").glob("*/manifest.json")),
    root / "homeassistant/auth/mfa_modules/totp.py",
    root / "homeassistant/auth/mfa_modules/notify.py",
]
for path in files:
    content = path.read_text()
    for old, new in replacements.items():
        content = re.sub(re.escape(old) + r"(?![0-9A-Za-z.+-])", new, content)
    if path == project:
        content = content.replace('version = "2026.12.2"', 'version = "2026.12.2+omni.2"', 1)
    path.write_text(content)
