# Estado de la candidata de diciembre

- Base GitHub 750662e, candidata Omni 1.12.8 con runtime Core 2026.12.0+omni.6.
- Preservar IDs y emparejamientos. Los comandos requieren esquema de producto o mapeo explícito.
- Código local y wheels verificados. Publicación, contenedor Linux/ARM64 e instalación física siguen pendientes.
- Pruebas locales de seguimiento: 127 unitarias con Core, 127 con dobles, 34 contratos de Core y 747 pruebas de aiobotocore. La revisión anterior también ejecutó 411 pruebas Botocore.
- El entorno completo no tenía actualizaciones pendientes el 3 de diciembre. Cuatro distribuciones adaptadas no son auditables por PyPI.
- Los controles antiguos sin perfil verificado requieren configurar su mapa. No habilitar comandos por inferencia de un valor numérico.
- Las decisiones y limitaciones están en docs/REPARACION_2026-12-03.md.

- PyOTP/MFA confirmado el 3 de diciembre de 2026. La candidata Omni 1.12.8 y Core adaptado 2026.12.0+omni.6 fijan PyOTP 2.12.4. El script prepara las declaraciones TOTP/notify de Core y el smoke verifica generación, código válido y rechazo de código inválido. Incluido en b141f3c. Pasaron 125 unitarias y 26 contratos. Esto está completado y verificado localmente; la candidata y su runtime todavía no se instalaron en el Home Assistant de la vivienda.

- El usuario confirmó el 3 de diciembre de 2026 que exporta cámaras con Matter All-in-One de chrisalvir mediante HAP. Priorizar la ruta HAP/Casa y preservar emparejamientos. El retorno WebRTC nativo de HA es una ruta distinta y no es requisito para la exportación HAP. No declarar audibilidad física sin probarla.

- Seguimiento del 3 de diciembre: build 20261203.03 corrige workers de protocolo, reintentos de vídeo, solicitud UDP 7000 y bundle fuera de /config con punto de entrada. Aiobotocore 3.10.0+omni.1 portado a Botocore nuevo; manifiestos Core AWS adaptados. Informe docs/REPARACION_SEGUIMIENTO_2026-12-03.md. Sin publicación, despliegue ni prueba física.
