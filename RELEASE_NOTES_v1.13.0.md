# Omni Tuya Local v1.13.0

Actualización de seguridad y mantenimiento del runtime adaptado para Home Assistant Core 2026.12.2.

- **Seguridad:** fija `urllib3==2.8.1` en el runtime adaptado. Se conserva el adaptador JSON existente.
- **Entorno:** Python 3.14.11 Slim y pip 26.3.1 en la imagen de validación; Ruff 0.17.8 en CI.
- **Dependencias:** actualiza ACME, uv, Boto3/Botocore, hass-nabucasa, SniTun, SQLAlchemy, zeroconf, audioop-lts y python-slugify. Se alinean las variantes adaptadas de aiobotocore y Home Assistant Core.
- **HACS:** conserva TinyTuya 1.22.0, Colorama 0.4.6 y el mínimo Home Assistant 2026.7.1. Los cambios del runtime adaptado no reemplazan las dependencias del Core oficial.

Consulta la [tabla completa de versiones](https://github.com/Chrisalvir1/omni-tuya-local/blob/v1.13.0/docs/RUNTIME_DEPENDENCIES_2026-12-18.md) y el [PR #11](https://github.com/Chrisalvir1/omni-tuya-local/pull/11).
