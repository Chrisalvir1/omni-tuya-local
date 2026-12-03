> **Omni Tuya Local 1.12.11** · HACS desde Home Assistant 2026.7.1. La instalación en Core oficial usa la versión de cryptography que suministra Core. El runtime adaptado 2026.12.0+omni.6 con cryptography 51.0.0 se distribuye por separado. [Notas de la versión](RELEASE_NOTES_v1.12.11.md).

<p align="center">
  <img src="https://raw.githubusercontent.com/Chrisalvir1/omni-tuya-local/main/logo.png" alt="Omni Tuya Local" width="180"/>
</p>

<h1 align="center">Omni Tuya Local</h1>
<p align="center">
  Integración HACS para control <strong>local</strong> de dispositivos Tuya en Home Assistant.<br/>
  Comandos LAN directos. Importación Cloud manual. Sin servidor intermediario de control.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/versión-1.12.11-blue?style=flat-square"/>
  <img src="https://img.shields.io/badge/HA-2026.7.1%2B-41BDF5?style=flat-square&logo=home-assistant"/>
  <img src="https://img.shields.io/badge/HACS-Custom-orange?style=flat-square"/>
  <img src="https://img.shields.io/badge/protocolo-Tuya%20Local-FF6B35?style=flat-square"/>
</p>

## Actualización v1.12.6

Matter All-in-One 2.3.21 puede consultar si una cámara Tuya anuncia altavoz. Omni admite conversación por turnos o simultánea y solicita credenciales temporales cuando se abre la sesión de voz. El volumen y la salida física del Comedero Michi en Apple Casa quedan pendientes de verificación. [Notas de versión](RELEASE_NOTES_v1.12.6.md) · [Historial](docs/RELEASES.md).

## Actualización v1.12.4

Actualiza tinytuya a 1.21.1 en la integración y en CI. Actualiza Ruff a 0.17.5, HAP-python de pruebas a 5.2.0 y Python de CI a 3.14.10. Verifica los contratos de entidades y configuración con Home Assistant 2026.11.2 y conserva el objetivo 2026.10.4 en la matriz. [Notas de versión](docs/RELEASE_NOTES_1.12.4.md).


## Novedades de la versión 1.12.3

- Actualización de dependencias de CI a sus versiones estables: `ruff==0.17.4` y `HAP-python==5.1.0` en `.github/workflows/validate.yml`.
- Robustez e idempotencia en la acción de publicación de releases de GitHub.
- Auditoría de seguridad completa de `tinytuya==1.20.0` y dependencias criptográficas con 0 CVEs detectados.

## Novedades de la versión 1.12.2

- Añade el comando WebSocket de administrador `omni_tuya_local/camera_webrtc` para cámaras Tuya y comederos compatibles (utilizado por Matter All-in-One).
- Permite señalización y capacidades WebRTC temporales de audio bidireccional; credenciales efímeras sin persistencia en disco ni logs.

## Novedades de la versión 1.12.1

- Identifica aspiradoras Robotina `A1-ROPVACNIC` como categoría RVC aunque la nube omita la categoría estándar `sd`.
- Protege los DPS numéricos de tiempo/fallo y elimina controles fantasma. Validación estricta de direcciones IPv4 privadas para transporte LAN TCP.

## Novedades de la versión 1.12.0

- Soporte nativo para la plataforma de válvulas (`valve`) con apertura/cierre local por DPS.
- Mapeo de magnitudes eléctricas avanzadas (potencia reactiva, factor de potencia, voltaje) y soporte de canales multicanal.

## Novedades de la versión 1.11.7

- Los sensores de batería que Tuya expone sin su código descriptivo recuperan clase de dispositivo, porcentaje y clase de estado válidos para estadísticas de Home Assistant.

## Novedades de la versión 1.11.6

- Corrige la captura de imágenes de cámara con la API FFmpeg de Home Assistant 2026.10, usando argumentos con nombre para ancho y alto.

## Novedades de la versión 1.11.3

- Añade la plataforma `camera` para cámaras IPC Tuya y comederos con cámara identificados por el esquema del producto.
- Pide a la API de video de Tuya una URL RTSP temporal para crear el stream de Home Assistant; no guarda ni registra la URL firmada.
- El video requiere que las credenciales/API de Tuya tengan acceso al producto **IoT Video Live Stream** y que el firmware del equipo admita streaming por esa API. Tuya puede cobrar el tráfico de video reenviado; verifica las condiciones del proyecto antes de usarlo.
- Las URL firmadas son temporales y Omni no las guarda ni las escribe en logs. El control y los DPS siguen usando la conexión LAN de Omni.

