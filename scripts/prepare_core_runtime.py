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
    "audioop-lts==0.2.2": "audioop-lts==0.3.1",
    "python-slugify==9.2.0": "python-slugify==9.2.1",
    "SQLAlchemy==2.1.9": "SQLAlchemy==2.1.10",
    "zeroconf==0.154.0": "zeroconf==0.154.1",
    "snitun==0.47.0": "snitun==0.48.0",
    "cryptography==50.0.2": "cryptography==51.0.1",
    "pyopenssl==26.4.0": "pyopenssl==26.5.1",
    "av==19.0.2": "av==19.1.0",
    "numpy==2.3.2": "numpy==2.5.5",
    "PyTurboJPEG==1.8.3": "PyTurboJPEG==2.6.1",
    "acme==5.7.0": "acme==5.12.1",
    "astral==2.2": "astral==3.2",
    "bcrypt==5.0.0": "bcrypt==5.1.0",
    "cronsim==2.8": "cronsim==2.9",
    "httpx2==2.14.0": "httpx2==2.18.1",
    "httpcore2==2.14.0": "httpcore2==2.18.1",
    "python-dateutil==2.9.0.post0": "python-dateutil==4.0.0",
    "PyYAML==6.0.3": "PyYAML==6.0.5",
    "truststore==0.10.4": "truststore==0.10.5",
    "uv==0.13.8": "uv==0.14.0",
    "pyotp==2.10.0": "pyotp==2.12.5",
    "hass-nabucasa==2.9.1": "hass-nabucasa==2.10.0+omni.1",
    "boto3==1.43.117": "boto3==1.45.3",
    "aiobotocore==3.10.0": "aiobotocore==3.10.0+omni.3",
    "botocore==1.43.117": "botocore==1.45.3+omni.1",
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
    # HAP-python and webrtc-models still require the orjson distribution.
    # Resolve it to our local, pure-Python meteorjson adapter.
    if path == project:
        if '  "orjson==3.13.0",\n' not in content:
            raise SystemExit("Expected the Core 2026.12.2 orjson requirement")
    content = re.sub(r"(?<![A-Za-z0-9_-])orjson==3\.13\.0(?![A-Za-z0-9.+-])", "orjson==3.13.0+omni.1", content)
    if path == project:
        content = content.replace('version = "2026.12.2"', 'version = "2026.12.2+omni.4"', 1)
    path.write_text(content)
