# Runtime dependency refresh (2026-12-18)

The changes are staged on top of the urllib3 2.8.1 fix. Ruff and pip were updated first; the Python 3.14 patch update is a separate commit. The integration version is 1.13.0. The HACS dependency pins are unchanged.

| Component | Previous | Candidate |
|---|---|---|
| Python slim | 3.14.10 | 3.14.11 |
| Ruff | 0.17.7 | 0.17.8 |
| pip | 26.3 | 26.3.1 |
| ACME | 5.11.0 | 5.12.1 |
| uv | 0.13.15 | 0.14.0 |
| Boto3 | 1.45.0 | 1.45.3 |
| Botocore | 1.45.0+omni.1 | 1.45.3+omni.1 |
| aiobotocore | 3.10.0+omni.2 | 3.10.0+omni.3 |
| hass-nabucasa | 2.9.1+omni.2 | 2.10.0+omni.1 |
| SniTun | 0.47.0 | 0.48.0 |
| audioop-lts | 0.2.2 | 0.3.1 |
| python-slugify | 9.2.0 | 9.2.1 |
| SQLAlchemy | 2.1.9 | 2.1.10 |
| zeroconf | 0.154.0 | 0.154.1 |

The adapted runtime remains based on Home Assistant Core 2026.12.2. Its constraint overrides are not meant for the official Core image or HACS. Boto3, Botocore and the aiobotocore overlay must move together. The Nabu Casa overlay adapts the ACME and SniTun pins explicitly. The orjson compatibility adapter remains unchanged.

Before merging or releasing, require the validation workflow to pass on the final commit. Verify `pip check`, installed version checks, compatibility tests with real Core, the upstream AWS subset, and Docker configuration checks on AMD64 and ARM64. CI does not exercise physical accessories or live cloud credentials.
