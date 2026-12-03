# Reparación de la reauditoría · 3 de diciembre de 2026

Base de trabajo 1.12.7, candidata local 1.12.8, build 20261203.02. Runtime Core 2026.12.0+omni.4, Nabu Casa 2.9.1+omni.1 y Botocore 1.44.18+omni.1.

## Dependencias

Se instalaron ACME 5.10.0, Astral 3.2, bcrypt 5.1.0, cronsim 2.9, httpx2/httpcore2 2.17.1, python-dateutil 4.0.0, PyYAML 6.0.4, truststore 0.10.5, pip 26.3 y uv 0.13.12. Se mantienen las versiones recientes de las dependencias principales de Omni.

La resolución exigió adaptar la dependencia ACME de Nabu Casa y la dependencia dateutil de Botocore. Son paquetes locales identificados con sufijo +omni.1. El script de Core también actualiza las restricciones compartidas de boto3/botocore. Integraciones ajenas que exijan otras versiones exactas, por ejemplo aiobotocore, necesitan validación adicional antes de usar esta imagen para una instalación completa.

## Estado de los 17 hallazgos

| ID | Cambio aplicado | Alcance de verificación |
| --- | --- | --- |
| 1 | Build reproducible de Core y librerías adaptadas, Dockerfile y artefactos adjuntos a prereleases. | Los tres wheels se reconstruyeron desde fuentes nuevas y se instalaron. La imagen y la instalación HA OS están pendientes. |
| 2 | Respuestas de configuración reducidas a una lista explícita de campos públicos. | Regresión comprueba exclusión de claves y raw. |
| 3 | Servicios que cambian configuración registrados con el helper administrativo de HA. | Un usuario no administrador es rechazado en Core real. |
| 4 | Cerradura desconocida devuelve None. Las órdenes requieren DP y valores configurados. | Regresión evita estado cerrado y escritura especulativos. |
| 5 | Clima resuelve IDs y escala por esquema y convierte la escritura sin inferirla de la lectura anterior. | Negativos y escritura desde arranque sin consigna previa verificados. |
| 6 | Perfiles de clima, cerradura, cortina, ventilador y humedad resueltos por códigos o mapa explícito. | Se conservan IDs de entidad. Los controles antiguos sin perfil verificable ahora rechazan la orden y requieren configurar su mapa. |
| 7 | status y updatedps tienen presupuestos independientes. El fallback se omite ante 901/902/904/905/914. | Regresión confirma que 905 no envía updatedps. |
| 8 | El ACK o error de comando no restablece ni incrementa el contador de sondeos. Error de comando separado en diagnóstico. | Suites de comandos aprobadas con el contrato actualizado. |
| 9 | fetch_raw_dps usa la ruta de trabajo LAN activo. | Los diagnósticos no lanzan otro trabajo mientras la ruta sigue ocupada. |
| 10 | Prefijos de interfaces HA y candidatos autenticados para direcciones faltantes o fallidas. | La prueba física de DHCP sigue pendiente. |
| 11 | Cortinas valida posición, distingue estado de movimiento y usa DPs de estado/consigna diferentes. | Se reproduce posición inválida y no se infiere movimiento del comando. |
| 12 | La capacidad de voz exige auth/moto_id además de modo y altavoz declarados. | La consulta no asigna MQTT. La ruta nativa WebRTC de la interfaz HA sigue pendiente de implementación y no se declara como soportada. |
| 13 | Renovación de fuente del trabajador HA tras fallo, limitación de reintentos, limpieza de tarea y capturas desde stream activo. | Prueba de renovación aprobada. Video, expiración real y sonido físico pendientes. |
| 14 | Auditoría completa en CI y reporte de seguridad del runtime. | Los tres paquetes locales son omitidos por PyPI. Se informan expresamente. |
| 15 | Job de contenedor para Linux AMD64/ARM64 y comprobación de configuración. | Preparado, sin ejecución local por ausencia de Docker. Smoke HTTP local del Core respondió. No equivale a verificar toda la instalación. |
| 16 | El workflow de release depende del workflow completo de validación y adjunta los wheels. Publicación como prerelease. | YAML y shell comprobados. Workflows remotos pendientes. |
| 17 | Se expone edad de la última lectura en entidades y diagnósticos. | Los avisos de deprecación DSA de ACME y de aiohttp siguen siendo de terceros. Se mantienen visibles. |

## Pruebas

- 125 unitarias con Core real y 125 en entorno sin Core con dobles.
- 26 contratos de Core, incluidos controles administrativos, datos de producto, seguridad de cerradura y renovación de cámara.
- 411 pruebas de Botocore sobre parsers, firma SigV4 y utilidades con dateutil 4.0.
- pip check aprobado, smoke de APIs de librerías actualizado aprobado, compilación y Ruff F aprobados.
- Smoke de arranque mínimo de HA con HTTP/API en localhost, sin conectar dispositivos.
- Contenedor Linux, ARM64, imagen para Supervisor, otra instalación de HA, vídeo y voz audible siguen pendientes.

La rama no se publicó ni se instaló en la vivienda. Las pruebas locales no constituyen cierre de los apartados pendientes de este informe.

El arranque mínimo instaló además PyOTP 2.10.0 para MFA. Se actualizó a 2.12.4 y se adaptaron las declaraciones de TOTP/notify del Core. El smoke comprueba generación, validación y rechazo de códigos inválidos sin modificar credenciales de usuarios.


Resultado final del entorno verificado
- pip list --outdated devolvió una lista vacía.
- pip check no encontró requisitos rotos.
- La auditoría no encontró vulnerabilidades conocidas en los paquetes consultados. Core, Nabu Casa y Botocore adaptados quedan fuera del catálogo de PyPI y se verifican como código local.
- Los hashes de los tres wheels están en runtime-artifacts-2026-12-03.json.
- El informe original de 17 hallazgos queda como registro anterior. Esta tabla identifica qué se cambió y qué comprobaciones quedan pendientes.