## Novedades de la versión 1.11.2

- Separa los códigos de estado de Tuya Cloud de los DPS numéricos LAN. Una función cloud solo se asocia a un DPS cuando el producto informa su ID numérico.
- Crea entidades de telemetría cuando existe una lectura LAN real o un esquema numérico confiable; deja los valores no observados como desconocidos, sin fabricar estados de puerta o batería.
- Corrige el diagnóstico para incluir los dispositivos de todas las entradas y excluir claves locales.
- Añade la selección y prueba automática del protocolo Tuya LAN 3.2, además de 3.1, 3.3, 3.4 y 3.5.
- Reduce entidades/canales especulativos de dispositivos sin esquema verificado.

---

## ¿Qué hace?

**Omni Tuya Local** es una integración nativa de Home Assistant que controla tus dispositivos Tuya **directamente en tu red local**, usando el protocolo propietario de Tuya (vía `tinytuya`).

Los comandos de encendido, apagado y control se envían directamente por TCP al dispositivo en la red local; no pasan por Tuya Cloud. La nube solo se consulta cuando solicitas importar o sincronizar la ficha del dispositivo (ID, local key, nombre, producto y DPS). No hay sincronización periódica. Los estados y la lectura de DPS operativos también se consultan localmente.

Al recibir un estado LAN, Omni guarda los DPS numéricos que el dispositivo realmente reporta. El esquema de producto de Tuya puede aportar nombres, tipos e IDs numéricos cuando la API los incluye. Los códigos cloud por sí solos no prueban qué número de DPS usa el dispositivo en LAN. Si falta una lectura o un ID de producto verificable, Omni conserva el valor como desconocido y no inventa sensores, estados ni controles.

```
App / HA  ──────►  Omni Tuya Local  ──────►  Dispositivo Tuya
                    (tinytuya LAN)               (Wi-Fi local)
                         ▲
                         │ (solo al configurar)
                    Tuya Cloud API
                  (importa local_key)
```

---

## Plataformas soportadas

| Plataforma | Entidades creadas | Descripción |
|---|---|---|
| `camera` | `camera.nombre` | Cámaras IPC y comederos Tuya con video; stream RTSP temporal vía Tuya Cloud |
| `switch` | `switch.nombre` | Enchufes, interruptores, relés |
| `light` | `light.nombre` | Focos, tiras LED, lámparas |
| `cover` | `cover.nombre` | Persianas, cortinas motorizadas |
| `valve` | `valve.nombre` | Válvulas Tuya con perfil/DPS de control explícito |
| `climate` | `climate.nombre` | Termostatos, aires acondicionados |
| `sensor` | `sensor.nombre` | Temperatura, humedad, energía |
| `binary_sensor` | `binary_sensor.nombre` | Movimiento, puerta, presencia |
| `button` | `button.nombre` | Pulsadores y acciones momentáneas |
| `number` | `number.nombre` | Valores numéricos editables |
| `vacuum` | `vacuum.nombre` | Robot aspirador / aspiradora |
| `alarm_control_panel` | `alarm_control_panel.nombre` | Kit o panel de alarma |
| `humidifier` | `humidifier.nombre` | Humidificadores y equipos similares |

Además de la plataforma técnica, cada dispositivo puede tener un **tipo real** para icono y semántica: cafetera, cocina, microondas, robot aspirador, kit de alarma, sirena, purificador, comedero de mascotas, riego, válvula, bomba, sensores, cerradura, cortina, persiana, regleta, tomacorriente y más.

### Comederos de mascotas con cámara

Al sincronizar desde Tuya Cloud, Omni consulta el esquema de funciones del producto y detecta el DP de alimentación manual (`feed_publish` o `manual_feed`). Se crean estas entidades estables, basadas en el `device_id` de Tuya y no en la IP:

