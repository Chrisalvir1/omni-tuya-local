## [1.13.0] - 2026-12-18

- Actualiza urllib3 a 2.8.1 en el runtime adaptado de Home Assistant Core 2026.12.2.
- Actualiza Python Slim a 3.14.11, pip a 26.3.1 y Ruff a 0.17.8; renueva las dependencias del runtime adaptado y verifica sus versiones en CI.
- Mantiene los requisitos de HACS: TinyTuya 1.22.0, Colorama 0.4.6 y Home Assistant 2026.7.1 como mínimo.

## [1.12.13] - 2026-12-14

- Corrige la instalación del runtime adaptado para sustituir la distribución vulnerable orjson por un adaptador local de meteorjson. Core conserva la redirección a meteorjson.
- Añade una comprobación del proveedor JSON y de la ausencia de la distribución vulnerable durante la validación.

## [1.12.12] - 2026-12-14

- Actualiza HAP-python a 6.0.1, PyAV a 19.1.0 y Boto3/Botocore a 1.45.0 en el runtime adaptado. Base Core 2026.12.2.

- Actualiza TinyTuya a 1.22.0 y Ruff a 0.17.7. TinyTuya corrige el cierre de sockets con una recepción pendiente y ofrece conservación opcional de espacios para ciertos puentes RF.
- Actualiza cryptography, ACME, HTTPX2/HTTPCore2, PyYAML, uv y PyOTP en el runtime adaptado. HACS conserva las versiones de requests y cryptography de Core.

## [1.12.12] - 2026-12-03

- Incluye `colorlog==6.12.0` en `requirements-runtime.txt` para que la verificación de configuración (`homeassistant --script check_config`) dentro del contenedor Docker `omni-runtime` funcione sin descargas en tiempo de ejecución.

## [1.12.10] - 2026-12-03

- Publica cambios de dispositivos en cuanto responden y reduce el sondeo normal a 20 segundos.
- Limita cada ronda de detección de protocolo y añade descubrimiento activo Tuya 3.5.
- Reintenta la renovación de vídeo en HA desde los 5 segundos y marca lecturas de batería caducadas a las 24 horas.
- Refuerza los controles basados en el esquema del producto y limita los cambios de inventario a administradores.
- Actualiza TinyTuya y colorama. Requests y cryptography siguen las dependencias de Core. HACS mantiene el mínimo Core 2026.7.1 y usa cryptography de Core.
- Distribuye por separado el runtime adaptado con compatibilidad AWS y un arranque Docker que respeta la instalación persistente.

## [1.12.6] - 2026-11-20

- Añade una consulta WebSocket autenticada de capacidad de altavoz Tuya. Devuelve solo el indicador de retorno de voz y evita asignar credenciales MQTT durante el descubrimiento.
- Permite chat por turnos o simultáneo cuando Tuya confirma la presencia de altavoz. Las credenciales de sesión se asignan al abrir el canal de voz.
- Validación con 122 pruebas unitarias y dos pruebas WebSocket con Home Assistant Core 2026.11.2. La salida física del altavoz sigue pendiente.

## [1.12.5] - 2026-11-20

- Restaura el mando «Alimentar ahora» desde el esquema LAN guardado al iniciar. Conserva el identificador del canal ya registrado cuando el esquema confirma su tipo.
- Evita crear un mando genérico durante el arranque y rechaza una segunda orden manual mientras la anterior sigue activa.
- Actualiza Ruff a 0.17.6 en CI.

## [1.12.4] - 2026-11-17

- Actualiza tinytuya a 1.21.1 en la integración y en CI.
- Actualiza Ruff a 0.17.5, HAP-python de pruebas a 5.2.0 y Python de CI a 3.14.10.
- Verifica los contratos de entidades y configuración con Home Assistant 2026.11.2 y conserva el objetivo 2026.10.4 en la matriz.

## [1.12.3] - 2026-11-05

- Actualiza herramientas de CI y validación: `ruff` a 0.17.4 y `HAP-python` a 5.1.0 en `.github/workflows/validate.yml`.
- Robustez en el flujo de publicación de release con alcance explícito de repositorio e idempotencia.
- Revalida el árbol de dependencias de `tinytuya==1.20.0` y confirma 0 vulnerabilidades conocidas (OSV/PyPI).

## [1.12.2] - 2026-10-29

- Añade un comando WebSocket de administrador para obtener capacidades WebRTC y una configuración de señalización temporal por cámara Tuya.
- Solo habilita el retorno de audio cuando Tuya confirma ambos indicadores de audio bidireccional; no guarda ni registra credenciales WebRTC/MQTT.
- Prueba la asignación con Home Assistant y los decoradores reales del WebSocket; el audio audible en el altavoz físico sigue pendiente de confirmación.

## [1.12.1] - 2026-10-26

