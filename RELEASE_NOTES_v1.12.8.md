# Omni Tuya Local 1.12.8 · candidata con runtime adaptado

Actualiza las dependencias principales, las once actualizaciones adicionales detectadas y PyOTP a 2.12.4. Requiere Core 2026.12.0+omni.4 con Nabu Casa y Botocore adaptados. Los tres wheels se construyen desde fuentes nuevas mediante scripts del proyecto.

Las acciones de configuración exigen administrador y devuelven solo campos públicos. Los controles de cerraduras, clima, cortinas, ventiladores y humedad requieren un perfil de producto o un mapa explícito. Los controles heredados que carezcan de ese perfil necesitan completar su configuración antes de aceptar órdenes.

Se corrigen escalas numéricas, estados desconocidos, separación de fallos LAN/órdenes, diagnóstico de trabajos activos, recuperación de direcciones y renovación de fuentes de cámara.

Verificación local: 125 pruebas unitarias en cada entorno y 26 contratos con Core, 411 pruebas de Botocore, pip check y Ruff aprobados. La consulta de versiones del entorno devuelve cero actualizaciones pendientes. Auditoría sin vulnerabilidades conocidas en los paquetes consultables, con tres distribuciones locales omitidas del catálogo.

El workflow exige validación antes de publicar prereleases. Las pruebas Docker AMD64/ARM64 están preparadas, pero aún no se ejecutaron. Permanecen pendientes la instalación en HA OS, la validación de otras integraciones, las pruebas físicas en Casa y la implementación del retorno WebRTC nativo de la interfaz HA. El reporte completo distingue estos puntos de las reparaciones verificadas.
