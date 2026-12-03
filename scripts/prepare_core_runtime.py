"""Prepare the explicitly versioned Core runtime used by the latest dependency job."""
from pathlib import Path
import sys

root = Path(sys.argv[1])
project = root / "pyproject.toml"
source = project.read_text()
if 'version = "2026.12.0"' not in source:
    raise SystemExit("Expected the unmodified Home Assistant 2026.12.0 source")
replacements = {
    "cryptography==50.0.2": "cryptography==51.0.0",
    "pyopenssl==26.4.0": "pyopenssl==26.5.1",
    "numpy==2.3.2": "numpy==2.5.5",
    "PyTurboJPEG==1.8.3": "PyTurboJPEG==2.6.1",
}
files = [
    project, root / "requirements.txt", root / "requirements_all.txt",
    root / "homeassistant/package_constraints.txt",
    root / "homeassistant/components/camera/manifest.json",
    root / "homeassistant/components/stream/manifest.json",
]
for path in files:
    content = path.read_text()
    for old, new in replacements.items():
        content = content.replace(old, new)
    if path == project:
        content = content.replace('version = "2026.12.0"', 'version = "2026.12.0+omni.1"', 1)
    path.write_text(content)
