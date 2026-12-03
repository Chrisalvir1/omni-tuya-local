# Actualización de dependencias · 3 de diciembre de 2026

Base de GitHub main 750662e3fe59b2f95642366428a921e3dda02d09, versión 1.12.7. Candidata 1.12.8 en rama codex/dependencies-december. Entornos aislados con Python 3.14.10 en macOS.

| Paquete | Objetivo |
| --- | --- |
| tinytuya | 1.21.2 |
| requests | 2.34.2 |
| colorama | 0.4.6 |
| cryptography independiente | 51.0.0 |
| cryptography con Core 2026.12.0 | 50.0.2 |
| Ruff | 0.17.6 |
| pytest / pytest-asyncio / pytest-timeout | 9.2.0 / 1.5.0 / 2.4.0 |
| pip-audit | 2.10.1 |

TinyTuya 1.21.2 corrige los formatos de brillo y color de BulbDevice al seleccionar manualmente el tipo. Omni utiliza Device y su mapeo de DPS, de modo que el alcance funcional de ese arreglo depende de la API utilizada.

El manifiesto admite cryptography >=50.0.2,<=51.0.0. La resolución independiente instala 51.0.0. Core 2026.12.0 declara exactamente 50.0.2 en sus propios requisitos. pip rechaza instalar ambos pines juntos. Adaptar el código de Omni no modifica la declaración de dependencias de Core. La candidata conserva la resolución coherente dentro de HA y comprueba la versión nueva en su entorno independiente.

Se migran las propiedades de clima a native_* cuando la API existe y se mantienen los nombres antiguos en Core anterior a 2026.11.

CI instala los manifiestos reales de camera, stream, ffmpeg y homekit bajo las restricciones de cada Core. Eso permite que Home Assistant actualice sus paquetes compartidos como un conjunto. La suite independiente comprueba las versiones nuevas de la integración.

Validación completada
- 125 pruebas unitarias con TinyTuya 1.21.2 y cryptography 51.0.0.
- 19 pruebas con Core 2026.12.0 real y 19 con Core mínimo 2026.7.1.
- 125 pruebas unitarias adicionales dentro del entorno Core actual.
- pip check aprobado en los entornos independiente y Core actual.
- La prueba del registro de dispositivos ahora comprueba la API disponible en cada Core.
- Auditoría pip-audit del entorno independiente sin vulnerabilidades conocidas.
- Ruff y compilación aprobados.

La candidata está en código local. La instalación HA, las sesiones LAN de los equipos físicos, la reproducción en Casa y la voz audible requieren validación en la instalación.

Fuentes
- https://github.com/Chrisalvir1/omni-tuya-local/commit/750662e3fe59b2f95642366428a921e3dda02d09
- https://github.com/jasonacox/tinytuya/releases/tag/v1.21.2
- https://pypi.org/project/cryptography/51.0.0/
- https://github.com/home-assistant/core/blob/2026.12.0/pyproject.toml
- https://github.com/home-assistant/core/blob/2026.12.0/homeassistant/package_constraints.txt
