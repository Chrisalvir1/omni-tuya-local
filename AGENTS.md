# Estado de la candidata de diciembre

- Base GitHub 750662e, candidata Omni 1.12.8 con runtime Core 2026.12.0+omni.4.
- Preservar IDs y emparejamientos. Los comandos requieren esquema de producto o mapeo explícito.
- Código local y wheels verificados. Publicación, contenedor Linux/ARM64 e instalación física siguen pendientes.
- Pruebas locales: 125 unitarias con Core, 125 con dobles, 26 contratos de Core y 411 pruebas Botocore.
- El entorno completo no tenía actualizaciones pendientes el 3 de diciembre. Tres distribuciones adaptadas no son auditables por PyPI.
- Los controles antiguos sin perfil verificado requieren configurar su mapa. No habilitar comandos por inferencia de un valor numérico.
- Las decisiones y limitaciones están en docs/REPARACION_2026-12-03.md.
