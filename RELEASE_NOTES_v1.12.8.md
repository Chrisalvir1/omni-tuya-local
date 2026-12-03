# Omni Tuya Local 1.12.8

Actualiza TinyTuya a 1.21.2, requests a 2.34.2 y colorama a 0.4.6. La suite independiente usa cryptography 51.0.0. Core 2026.12.0 exige cryptography 50.0.2 y el manifiesto permite esa resolución compatible.

Climatización usa la API native_* cuando está disponible. CI cubre el mínimo declarado y Core actual, instala dependencias de los manifiestos de Core y ejecuta pip check.

La validación automatizada y las limitaciones de despliegue constan en docs/DEPENDENCIAS_2026-12-03.md.