- Identifica Robotina `A1-ROPVACNIC` como aspiradora RVC aunque Tuya Cloud omita la categoría `sd`, usando también el modelo OEM anidado en la respuesta original.
- Evita clasificar DP numéricos 17–20 de aspiradoras como energía sin códigos de función confirmados; conserva DP 17 como tiempo y DP 18 como fallo según el perfil RVC Tuya, y elimina botones duplicados con DPS incorrectos.
- Evita que una versión de firmware MCU se use como protocolo LAN; el alta solo conserva protocolos Tuya admitidos y valida la dirección IPv4 privada antes de TCP.
- Endurece el escaneo TinyTuya frente a respuestas inesperadas y limita los candidatos encontrados a la red privada local.
- La conexión y lectura de DPS continúan siendo exclusivamente TCP local; los cambios no fabrican sensores ni datos que el firmware no exponga.

## [1.12.0] - 2026-10-25

- Corrige el alta individual después de seleccionar un dispositivo Cloud: conserva en el inventario la IP/protocolo finales y el esquema DPS leído por TCP.
- Importa respuestas anidadas de funciones y especificaciones con IDs numéricos, incluidos sensores de solo lectura. Los estados siguen proviniendo de LAN.
- Conserva todos los DPS observados y permite canales con IDs propios del producto, incluidos 20, 101 y 105; elimina filtros globales que ocultaban sensores de enchufes e interruptores.
- Reconoce luces con DPS 20–24 y evita interpretar un segundo canal booleano como brillo.
- Recarga las entradas ya enlazadas tras sincronizar metadatos, aplica la clase nativa outlet y migra identificadores de un único canal inequívoco sin cambiar su entity_id.
- Restringe la limpieza al dominio primario anterior de la propia entrada. Conserva sensores, helpers y entidades de otras entradas.
- Respeta escalas/unidades declaradas por el producto, mantiene enumeraciones como texto y evita reclasificar actuadores por palabras de ubicación como puerta.
- Corrige host de gateway, invalidación de sus credenciales, respuestas vacías, solicitudes DPS de productos no estándar y clasificación de sensores de presencia alimentados.
- Amplía la redacción de secretos y evita sobrescribir el protocolo LAN verificado durante la sincronización Cloud.
- Actualiza acciones de CI, incorpora análisis estático y pruebas con HA 2026.10.0/2026.10.4 y el enrutador real de HomeKit Bridge. TinyTuya permanece en 1.20.0, última versión publicada verificada.
- Auditoría y límites pendientes: docs/AUDITORIA_TCP_LOCAL_2026-10-25.md. No implica validación con hardware ni despliegue en una instalación de Home Assistant.
- Recupera candidatos de la subred local cuando falta una IP válida y verifica la clave local antes de guardar el host; las IP públicas del inventario Cloud no se usan para TCP.
- Una prueba TCP válida publica los DPS y la disponibilidad al coordinador para que se creen o actualicen las entidades detectadas.
- La extracción representa los datapoints observados y declarados por el dispositivo; no inventa sensores que el firmware o la clave local no entreguen.

## [1.11.11] - 2026-10-12

- Incluye la reparación comprobada del WebSocket de cámara y conserva la inferencia de batería y estadísticas de la versión instalada 1.11.8.
- Sincroniza la versión del manifiesto, los diagnósticos y el número de compilación de Omni.

## [1.11.10] - 2026-10-12

- Corrige ambos errores del WebSocket de cámara: firma de tres argumentos de HA y autorización mediante `@websocket_api.require_admin` en lugar del método inexistente de la conexión.
- Prueba contra los decoradores reales de Home Assistant: asignación autorizada correcta y denegación a usuarios sin permiso de administrador. Ejecutada también en el contenedor HA de la instalación afectada.

## [1.11.9] - 2026-10-12

- Corrige el controlador WebSocket `omni_tuya_local/camera_stream`: recibe los tres argumentos de Home Assistant (`hass`, conexión, mensaje). Antes fallaba con TypeError antes de asignar el RTSP y MIAO terminaba usando HLS sin vídeo.
- Añade una prueba de regresión que ejecuta el controlador con el contrato real de despacho. Conserva la autorización de administrador.
- Verificación directa en la instalación: Tuya asigna RTSP y FFprobe detecta H.264 640×360 a 15 fps y audio PCM μ-law a 8 kHz sin 401/404. La validación de HomeKit después de cargar la corrección se informa por separado.

## [1.11.7] - 2026-10-11

- Restaurar `device_class: battery`, unidad `%` y `state_class: measurement` para sensores de batería cuyo dispositivo Tuya expone el DPS numérico sin reenviar `battery_percentage`. Evita el aviso de estadísticas de Home Assistant para SENSOR PUERTA OFICINA.

## [1.11.6] - 2026-10-11

- Corregir la captura de imagen de cámaras Tuya para Home Assistant 2026.10: pasar el ancho y alto como argumentos con nombre a FFmpeg, evitando que se interpreten como formato/comando y fallen con `AttributeError: 'int' object has no attribute 'read'`.
- Agregar una prueba de regresión que verifica la firma actual de FFmpeg y las dimensiones de imagen.

## [1.11.5] - 2026-10-11

