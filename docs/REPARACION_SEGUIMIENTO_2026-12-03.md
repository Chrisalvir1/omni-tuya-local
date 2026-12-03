# Reparación del seguimiento — 3 de diciembre de 2026

Candidata local Omni 1.12.8, build 20261203.03. Runtime Core 2026.12.0+omni.6. No publicada ni instalada en la vivienda.

## Memoria y cámaras HAP

El usuario confirmó que exporta las cámaras mediante Matter All-in-One de chrisalvir usando HAP. Se conserva esa arquitectura y los IDs/emparejamientos. El protocolo Matter de cámaras no es el transporte de esa exportación. El audio bidireccional nativo de HA no es requisito de esta ruta.

Omni mantiene el comando administrativo `omni_tuya_local/camera_webrtc`: consulta `capabilities_only` sin asignar credenciales MQTT y asignación temporal de sesión cuando el puente la solicita. Se verificaron modos de llamada 1 y 2 con altavoz 2; modo no admitido o dispositivo sin altavoz no ofrece retorno. Las pruebas de despacho con Core real comprueban autorización y resolución del ID cloud. Esto verifica el contrato de Omni con el puente, no la recepción RTP/SRTP ni la audibilidad de Casa. No se modificó otra rama del puente ni su configuración en ejecución.

## Cambios

1. **AWS:** aiobotocore 3.10.0+omni.1 usa Botocore 1.44.18+omni.1 y dateutil 4. Se portó el comportamiento de reintentos incondicionales, el tratamiento HTTP 429, la firma con operation_name, la copia de condiciones de presign y la región de tokens de login. No es una simple ampliación del rango. Se alinearon todos los manifiestos de Core que declaraban los pines reemplazados, incluidos AWS, S3, Polly, Cloudflare R2, IDrive E2, Route53, Trend, IQVIA, Compensation, Utility Meter, Backup y OTP. Cuatro wheels se reconstruyen desde las fuentes fijadas. Las distribuciones locales no son versiones oficiales de Core ni de AWS.
2. **Docker:** el bundle vive en /opt/omni, fuera del volumen /config. El punto de entrada instala Omni si falta y conserva una instalación existente. La CI comprueba el import bajo el montaje persistente después del punto de entrada. No fuerza una actualización sobre una copia HACS existente; para esa copia se instala la candidata por el procedimiento de actualización de la integración.
3. **Consultas LAN:** la detección de protocolo usa el mismo trabajo pendiente y presupuesto que la lectura normal. Una consulta expirada no despacha más trabajadores mientras el anterior sigue ocupado.
4. **Vídeo:** una tarea de fondo reintenta cada 60 segundos mientras el trabajador está indisponible, aunque no llegue otro callback. Se evita duplicar tareas y se cancela al descargar la entidad. No se registran las direcciones firmadas.
5. **Descubrimiento 3.5:** se envía la solicitud TinyTuya por UDP 7000 sobre las interfaces IPv4 habilitadas de HA al arrancar el listener y al escanear con él activo. No se vuelven a ocupar los puertos receptores y los sockets emisores se cierran.

## Verificación

- 127 pruebas unitarias en entorno independiente; suite completa repetida con Core real.
- 34 contratos con Core real: incluyen reintento de cámara, solicitud de descubrimiento y cinco comprobaciones del port AWS y una revisión de los manifiestos de dependencias de Core.
- 747 pruebas unitarias originales de aiobotocore aprobadas; 93 omitidas y 40 deseleccionadas por los selectores originales de backend. Ejecución reproducible: scripts/check_aws_upstream.sh. Sin servicios AWS reales.
- El subárbol de reintentos antiguo de aiobotocore presupone la bandera opt-in eliminada en Botocore nuevo y se excluye expresamente. Las regresiones del port cubren 429, registro de intentos y espera asíncrona sin cuota. Los ocho guardas originales de hashes cambiaron por las diferencias upstream revisadas (configuración/documentación, login, firma, presign y reintentos); no se presentan como pruebas aprobadas ni se alteran sus hashes para ocultarlas.
- Prueba del punto de entrada: configuración persistente vacía, conservación de instalación previa y propagación del código de salida. No equivale a construir el contenedor.
- Resolución de dependencias y smoke de APIs aprobados. Compilación, Ruff F y revisión de diferencias aprobados.
- Auditoría de 160 distribuciones: cero vulnerabilidades conocidas entre las auditables; las cuatro distribuciones locales se omiten en PyPI y no se presentan como auditadas. La consulta de actualizaciones del entorno no mostró paquetes pendientes.

## Límites pendientes

No hay Docker/Podman disponible en este equipo. La imagen Linux amd64/arm64 y su ejecución real siguen pendientes; no se ofrece como sustituto verificado del Core administrado por Supervisor. La prueba Core mínima HACS 2026.7.1 tampoco se ha repetido con este conjunto nuevo.

No se han probado de nuevo los equipos con error 905, las expiraciones de vídeo reales, HAP en Casa, el retorno audible ni los clips HKSV. Esas comprobaciones necesitan la candidata instalada y los equipos accesibles. Se mantienen visibles las deprecaciones de ACME/DSA y aiohttp. En el Mac, Core puede usar el fallback de imágenes por falta de la biblioteca nativa libturbojpeg; la imagen Docker declara su instalación, aún sin validar su ejecución.
