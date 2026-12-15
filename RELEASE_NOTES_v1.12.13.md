# Omni Tuya Local 1.12.13

Corrige el runtime adaptado de Core 2026.12.2 para sustituir orjson por un adaptador local sin extensión nativa vulnerable. Se conserva la compatibilidad de importación mediante meteorjson y se comprueba durante el arranque de las pruebas.

Se mantienen HAP-python 6.0.1, PyAV 19.1.0 y Boto3/Botocore 1.45.0. La instalación HACS sigue usando las dependencias de Core. La audibilidad física en Casa requiere comprobar el puente y la cámara reales.