- Mantener disponible la entidad de cámara cuando falla el sondeo Tuya por LAN, siempre que Omni tenga credenciales Cloud configuradas; la asignación RTSP usa Tuya Cloud.
- Reconocer comederos con cámara de categoría `cwwsq` solo cuando los metadatos confirman cámara/video, evitando crear cámaras falsas para comederos normales.
- Agregar pruebas de disponibilidad Cloud y detección de Smart Video Feeder.

## [1.11.4] - 2026-10-11

- Agregar un comando WebSocket de Home Assistant autenticado y limitado a las entidades de cámara de Omni para asignar una URL RTSP firmada nueva al comenzar cada sesión HAP.
- Actualizar Matter All-in-One Chrisalvir para solicitar esa URL al iniciar cada sesión Camera.UI/HAP, sin reutilizar deliberadamente la URL Tuya anterior cuando una renovación falla.
- Evitar enviar el token de acceso de Home Assistant al origen RTSP directo de Tuya; no persistir ni registrar la URL firmada.
- Tras reiniciar Home Assistant, la siguiente apertura HAP solicita una asignación nueva. El flujo requiere IoT Video Live Stream activo, conectividad con Tuya y el puente HAP actualizado.
- Añadir pruebas del comando WebSocket y la solicitud de renovación. La disponibilidad del video depende de que Tuya y la red respondan.

## [1.11.3] - 2026-10-11

- Agregar entidades de cámara para IPC Tuya y comederos de video reconocidos por su categoría/producto.
- Solicitar una URL RTSP temporal a la API oficial de video Tuya y entregarla a la plataforma Camera/Stream de Home Assistant; no guardar ni registrar URLs firmadas.
- Mantener el control y lectura de DPS por LAN, mientras el video usa el relay Cloud de Tuya. El proyecto Tuya debe tener acceso a IoT Video Live Stream; Tuya puede cobrar el tráfico reenviado.
- Pedir una asignación RTSP temporal para capturas y al crear el trabajador de stream de Home Assistant; no registrar ni guardar la URL firmada.
- Documentar que Home Assistant reutiliza su trabajador de cámara: la URL Tuya aún no se renueva automáticamente al vencer; recargar la entrada de Omni crea un trabajador con una asignación nueva.
- Documentar el uso como fuente Home Assistant Camera.UI para un accesorio HAP de Matter All-in-One Chrisalvir. La renovación transparente entre los trabajadores HA y HAP queda pendiente.
- Verificación: cobertura unitaria de asignación RTSP, credenciales ausentes, respuesta inválida y detección del comedero/cámara.

## [1.11.2] - 2026-10-11

- Dejar de convertir códigos de estado de Tuya Cloud en números DPS LAN sin un `dp_id` confirmado por el producto.
- Crear sensores a partir de DPS observados localmente y dejar como desconocido el estado que no tiene lectura LAN; retirar estados de puerta/batería inventados y valores transferidos desde entidades ajenas de Home Assistant.
- Evitar etiquetas especulativas para DPS de contactos, canales switch por defecto y cantidad de canales supuestos en dispositivos desconocidos.
- Corregir `diagnostics`: agrega dispositivos de todas las entradas y no devuelve claves locales.
- Agregar soporte explícito de selección y detección LAN para protocolo 3.2 de TinyTuya.
- Mantener el descubrimiento de DPS desde respuestas LAN y usar esquema de producto Tuya para nombres/funciones solo cuando ofrece el ID DP numérico.
- Validación local: 81 pruebas unitarias, compilación Python y `git diff --check` correctos.

## [1.11.0] - 2026-10-11

- Corregir la recuperación de IP que fallaba por constantes no importadas.
- Serializar lecturas y comandos LAN, incluso cuando un executor continúa después de un timeout.
- Propagar errores de comandos a Home Assistant; no declarar éxito ni cambiar el estado ante timeout o rechazo Tuya.
- Evitar publicaciones de estados antiguos, escrituras duplicadas y conflictos entre valores DPS numéricos y alias.
- Recuperar protocolos mediante lecturas independientes y cerrar clientes de prueba.
- Corregir búsquedas del registro de dispositivos para Core 2026.10 y cancelar tareas al descargar la integración.
- Añadir pruebas de regresión y de servicios reales con Core 2026.10.0.
- Mantener la importación manual desde Tuya Cloud, desactivar consultas automáticas cada 60 segundos y documentar que comandos/estados/DPS usan LAN.
- Cerrar los clientes LAN al retirar dispositivos y eliminar asociaciones de descubrimiento con IPs fijas.
- Confirmar que TinyTuya 1.20.0 ya es la última versión estable disponible; no se cambia la dependencia runtime.

## [1.10.0] - 2026-10-10

- Añadir una entidad `valve` nativa solo para dispositivos con clasificación y DPS de apertura/cierre explícitos; no se adivinan códigos de control.
- Añadir sensores de potencia reactiva/aparente, frecuencia y factor de potencia cuando el esquema Tuya y el dispositivo informan esos valores, con escalas declaradas y canales 1–4.
- Mantener el control cotidiano por LAN y la configuración persistente existente.
- Validar la plataforma Valve contra Home Assistant Core 2026.10.0 y Python 3.14.2.
