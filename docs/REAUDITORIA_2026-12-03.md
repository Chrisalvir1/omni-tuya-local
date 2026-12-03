# Reauditoría integral de Omni · 3 de diciembre de 2026

Se revisó la candidata local 1.12.8, commit c0c9619, sobre GitHub main 750662e y la release pública 1.12.7. Incluye integración, perfiles, servicios, cámaras, descubrimiento, workflows y runtime adaptado. Se repitieron las suites y se consultó PyPI mediante pip list --outdated sobre el entorno completo. El análisis de código cubre las plataformas y los módulos auxiliares. La sesión actual no inspeccionó la instalación física ni Apple Casa.

## Dependencias todavía pendientes

La afirmación anterior de que el conjunto estaba totalmente actualizado era demasiado amplia. Las dependencias principales indicadas sí están actualizadas. El inventario completo encuentra 9 librerías de runtime y 2 herramientas con versiones nuevas.

| Paquete | Entorno auditado | Última estable consultada |
| --- | --- | --- |
| acme | 5.7.0 | 5.10.0 |
| astral | 2.2 | 3.2 |
| bcrypt | 5.0.0 | 5.1.0 |
| cronsim | 2.8 | 2.9 |
| httpcore2 | 2.14.0 | 2.17.1 |
| httpx2 | 2.14.0 | 2.17.1 |
| pip | 26.2.2 | 26.3 |
| python-dateutil | 2.9.0.post0 | 4.0.0 |
| PyYAML | 6.0.3 | 6.0.4 |
| truststore | 0.10.4 | 0.10.5 |
| uv | 0.13.8 | 0.13.12 |

ACME requiere revisar emisión/renovación y su uso de X.509. Astral y python-dateutil cambian de versión principal y necesitan comprobar cálculos solares, zonas horarias y fechas. bcrypt afecta a contraseñas; cronsim a horarios. httpx2/httpcore2 deben actualizarse juntos y probar TLS, conexiones y tiempos de espera. PyYAML y truststore requieren pruebas de carga de configuración y almacenes de certificados. pip y uv pertenecen a herramientas de instalación. Estas son áreas de impacto a verificar, sin atribuir a las releases mejoras concretas que no se hayan contrastado en sus changelogs.

TinyTuya 1.21.2, requests 2.34.2, colorama 0.4.6, cryptography 51.0.0, pyOpenSSL 26.5.1, NumPy 2.5.5, av 19.0.2, PyTurboJPEG 2.6.1, HAP-python 5.2.0, ha-ffmpeg 3.2.2, homekit-audio-proxy 1.2.1 y las herramientas de pruebas fijadas siguen coincidiendo con PyPI al consultar.

## Hallazgos que requieren reparación

