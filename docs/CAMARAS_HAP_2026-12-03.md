# Cámaras Omni exportadas por Matter All-in-One mediante HAP

Configuración confirmada por el usuario el 3 de diciembre de 2026. Se conserva la exportación HAP de Matter All-in-One de chrisalvir, los IDs existentes y los emparejamientos de Casa.

| Camino | Responsabilidad y estado |
| --- | --- |
| Vídeo en vivo | Omni asigna una dirección de transmisión temporal; el puente debe solicitar una nueva cuando la necesite. La recuperación del trabajador HA no sustituye la renovación del trabajador del puente. Prueba real pendiente. |
| Escucha | El puente entrega el audio de cámara a Casa. No demuestra funcionamiento del altavoz de la cámara. |
| Hablar desde Casa | El puente recibe el retorno de audio HAP y debe enviarlo mediante la sesión Tuya. Omni consulta capacidades y asigna el bootstrap temporal por el comando administrativo camera_webrtc. Contrato de Omni probado; sesión multimedia y audibilidad física pendientes. |
| HKSV | El puente entrega grabaciones/eventos al Home Hub. Es independiente de escuchar/hablar. Clip real pendiente. |
| Hablar desde HA | Funcionalidad nativa distinta; no se declara soportada sin un proveedor con retorno real. No es requisito de la exportación HAP. |

No migrar cuentas, desemparejar ni convertir las cámaras a Matter para aplicar estas correcciones. No registrar credenciales MQTT, auth de sesión ni direcciones firmadas. Una respuesta de capacidad positiva confirma lo anunciado por Tuya, no que se haya oído el altavoz.
