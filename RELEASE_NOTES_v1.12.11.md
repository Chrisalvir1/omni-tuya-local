# Omni Tuya Local v1.12.11

- Adds `colorlog==6.12.0` to `requirements-runtime.txt` so `python -m homeassistant --script check_config` inside the `omni-runtime` Docker container succeeds without runtime package installation.
- Keeps all integration features, local TCP/UDP control, and adapted Core 2026.12.0+omni.6 runtime dependencies unchanged from v1.12.10.
