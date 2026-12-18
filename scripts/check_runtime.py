"""Smoke-test the public library entry points changed by the runtime update."""
import asyncio
from datetime import date, datetime, timezone
from importlib.metadata import version

import astral
from astral.sun import sun
import bcrypt
from cronsim import CronSim
from dateutil.parser import isoparse
import httpx2
import truststore
import yaml
import pyotp

totp = pyotp.TOTP(pyotp.random_base32())
assert totp.verify(totp.now())
assert not totp.verify("not-a-code")
password = b"omni-runtime-check"
assert bcrypt.checkpw(password, bcrypt.hashpw(password, bcrypt.gensalt(rounds=4)))
assert isoparse("2026-12-03T12:00:00Z").utcoffset().total_seconds() == 0
assert yaml.safe_load("enabled: true") == {"enabled": True}
assert next(CronSim("* * * * *", datetime(2026, 12, 3, tzinfo=timezone.utc))).minute == 1
assert sun(astral.Observer(9.93, -84.08), date=date(2026, 12, 3))["sunrise"].tzinfo
assert httpx2.Request("GET", "https://example.invalid").method == "GET"
assert truststore.SSLContext
import acme.client
import hass_nabucasa
import botocore.session
import aiobotocore.session
assert asyncio.run(aiobotocore.session.get_session().get_service_model("sts")).service_name == "sts"
assert acme.client.ClientV2
assert hass_nabucasa.Cloud
assert botocore.session.get_session().get_service_model("sts").service_name == "sts"
for package in ("homeassistant", "hass-nabucasa", "botocore", "aiobotocore", "cryptography",
                "pyopenssl", "python-dateutil", "astral", "acme", "httpx2"):
    print(package, version(package))

# Core's compatibility redirect must resolve to the patched implementation.
import meteorjson
import orjson

assert orjson is meteorjson
assert orjson.loads(orjson.dumps({"value": [1, True]})) == {"value": [1, True]}
from importlib.metadata import distribution

adapter = distribution("orjson")
assert adapter.version == "3.13.0+omni.1"
assert not any(str(path).endswith((".so", ".pyd", ".dylib")) for path in adapter.files or ())

# Guard the resolved versions, not only the source pins.
for package, expected in {
    "homeassistant": "2026.12.2+omni.4",
    "urllib3": "2.8.1",
    "acme": "5.12.1",
    "uv": "0.14.0",
    "hass-nabucasa": "2.10.0+omni.1",
    "snitun": "0.48.0",
    "boto3": "1.45.3",
    "botocore": "1.45.3+omni.1",
    "aiobotocore": "3.10.0+omni.3",
    "audioop-lts": "0.3.1",
    "python-slugify": "9.2.1",
    "SQLAlchemy": "2.1.10",
    "zeroconf": "0.154.1",
}.items():
    installed = version(package)
    assert installed == expected, f"{package}: expected {expected}, got {installed}"
    print(package, installed)

import audioop
from slugify import slugify
from sqlalchemy import create_engine, text
from zeroconf import DNSQuestion

assert audioop.rms(bytes(4), 2) == 0
assert slugify("Cámara Jardín") == "camara-jardin"
with create_engine("sqlite://").connect() as connection:
    assert connection.execute(text("SELECT 1")).scalar_one() == 1
assert DNSQuestion("_hap._tcp.local.", 12, 1).name == "_hap._tcp.local."