- `number.*_porciones_por_comida`: cantidad (1–20) que se conserva tras reiniciar Home Assistant.
- `switch.*_alimentar_ahora`: envía esa cantidad al DP correcto y vuelve a apagarse, apto para HomeKit Bridge.
- `button.*_limpiar_tolva`: sólo se muestra si el fabricante declaró explícitamente un DP de limpieza/vaciado. No se adivina un DP para evitar cambiar una configuración por error.

El comedero/cámara Tuya puede mostrar video en Omni cuando el producto publica una categoría de cámara compatible y las credenciales Cloud guardadas en Omni tienen permiso para asignar streams. Omni solicita una URL RTSP firmada para crear el stream de Home Assistant y para cada captura; Tuya la entrega por su API Cloud de video, no por los DPS LAN. Home Assistant mantiene un trabajador de video por entidad de cámara y reutiliza su fuente mientras ese trabajador existe. Por eso, si Tuya cambia o vence esa URL, este flujo todavía no la renueva automáticamente dentro del trabajador activo: hay que recargar la entrada de Omni para crear un trabajador con una URL nueva. Tuya requiere **IoT Video Live Stream** y firmware compatible; el tráfico RTSP/HLS reenviado puede tener costo. Los comandos y estados DPS del comedero se mantienen por LAN, independientes del video.

Las URLs RTSP firmadas son temporales. El stream de Home Assistant conserva la URL con la que creó su trabajador; cerrar/reabrir solo la sesión de cliente no garantiza que HA asigne otra URL. Recarga la entrada de Omni después de un vencimiento para renovar el origen. Las entidades DPS de movimiento/estado siguen actualizándose por LAN, independientes del video.

Para exponerla por **HAP** con Matter All-in-One Chrisalvir, selecciona `camera.<comedero>` como fuente Home Assistant en Camera.UI y publica esa cámara como accesorio HAP. Al comenzar cada sesión de video HAP, Matter All-in-One solicita a Omni una URL RTSP firmada nueva mediante un comando WebSocket autenticado de Home Assistant; así no depende de la URL retenida por el trabajador de stream en caché de HA. Tras reiniciar HA, la siguiente sesión también solicita una URL nueva. La URL solo permanece en memoria durante la sesión y no se incluye en logs. Este camino es HAP; la compatibilidad Camera/Matter del proyecto Matter All-in-One es independiente.

#### Apple Home, HomeKit Bridge y Matter

Incluye `camera.*` en **HomeKit Bridge** en modo **Accessory**, o úsala como fuente Camera.UI para el accesorio **HAP** de Matter All-in-One Chrisalvir. Para una URL nueva en cada inicio de sesión, utiliza la ruta HAP de Matter All-in-One con el comando WebSocket de Omni; HomeKit Bridge continúa consumiendo el stream estándar de Home Assistant. `switch.*_alimentar_ahora` sigue siendo el control momentáneo del comedero.

Apple Home no ofrece un selector numérico nativo para una entidad `number` de Home Assistant. Para elegir porciones desde Apple Home, crea escenas o interruptores auxiliares (por ejemplo, **Dar 1 porción**, **Dar 2 porciones**) que primero ajusten `number.*_porciones_por_comida` y luego activen `switch.*_alimentar_ahora`. Matter no añade un tipo estándar de comedero ni resuelve ese selector; para este caso HomeKit Bridge es la ruta recomendada.

> No incluyas `button.*_limpiar_tolva` en Apple Home: es una acción de mantenimiento y debe quedar disponible sólo en Home Assistant.

---

## Instalación

