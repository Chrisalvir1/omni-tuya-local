# Auditoría de seguimiento — 3 de diciembre de 2026

Alcance: candidata local 1.12.8, código de comunicaciones, contenedor y compatibilidad de dependencias. No incluye instalación ni nueva prueba física. Los resultados anteriores de 125 pruebas unitarias y 26 contratos no se han vuelto a ejecutar en esta revisión; no prueban los escenarios siguientes.

Estado posterior: correcciones locales y límites de verificación en [REPARACION_SEGUIMIENTO_2026-12-03.md](REPARACION_SEGUIMIENTO_2026-12-03.md). Lo siguiente conserva los hallazgos previos a la reparación.

## Errores y riesgos detectados

1. **Alta — incompatibilidad AWS confirmada.** La candidata instala botocore 1.44.18+omni.1. Los metadatos oficiales de aiobotocore 3.10.0 requieren >=1.43.115,<1.43.118. No pueden resolverse juntos. `pip check` del entorno actual pasa porque aiobotocore no está instalado. Antes de distribuir Core completo hay que adaptar y probar el conjunto AWS, sin alterar metadatos para ocultar el conflicto.
2. **Alta — integración oculta por el volumen Docker.** Dockerfile.runtime:9 copia Omni dentro de /config. El montaje habitual del directorio de configuración oculta ese contenido. El import de CI se ejecuta sin montaje; check_config se ejecuta con montaje y configuración mínima sin entrada Omni. Ninguno verifica el arranque real de Omni bajo ese montaje. Instalar/copiar la integración al directorio persistente y probar una entrada real.
3. **Media — consultas de protocolo fuera del control de trabajadores.** device.py:_async_probe_protocol_versions usa directamente executor+wait_for. Al vencer la espera el trabajo síncrono puede continuar; las siguientes consultas pueden quedar esperando el bloqueo en otros trabajadores. Usar el mismo control de trabajo pendiente que las lecturas normales y probar expiraciones sucesivas.
4. **Media — recuperación de cámara sin reintento programado.** camera.py:_stream_updated limita renovaciones a 60 segundos, pero no programa la próxima. Si falla la asignación y no llega otro callback, el código no garantiza una nueva renovación. Añadir reintento diferido con cancelación al descargar.
5. **Media — descubrimiento activo 3.5 incompleto.** Sí hay escucha UDP en 6666, 6667 y 7000. No se encontró envío de la solicitud de descubrimiento por 7000. Escuchar no equivale a solicitar; además se omite el escaneo TinyTuya cuando Omni posee los puertos. Probar solicitud compatible sin competir por sockets.
6. **Funcionalidad pendiente — retorno de audio en HA.** No se declara ni implementa el trayecto de retorno nativo de la entidad cámara. Las capacidades/sesiones del puente no prueban que se oiga el micrófono desde HA ni desde Casa.

La imagen no tiene validación ejecutada en Docker amd64/arm64 ni como sustituto del Core administrado por Supervisor. Los dispositivos antes afectados por 905 requieren otra lectura autenticada; esta auditoría no demuestra su recuperación.

## Protocolos y mejoras

- TinyTuya documenta LAN 3.1–3.5. No se verificó una nueva versión LAN 3.6. 3.5 utiliza AES-GCM; conservar negociación según respuesta real del equipo.
- HA permite declarar audio bidireccional desde 2026.11; exige un retorno real, WebRTC, Labs y HTTPS según su documentación. No basta activar una bandera.
- go2rtc documenta protocolo de cámara Tuya con audio bidireccional mediante Tuya Smart API o Tuya Cloud API. Evaluar con los equipos existentes sin migrar cuentas ni desemparejar dispositivos.
- Matter 1.5 incorpora cámaras y 1.5.1 mejora cámaras y flexibilidad. Esto no convierte cámaras Tuya existentes en Matter ni confirma soporte del puente o de Apple Casa.
- HA 2026.12 publica mejoras de cámaras y de su integración oficial Tuya. Comparar por producto las capacidades nuevas; no atribuir automáticamente esos cambios a Omni.

## Fuentes primarias

- https://pypi.org/pypi/aiobotocore/3.10.0/json
- https://github.com/jasonacox/tinytuya/blob/master/PROTOCOL.md
- https://github.com/AlexxIT/go2rtc/blob/master/internal/tuya/README.md
- https://contributors.home-assistant.io/blog/2026/10/24/camera-two-way-audio/
- https://csa-iot.org/newsroom/matter-1-5-1-enhancing-camera-performance-and-expanding-device-flexibility/
- https://www.home-assistant.io/blog/2026/12/02/release-202612/