| ID | Prioridad | Hallazgo, efecto y reparación |
| --- | --- | --- |
| 1 | P1 | El manifiesto exige cryptography 51.0.0 mientras Core oficial 2026.12.0 exige 50.0.2. La candidata depende de Core personalizado, pero la distribución sigue siendo una integración HACS y el workflow de release solo publica sus fuentes. Falta construir, distribuir y validar el contenedor del runtime adaptado. No publicar la candidata como actualización instalable común de HACS antes de resolver esa cadena. |
| 2 | P1 | Los servicios set_device_ip, set_device_domain/type y scan_network devuelven registros completos o listas del inventario. Estos objetos contienen local_key y pueden incluir gateway_local_key y raw. Su respuesta queda expuesta al consumidor del servicio. Filtrar explícitamente los campos públicos de toda respuesta. |
| 3 | P1 | Las acciones de alta, baja, cambio de IP/tipo/dominio y sincronización Cloud se registran con async_register, sin control administrativo propio. Evaluar y restringir las operaciones de configuración con async_register_admin_service, conservando el uso autorizado por automatizaciones. Añadir prueba autenticada de usuario sin permisos administrativos. |
| 4 | P1 | Lock interpreta todo valor no reconocido, salvo None, como cerrado. Reproducción con estado DP 1 igual a "unknown" devuelve is_locked=True. Usar enumeración y polaridad verificadas por producto y devolver desconocido ante otros valores. Evitar comandos bool fijos sobre DP 1 sin perfil. |
| 5 | P1 | Clima ignora la escala del esquema y divide entre diez solo si el valor supera 100. Con DP 3=-35 y scale=1 devuelve -35 °C en vez de -3.5 °C. La escritura de consigna infiere la escala de la lectura previa y puede enviar otra magnitud al reiniciar. Resolver DP, escala, rango y paso por producto y validar negativos, cero, ausencia de lectura y escala distinta de uno. |
| 6 | P1 | Los perfiles de clima, cerraduras, cortinas, ventilación y humidificación conservan IDs, modos u opciones convencionales. Una clasificación de dominio no confirma esos comandos. Verificar capacidades y permisos por esquema antes de ofrecer controles en HA o Casa. Mantener estados desconocidos si faltan datos. |
| 7 | P2 | El sondeo intenta updatedps después de cualquier respuesta inválida, incluso 905, dentro de una sola espera. Descartar fallback ante errores de transporte, usar presupuesto por fase y conservar el motivo del fallo. |
| 8 | P2 | Los errores de comando incrementan el mismo contador que los sondeos, y un ACK lo limpia mediante _mark_online. Un rechazo de control puede alterar la disponibilidad y los avisos de failed polls. Separar salud de lectura y resultado de escritura y confirmar el estado tras el comando. |
| 9 | P2 | async_fetch_raw_dps usa executor directamente, sin pasar por la protección _run_lan_io de trabajos todavía activos. Repetir diagnósticos mientras un worker sigue bloqueado puede ocupar hilos esperando el lock. Unificar diagnóstico y recuperación con la ruta que controla trabajos activos y medir la espera en cola. |
| 10 | P2 | El escaneo construye un /24 a partir de una IP local. La identificación autenticada de candidatos solo se activa para equipos sin host, por lo que un equipo con dirección antigua configurada depende del anuncio UDP o de otra coincidencia para recuperarse. Usar prefijos reales y probar cambio de IP sin broadcast e IP reutilizada. |
| 11 | P2 | Cortinas publica posición mediante int(value), sin validar 0–100, y usa el último comando open/close como movimiento. Una lectura fuera de rango llega al puente y una orden puede permanecer como opening/closing indefinidamente. Separar DP de consigna, posición y movimiento, según perfil. |
| 12 | P2 | El bootstrap puede anunciar twoWayAudio=True aunque falten auth/moto_id. Se reprodujo con micrófono/altavoz declarados y sin identidad de señalización. La asignación de sesión falla después. El chequeo de capacidad debe explicar la diferencia entre capacidad física y sesión utilizable y el puente debe tratar los fallos transitorios. La propiedad de cámara HA sigue sin integrar el retorno WebRTC de Core. |
| 13 | P2 | camera.available solo comprueba credenciales e identidad configuradas. No refleja un stream caído. No hay renovación implementada del trabajador HA al vencer la URL RTSP, y cada snapshot asigna otro origen. Probar expiración, concurrencia con Live View, cierre y reconexión, con métricas de sesión. |
| 14 | P2 | CI audita requirements-latest con --no-deps, de modo que excluye las transitivas. La auditoría completa ejecutada manualmente no está reproducida en ese job. Generar el inventario resuelto y auditar su árbol completo. |
| 15 | P2 | El build del Core adaptado y su wheel no tienen validación Docker AMD64/ARM64 ni arranque completo. pip check y los 19 contratos de Omni no verifican certificados, cámaras, stream, backups o el resto de integraciones de una instalación real. Añadir smoke de contenedor, pruebas de plataformas afectadas y recuperación. |
| 16 | P2 | El release por tag no depende del éxito de las validaciones, y validate.yml solo se ejecuta automáticamente en main/master y PR a esas ramas. Se puede etiquetar una revisión no validada. Añadir una puerta de publicación que exija resultados correctos de la misma revisión y verificar versión del runtime requerido. |
| 17 | P3 | Los avisos de ACME por DSA y del servidor HTTP siguen apareciendo. Son deprecaciones, no fallos de la suite. Actualizar ACME y revisar el código afectado del runtime. Los sensores durmientes conservan disponibilidad por diseño y falta exponer con claridad antigüedad y estado desconocido. |

## Evidencia de reproducción

- Climatización con -35 y escala 1 devolvió -35.0.
- Cerradura con DP 1 igual a "unknown" devolvió True para is_locked.
- Bootstrap sin auth ni moto_id devolvió twoWayAudio=True en capabilities_only.
- Esos casos se ejecutaron contra las clases reales en el entorno adaptado, con un coordinator/cliente de prueba. No se enviaron órdenes a dispositivos.

## Verificación repetida

- 125 pruebas unitarias aprobadas.
- 19 pruebas con Core adaptado aprobadas.
- Ruff F y pip check aprobados.
- Auditoría del entorno completo sin vulnerabilidades conocidas para los paquetes consultables. La distribución homeassistant 2026.12.0+omni.1 fue omitida por no existir en PyPI. Ese resultado no audita el código modificado de Core.
- Las suites actuales no detectan los defectos de estado y esquema reproducidos en esta revisión.

## Orden propuesto

1. Respuestas sin secretos, autorización administrativa y estados de cerraduras.
2. Perfiles y escalas de comandos, salud LAN y diagnósticos.
3. Completar la cadena reproducible del Core adaptado y su validación de arranque.
4. Actualizar las nueve librerías y dos herramientas restantes por grupos, con pruebas de las funciones afectadas.
5. Verificar fuentes y retorno de voz por cámara y controles reales en Casa.

Fuentes de versiones
- https://github.com/Chrisalvir1/omni-tuya-local/releases/tag/v1.12.7
- https://pypi.org/project/acme/5.10.0/
- https://pypi.org/project/python-dateutil/4.0.0/
- https://pypi.org/project/astral/3.2/
- https://pypi.org/project/httpx2/2.17.1/
