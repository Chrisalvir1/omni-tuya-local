# Omni Tuya Local 1.12.10

Los dispositivos que responden rápido actualizan su estado sin esperar al resto del sondeo. La detección de protocolo tiene un límite por ronda y el descubrimiento solicita anuncios Tuya 3.5. La recuperación de vídeo en Home Assistant reintenta desde los 5 segundos.

HACS requiere Home Assistant 2026.7.1 o posterior y usa requests y cryptography de Core. Los paquetes adjuntos del runtime Core 2026.12.0+omni.6 son opcionales y conservan cryptography 51.0.0.

Se verificaron localmente 127 pruebas unitarias y contratos con Core 2026.7.1 y 2026.12.0. Las mediciones físicas de latencia, audio bidireccional HAP y HKSV siguen pendientes.

La validación Docker comprueba Omni después de ejecutar el arranque con el volumen persistente.
