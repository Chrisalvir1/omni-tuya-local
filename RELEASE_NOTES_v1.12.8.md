# Omni Tuya Local 1.12.8 · runtime adaptado

Esta candidata exige cryptography 51.0.0. Se entrega con Core 2026.12.0+omni.1, compilado desde la fuente oficial con pyOpenSSL 26.5.1, NumPy 2.5.5 y PyTurboJPEG 2.6.1. El Core oficial 2026.12.0 tiene requisitos diferentes y necesita esta adaptación para instalar el conjunto.

TinyTuya 1.21.2, requests 2.34.2, colorama 0.4.6 y PyAV 19.0.2 completan las dependencias actualizadas. CI construye el runtime adaptado y ejecuta las pruebas de Omni con las versiones nuevas.

Verificación local: 125 pruebas unitarias, 19 contratos con Core adaptado y 434 pruebas pyOpenSSL aprobadas. Una prueba Linux se omite en macOS. Los resultados de instalación y reproducción física se documentan por separado.
