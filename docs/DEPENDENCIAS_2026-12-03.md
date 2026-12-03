# Actualización de dependencias · 3 de diciembre de 2026

Base de GitHub main 750662e3fe59b2f95642366428a921e3dda02d09, versión 1.12.7. Candidata 1.12.8 en rama codex/dependencies-december. Entornos aislados con Python 3.14.10 en macOS.

| Paquete | Objetivo |
| --- | --- |
| tinytuya | 1.21.2 |
| requests | 2.34.2 |
| colorama | 0.4.6 |
| cryptography independiente | 51.0.0 |
| cryptography con Core adaptado | 51.0.0 |
| pyOpenSSL | 26.5.1 |
| numpy / av / PyTurboJPEG | 2.5.5 / 19.0.2 / 2.6.1 |
| Ruff | 0.17.6 |
| pytest / pytest-asyncio / pytest-timeout | 9.2.0 / 1.5.0 / 2.4.0 |
| pip-audit | 2.10.1 |

TinyTuya 1.21.2 corrige los formatos de brillo y color de BulbDevice al seleccionar manualmente el tipo. Omni utiliza Device y su mapeo de DPS, de modo que el alcance funcional de ese arreglo depende de la API utilizada.

El manifiesto exige cryptography 51.0.0. Para resolver el requisito se compiló Core desde la etiqueta oficial 2026.12.0, con identificador 2026.12.0+omni.1. El script scripts/prepare_core_runtime.py actualiza los requisitos de proyecto, archivos generados y manifiestos de cámaras y stream. Cambia cryptography a 51.0.0, pyOpenSSL a 26.5.1, NumPy a 2.5.5 y PyTurboJPEG a 2.6.1.

pyOpenSSL 26.5.1 declara cryptography>=49,<52 y permite la combinación nueva. El runtime original de HA declara otros pines. Esta candidata requiere el runtime construido y su CI reproduce esa compilación.

Se migran las propiedades de clima a native_* cuando la API existe y se mantienen los nombres antiguos en Core anterior a 2026.11.

CI construye el runtime adaptado e instala las dependencias actuales de cámara, stream, ffmpeg y HomeKit. pip check verifica la resolución completa.

Validación completada
- 125 pruebas unitarias con TinyTuya 1.21.2 y cryptography 51.0.0.
- 19 pruebas con Core 2026.12.0+omni.1 y cryptography 51.0.0. La validación anterior del mínimo usaba otro perfil de dependencias.
- 125 pruebas unitarias dentro del entorno Core adaptado.
- 434 pruebas oficiales de pyOpenSSL aprobadas, 1 omitida por ser específica de Linux. La primera ejecución detectó que macOS carecía de ruta CA por defecto. Se configuró SSL_CERT_FILE al almacén certifi y se repitió la suite con validación de certificados activa.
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


Artefacto local construido
- dist-runtime/homeassistant-2026.12.0+omni.1-py3-none-any.whl
- SHA-256 22012f417181e872984ec867af81b16f51e1898fae6df3c140fa44629de562e6

El wheel instala el paquete Python. Home Assistant OS ejecuta Core dentro de una imagen de contenedor. Esta máquina carece de Docker, por lo que el contenedor de producción y su instalación en HA OS siguen pendientes. La prueba local no certifica todo Core, las otras integraciones de la instalación, LAN físico, Apple Casa ni audio audible. Se observaron avisos DSA de ACME y avisos de deprecación del servidor HTTP.