### Requisitos previos
- Home Assistant **2026.7.1** o superior
- HACS instalado
- Cuenta en [Tuya IoT Platform](https://iot.tuya.com/) (para importar dispositivos)

### Instalar vía HACS

1. Abre HACS en tu Home Assistant
2. Ve a **Integraciones** → menú ⋮ → **Repositorios personalizados**
3. Agrega este repositorio:
   ```
   https://github.com/Chrisalvir1/omni-tuya-local
   ```
   Categoría: `Integration`
4. Busca **Omni Tuya Local** e instala
5. **Reinicia Home Assistant**

### Agregar la integración

```
Configuración → Dispositivos y Servicios → + Agregar integración → Omni Tuya Local
```

En el formulario inicial puedes usar Tuya Cloud para elegir un dispositivo. Omni importa sus datos técnicos y normalmente solo tendrás que ingresar o confirmar la **IP local**:

| Campo | Descripción |
|---|---|
| **Región** | Región de tu cuenta Tuya: `us`, `eu`, `cn` o `in` |
| **Access ID** | API Key de tu proyecto en [Tuya IoT Platform](https://iot.tuya.com/) |
| **Access Secret** | API Secret del mismo proyecto |

> El API no controla el dispositivo. Solo extrae información. El control se hace localmente por LAN usando la IP y la local key importada.

---

## Configurar la IP de un dispositivo

Los dispositivos importados desde la nube no siempre tienen una IP estática asignada. Para asignar o actualizar la IP de un dispositivo:

1. Ve a **Configuración → Integraciones**
2. Encuentra la tarjeta de **Omni Tuya Local**
3. Haz clic en **⚙️ Configurar**
4. Selecciona el dispositivo de la lista (muestra el nombre y la IP actual)
5. Ingresa la nueva dirección IP local (ej. `192.168.1.100`)
6. Elige **Exportar como entidad** y **Tipo real del dispositivo**
6. Guarda — el motor recarga el dispositivo de inmediato

> 💡 La `local_key` NO necesitas ingresarla manualmente; se importa automáticamente desde el API de Tuya Cloud.

> ⚠️ Para que los cambios surtan efecto no necesitas reiniciar HA — el coordinator recarga automáticamente.

Si el botón **Configurar** no aparece por caché de HACS o por una instalación anterior, usa el servicio explícito:

```yaml
service: omni_tuya_local.set_device_ip
data:
  device_id: "bf1234567890abcdef"
  host: "192.168.1.105"
```

Este servicio actualiza el almacenamiento local, recarga el dispositivo y permite que sus entidades funcionen por LAN.

---

## Descubrimiento automático de IPs

Si no conoces la IP de un dispositivo, usa el servicio de escaneo de red:

```yaml
service: omni_tuya_local.scan_network
```

El motor realiza:
1. **Escucha UDP** pasiva en el puerto `6667` (broadcast Tuya)
2. **Escaneo TinyTuya** activo (5 segundos)
3. **TCP sweep** del segmento de red en el puerto `6668` (hasta /50 hilos simultáneos)

Los dispositivos encontrados se cruzan con el registro y se actualiza su IP automáticamente si el `device_id` coincide.

---

## Configuración en YAML (`configuration.yaml`)

Aunque Omni Tuya Local se gestiona principalmente mediante el flujo visual (UI) de Home Assistant, puedes configurar opciones avanzadas de diagnóstico y automatización en tus archivos YAML:

### Habilitar Registro y Diagnóstico Detallado (Logger)
Para depurar conexiones TCP directas, descubrimiento UDP y eventos de protocolo Tuya en tu archivo `configuration.yaml`:

```yaml
logger:
  default: warning
  logs:
    custom_components.omni_tuya_local: debug
    tinytuya: info
```

### Automatizaciones y Scripts con Acciones de Omni Tuya Local
En Home Assistant moderno (HA 2024.8+ y posteriores) se utiliza la clave `action:` (totalmente compatible con la sintaxis tradicional `service:`):

#### Escaneo periódico automático de IPs:
```yaml
automation:
  - alias: "Omni Tuya - Escaneo de Red Periódico"
    trigger:
      - platform: time_pattern
        hours: "/6"
    action:
      - action: omni_tuya_local.scan_network
```

#### Actualización dinámica de IP para un dispositivo:
```yaml
automation:
  - alias: "Omni Tuya - Actualizar IP de Dispositivo"
    trigger:
      - platform: state
        entity_id: binary_sensor.enchufe_sala_conectado
        to: "on"
    action:
      - action: omni_tuya_local.set_device_ip
        data:
          device_id: "bf1234567890abcdef"
          host: "192.168.1.105"
```

---

## Servicios disponibles

### `omni_tuya_local.add_device`
Agrega un dispositivo manualmente.

```yaml
service: omni_tuya_local.add_device
data:
  device_id: "bf1234567890abcdef"
  name: "Enchufe Sala"
  local_key: "abc123xyz456"
  host: "192.168.1.105"
  version: "3.3"
  domain: "switch"           # switch | light | fan | lock | cover | climate | sensor | binary_sensor | button | number | vacuum | alarm_control_panel | humidifier
  device_type: "coffee_maker" # opcional: cafetera, robot_vacuum, alarm_kit, kitchen, etc.
  product_name: "Smart Plug" # opcional
  dps_map: {}                # opcional — mapeo DPS personalizado
```

---

### `omni_tuya_local.remove_device`
Elimina un dispositivo del registro.

```yaml
service: omni_tuya_local.remove_device
data:
  device_id: "bf1234567890abcdef"
```

---

### `omni_tuya_local.set_device_ip`
Configura o actualiza la IP local de un dispositivo ya importado desde Tuya Cloud.

```yaml
service: omni_tuya_local.set_device_ip
data:
  device_id: "bf1234567890abcdef"
  host: "192.168.1.105"
```

---

### `omni_tuya_local.set_device_domain`
Cambia la plataforma donde Home Assistant expone un dispositivo.

```yaml
service: omni_tuya_local.set_device_domain
data:
  device_id: "bf1234567890abcdef"
  domain: "fan"
```

---

### `omni_tuya_local.set_device_type`
Cambia el tipo real usado para icono, modelo y semántica sin cambiar necesariamente la plataforma.

```yaml
service: omni_tuya_local.set_device_type
data:
  device_id: "bf1234567890abcdef"
  device_type: "coffee_maker"
```

---

### `omni_tuya_local.sync_cloud`
Sincroniza (importa) dispositivos desde Tuya Cloud. Útil si agregaste nuevos dispositivos a tu cuenta Tuya.

```yaml
service: omni_tuya_local.sync_cloud
data: {}
```

Si no guardaste credenciales durante la configuración inicial, puedes pasarlas en el servicio:

```yaml
service: omni_tuya_local.sync_cloud
data:
  api_key: "tu_access_id"
  api_secret: "tu_access_secret"
  region: "eu"
```

---

### `omni_tuya_local.scan_network`
Escanea la red local buscando dispositivos Tuya y actualiza sus IPs en el registro.

```yaml
service: omni_tuya_local.scan_network
```

Retorna la lista de dispositivos encontrados con su IP detectada.

---

### `omni_tuya_local.reload_devices`
Recarga todos los dispositivos en memoria (útil tras cambios manuales al almacenamiento).

```yaml
service: omni_tuya_local.reload_devices
```

---

### `omni_tuya_local.diagnostics`
Devuelve información de diagnóstico de la integración.

```yaml
service: omni_tuya_local.diagnostics
```

```json
{
  "version": "0.2.0",
  "build": "20260606.2",
  "devices": 12
}
```

---

## Cómo obtener tus credenciales Tuya

1. Ve a [iot.tuya.com](https://iot.tuya.com/) y crea una cuenta
2. Crea un nuevo proyecto en **Cloud → Development**
3. En tu proyecto copia:
   - **Access ID** → lo usas como `api_key`
   - **Access Secret** → lo usas como `api_secret`
4. En la sección **Devices** de tu proyecto, vincula tu cuenta de la app Tuya
5. Selecciona la **región** correcta (donde creaste tu cuenta Tuya)

> La región incorrecta es la causa más común de que la sincronización falle.

---

## Dispositivos gateway y sub-dispositivos

Omni Tuya Local soporta dispositivos que se conectan a través de un gateway (ej. sensores Zigbee/Z-Wave con hub Tuya).

Al agregar un sub-dispositivo, incluye estos campos adicionales:

```yaml
service: omni_tuya_local.add_device
data:
  device_id: "sub_device_id"
  name: "Sensor de puerta"
  local_key: ""               # no requerida para sub-dispositivos
  gateway_id: "gateway_device_id"
  gateway_local_key: "gateway_local_key"
  gateway_host: "192.168.1.50"
  node_id: "01"               # CID del sub-dispositivo
  domain: "sensor"
```

---

## Mapeo DPS personalizado (`dps_map`)

Si tu dispositivo tiene DPS no estándar, puedes definir un mapeo personalizado:

```yaml
service: omni_tuya_local.add_device
data:
  device_id: "bf1234567890abcdef"
  name: "Enchufe con medición"
  local_key: "abc123xyz456"
  host: "192.168.1.110"
  domain: "switch"
  dps_map:
    "1": "state"         # DPS 1 = encendido/apagado
    "18": "current"      # DPS 18 = corriente (mA)
    "19": "power"        # DPS 19 = potencia (W×10)
    "20": "voltage"      # DPS 20 = voltaje (V×10)
```

### Robot aspirador Tuya / ROPVACNIC (`sd`)

Los robots aspiradores ROPVACNIC y compatibles Tuya de categoría `sd` utilizan el perfil estándar documentado por Tuya. Omni Tuya Local expone sus comandos nativos mediante la entidad `vacuum` principal y entidades de selección dedicadas:

- `select.<robot>_modo_de_limpieza` (DPS 3): controla el modo de limpieza activo.
- `select.<robot>_control_manual` (DPS 4): permite el control direccional manual.

#### Mapeo Estándar de DPS (`sd`)

| DPS | Nombre | Función / Tipo | Valores permitidos / Relevantes |
| --- | --- | --- | --- |
| 2 | Inicio de limpieza | `power_go` (booleano) | `true` (iniciar), `false` (detener) |
| 3 | Modo de limpieza | `mode` (enum/select) | `standby`, `random`, `smart`, `wall_follow`, `spiral`, `chargego` |
| 4 | Control manual | `direction_control` (enum/select) | `forward`, `backward`, `turn_left`, `turn_right`, `stop` |
| 5 | Estado de limpieza | `status` (sensor solo lectura) | `cleaning`, `goto_charge`, `charging`, `charge_done` |
| 6 | Batería | `battery` (sensor % / `battery_level`) | 0–100 % |
| 7 | Vida del cepillo lateral | telemetría sensor (%) | 0–100 % |
| 8 | Vida del cepillo principal | telemetría sensor (%) | 0–100 % |
| 9 | Vida del filtro | telemetría sensor (%) | 0–100 % |
| 17 | Tiempo de limpieza | telemetría sensor (`min`) | minutos transcurridos |
| 18 | Fallo del robot | sensor de error | código / mapa de fallos del fabricante |

#### Comportamiento de la Entidad Vacuum y Modos

1. **Inicio y Parada**: `async_start` y `async_stop` utilizan **DPS 2** (`power_go`), nunca el DPS 1.
2. **Estado**: Se deriva prioritariamente del **DPS 5** (`status`):
   - `charge_done` y `charging` (así como `charge`, `dock`, `docked`) = **docked**.
   - `goto_charge` = **returning**.
   - `cleaning`, `smart_clean`, `wall_clean`, `spot_clean` = **cleaning**.
3. **Volver a Base**: La acción "Volver a base" envía únicamente **DPS 3 = `chargego`**. Se eliminó cualquier comando especulativo hacia DPS 101/104 para evitar comportamientos imprevistos.

#### Diferencia entre Modo de Limpieza y Control Manual

- **Modo de Limpieza (`select.<robot>_modo_de_limpieza`)**: Define el comportamiento autónomo del robot (ej. `smart`, `wall_follow`, `spiral`, `random`). Si Tuya Cloud expone un esquema de funciones del producto con opciones específicas, Omni Tuya Local las utiliza automáticamente en lugar del fallback estándar.
- **Control Manual (`select.<robot>_control_manual`)**: **No es un modo de limpieza**. Corresponde al mando direccional del DPS 4 (`forward`, `backward`, `turn_left`, `turn_right`, `stop`) para maniobrar manualmente el dispositivo.

#### Integración con HomeKit Bridge y Puentes Matter

Tanto `select.<robot>_modo_de_limpieza` como `select.<robot>_control_manual` son entidades nativas de tipo `select` en Home Assistant. Quedan 100% listos para que puentes como **HomeKit Bridge** o bridges de **Matter** (como la integración nativa de HA o add-ons de exportación a Matter) los reconozcan y mapeen directamente a selectores de modo o regletas de botones direccionales.

Si el dispositivo se agregó manualmente sin esquema cloud, se pueden declarar los valores así:

```yaml
domain: vacuum
device_type: robot_vacuum
dps_map:
  "3":
    name: "Modo de limpieza"
    options: ["standby", "random", "smart", "wall_follow", "spiral", "chargego"]
```

---

## Almacenamiento

Los dispositivos se guardan en el almacenamiento persistente de HA:

```
.storage/omni_tuya_local.devices
```

Estructura del registro por dispositivo:

```json
{
  "device_id": "bf1234567890abcdef",
  "name": "Enchufe Sala",
  "local_key": "abc123xyz456",
  "host": "192.168.1.105",
  "ip": "192.168.1.105",
  "version": "3.3",
  "domain": "switch",
  "product_name": "Smart Plug",
  "device_type": "outlet",
  "area_id": null,
  "enabled": true,
  "poll_interval": 15,
  "dps_map": {},
  "gateway_id": "",
  "node_id": "",
  "gateway_host": "",
  "gateway_local_key": ""
}
```

---

## Migración desde OmniCore

Si usabas dispositivos Tuya en OmniCore (con el motor `omni-tuya.py`), puedes migrarlos usando el servicio `add_device` con los datos de cada dispositivo de tu base de datos `tuya.sqlite`.

Los campos son compatibles: `device_id`, `name`, `local_key`, `ip` → `host`, `version`, `domain` y `device_type`.

---

## Lo que NO incluye esta integración

| Función | Dónde encontrarla |
|---|---|
| Matter bridge | Integración Matter nativa de HA |
| HomeKit bridge | Integración HomeKit de HA |
| OmniCore runtime | [SMART HOME EXTREME / OmniCore] |
| Homebridge | Plugin homebridge-omni-tuya |
| Panel web OmniCore | OmniCore / omni_web |

---

## Versiones

| Versión | Cambios |
|---|---|
| **1.12.3** | **Actualización de dependencias y flujo CI**. Bumps de CI (`ruff 0.17.4`, `HAP-python 5.1.0`), robustez en la acción de release y confirmación de seguridad para TinyTuya 1.20.0 con 0 CVEs. |
| **1.12.2** | **WebRTC transitorio para cámaras Tuya**. Comando websocket de admin para negociación WebRTC y talkback de comederos/cámaras para Matter All-in-One. |
| **1.12.1** | **Compatibilidad RVC y filtrado estricto LAN**. Soporte para Robotina RVC, exclusión de IPs públicas de Tuya Cloud y retención de IPv4 privadas. |
| **1.12.0** | **Plataforma Valve y telemetría avanzada**. Adición de soporte para válvulas de gas/agua, esquemas de potencia y factor de potencia, y perfiles multicanal. |
| **0.5.61** | **Soporte completo ROPVACNIC / Tuya categoría `sd` (Robot Aspirador)**. Mapeo nativo de DPS (DPS 2 `power_go`, DPS 3 `mode`, DPS 4 `direction_control`, DPS 5 `status`, DPS 6 batería, DPS 7/8/9 vida de cepillos/filtro, DPS 17 tiempo de limpieza, DPS 18 fallo). Entidades `select.<robot>_modo_de_limpieza` y `select.<robot>_control_manual` creadas automáticamente y listas para HomeKit Bridge o puentes Matter. Derivación de estado desde DPS 5 y eliminación de comandos especulativos. |
| **0.5.24** | **Perfil seguro para comederos Tuya con cámara**. Importa el esquema oficial de funciones del producto para usar el DP numérico de alimentación manual, conserva la cantidad de porciones tras reinicios/redescubrimiento/cambio de IP y sólo expone `Limpiar tolva` cuando el producto declara ese comando. |
| **0.5.23** | **Mejora en detección dinámica de dimmers**. Corrige el DPS de brillo cuando un dimmer usa el DPS `2` para intensidad y evita modificar por error el límite mínimo de atenuación. |
| **0.5.0** | **Mejoras en Sincronización Cloud y Flujo de Configuración**. Ahora puedes importar de forma masiva todos tus dispositivos Tuya de una sola vez durante la configuración inicial. Se agregó una nueva opción maestra para "Actualizar Credenciales de la Nube (API Key/Secret)", permitiéndote renovar tu suscripción de Tuya sin tener que reinstalar la integración. También se añadió un botón global "Sincronizar Nube" en la interfaz para descargar nuevos dispositivos y actualizar sus nombres de manera automática sin sobreescribir la configuración local. |
| **0.4.4** | **Estabilidad de Polling y Timeout LAN**. Se incrementaron los tiempos de espera a 5.0s y reintentos a 3 para dispositivos lentos (chips baratos Tuya) con pings mayores a 300ms. Se forzó `ConnectionError` en caso de respuestas nulas para gatillar reintentos automáticos, evitando que el dispositivo pase falsamente a estado 'no disponible'. |
| **0.4.3** | **Auto-recuperación de Versión del Protocolo**. El listener de red UDP ahora detecta y actualiza automáticamente la versión de protocolo local (ej. de 3.3 a 3.4/3.5) de tus dispositivos Tuya en caliente. También se corrigió un problema donde los cambios de versión en la base de datos no forzaban la reconstrucción del cliente local de comunicación de tinytuya. |
| **0.4.2** | **Ajustes de Conectividad LAN**. Deshabilitados los sockets persistentes por defecto y aumentado el timeout a `5.0s` con `3` reintentos. Esto soluciona problemas donde apagadores y bombillas lentas o con baja señal de red local (Wi-Fi) se quedaban bloqueados o se mostraban "No disponibles" (en gris). |
| **0.4.1** | **Hotfixes de Estabilidad para HA 2026.6.1**. Solucionado error de inicialización en la plataforma de iluminación (`light`) debido a la deprecación completa de mireds (`ATTR_COLOR_TEMP`) en HA, migrándola a Kelvin (`color_temp_kelvin`). Corregido error en sensores binarios (`binary_sensor`) debido a la asignación incorrecta del device class `CARBON_MONOXIDE` en lugar del oficial `CO`. |
| **0.4.0** | **Edición HA 2026.6.1**. Soporte de sockets LAN persistentes, ejecución en paralelo para evitar latencia de Siri/HomeKit, autodescubrimiento UDP en segundo plano, soporte de cambio de nombre de dispositivo en UI (Options Flow) que actualiza todas sus entidades automáticamente, y asignación de unique_id basada en hardware para estabilidad con HomeKit Bridge. |
| **0.2.2** | Conserva protocolo 3.4 cuando el probe LAN falla y mejora entidades de interruptores/luces por DPS |
| **0.2.1** | El alta por dispositivo ya no se bloquea si la prueba LAN inmediata falla; la API importa metadata y la IP se guarda para que el coordinator controle localmente |
| **0.2.0** | Flujo por dispositivo, sin hub legado visible, más plataformas (`fan`, `binary_sensor`, `button`, `number`, `vacuum`, `alarm_control_panel`, `humidifier`) y tipos reales como cafetera, cocina, robot aspirador, kit de alarma, sensores y electrodomésticos |
| **0.1.9** | La entidad editable `Dirección IP` ahora es visible como control normal del dispositivo |
| **0.1.8** | Servicio `set_device_ip`, versión/tag/release para HACS y documentación de configuración local |
| **0.1.7** | Entidad `text` editable para IP desde la página del dispositivo |
| **0.1.6** | OptionsFlow para editar IP por dispositivo, logo PNG real, traducciones |
| **0.1.5** | Logo OMNI-TUYA, hacs.json con URL de logo |
| **0.1.4** | OptionsFlow inicial (multi-paso), icon.png |
| **0.1.3** | Sincronización automática de dispositivos en setup |
| **0.1.2** | Fix brightness import HA 2026, metadatos de build |
| **0.1.1** | Lanzamiento inicial HACS |

---

## Licencia

MIT — úsalo, modifícalo y distribúyelo libremente.

---

<p align="center">
  Hecho con ❤️ para <strong>Omni Smart Home</strong> · Innovación Conectada
</p>
# Capacidades de esta rama de Fase 2

- Valve nativa: requiere que el dispositivo esté clasificado explícitamente con el dominio `valve` y que el estado DPS sea confirmado por la integración de Tuya o por un mapeo manual `device_class: valve`. No se elige ningún DPS por número.
- Medición avanzada: potencia reactiva/aparente, frecuencia y factor de potencia se exponen solo cuando la función del producto declara el código correspondiente y el dispositivo entrega un valor numérico. Las escalas se toman del esquema DPS explícito.
- Validación Core: `.github/workflows/core-valve.yml` comprueba la plataforma Valve contra Home Assistant Core 2026.10.0 y Python 3.14.2.

## Recuperación y errores de control LAN

Las órdenes rechazadas o sin respuesta generan un error en Home Assistant y conservan el último estado conocido. Se programa una lectura posterior para reconciliar el estado; una respuesta aceptada no garantiza la acción física. Las lecturas y escrituras del mismo dispositivo se serializan para evitar conflictos de socket.

Diagnóstico y pruebas: [recuperación de comandos](docs/COMMAND_RECOVERY_2026_10_11.md).
