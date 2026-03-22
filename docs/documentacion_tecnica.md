# Documentación técnica

## 1. Objetivo del proyecto

Desarrollar un demonio de monitoreo para Linux/Ubuntu capaz de:

- supervisar CPU, memoria y disco
- leer parámetros desde un archivo de configuración externo
- registrar eventos y alertas en logs
- ejecutarse como servicio del sistema usando `systemd`
- recargar configuración con `SIGHUP`
- finalizar ordenadamente con `SIGTERM` y `SIGINT`

## 2. Lenguaje elegido

Se eligió **Python 3** por las siguientes razones:

1. Mayor claridad del código frente a Bash.
2. Mejor manejo de señales del sistema.
3. Uso de librerías estándar y del paquete `psutil` para obtener métricas de manera confiable.
4. Mayor facilidad para separar lógica, configuración y registro de eventos.

## 3. Estructura del proyecto

```text
monitord/
├── README.md
├── config/
│   └── config.conf
├── docs/
│   ├── documentacion_tecnica.md
│   └── manual_usuario.md
├── logs/
├── scripts/
│   ├── install.sh
│   └── uninstall.sh
├── src/
│   └── monitord.py
└── systemd/
    └── monitord.service
```

### Descripción de componentes

- `src/monitord.py`: implementa el daemon y toda la lógica de monitoreo.
- `config/config.conf`: contiene parámetros externos editables por el usuario.
- `systemd/monitord.service`: define cómo `systemd` administra el servicio.
- `scripts/install.sh`: instala dependencias, crea usuario dedicado, copia archivos y arranca el servicio.
- `scripts/uninstall.sh`: elimina servicio, archivos y usuario dedicado.
- `docs/`: documentación funcional y técnica.

## 4. Diseño del código

El archivo `monitord.py` se divide conceptualmente en los siguientes bloques:

### 4.1 Clase `Config`

Se utiliza un `dataclass` para agrupar la configuración cargada desde archivo:

- `intervalo_segundos`
- `umbral_cpu`
- `umbral_mem`
- `umbral_disco`
- `particion_disco`
- `alerta_email`
- `cooldown_minutos`

Esto mejora la legibilidad y evita el uso excesivo de variables sueltas.

### 4.2 Clase `MonitorDaemon`

Contiene la lógica principal del sistema:

- carga y validación de configuración
- configuración del logger
- captura y manejo de señales
- lectura de métricas
- evaluación de alertas
- envío opcional de correo
- ciclo principal del daemon

### 4.3 Lectura de configuración

La configuración se almacena en un archivo plano con formato `clave=valor`. Se decidió este enfoque porque:

- es simple de editar manualmente
- no requiere dependencias extra
- es suficiente para el alcance del proyecto

Se ignoran líneas vacías y comentarios.

### 4.4 Obtención de métricas

Se usa `psutil` para CPU y memoria, y `shutil.disk_usage()` para disco:

- CPU: `psutil.cpu_percent(interval=1)`
- Memoria: `psutil.virtual_memory().percent`
- Disco: `shutil.disk_usage(particion)`

### 4.5 Sistema de alertas

Cuando una métrica supera su umbral:

1. se registra una advertencia en el log
2. si hay correo configurado, se intenta enviar una notificación
3. se actualiza el tiempo de la última alerta

Para evitar spam, se implementó `cooldown_minutos`, que impide repetir una alerta de la misma métrica antes de que pase el tiempo configurado.

### 4.6 Manejo de señales

Se implementaron tres señales:

- `SIGHUP`: marca una recarga de configuración
- `SIGTERM`: indica cierre ordenado del servicio
- `SIGINT`: permite detenerlo manualmente con `Ctrl + C`

Durante la ejecución se usa una bandera (`reload_requested`) para recargar la configuración sin finalizar el proceso.

## 5. Integración con `systemd`

El archivo `systemd/monitord.service` permite que el demonio sea gestionado como servicio del sistema.

### Directivas utilizadas y explicación

#### `Description`
Describe brevemente el propósito del servicio.

#### `After=network.target`
Indica que el servicio debe iniciarse después de que la red esté disponible a nivel básico. En este proyecto es útil porque las alertas por correo podrían depender de conectividad.

#### `Type=simple`
Se usa porque el proceso principal se ejecuta en primer plano y `systemd` puede controlarlo directamente.

#### `User=monitord` y `Group=monitord`
Fuerzan la ejecución con un usuario dedicado sin privilegios administrativos, mejorando la seguridad.

#### `Environment=PYTHONUNBUFFERED=1`
Evita el buffering de salida en Python, lo que permite que los logs aparezcan inmediatamente en `journalctl`.

#### `ExecStart`
Define el comando que inicia el daemon con el archivo de configuración y log instalados en el sistema.

#### `ExecReload`
Ejecuta `kill -HUP $MAINPID` para enviar la señal `SIGHUP` al proceso principal y recargar configuración sin reiniciar el servicio.

#### `Restart=on-failure`
Hace que `systemd` intente reiniciar el servicio solo cuando termina por error.

#### `RestartSec=5`
Espera 5 segundos antes de intentar un reinicio.

#### `NoNewPrivileges=true`
Impide que el proceso o sus hijos adquieran privilegios adicionales.

#### `PrivateTmp=true`
Asigna un espacio temporal privado al servicio.

#### `ProtectSystem=full`
Monta partes críticas del sistema como solo lectura para el servicio.

#### `ProtectHome=true`
Restringe acceso a directorios personales de usuarios.

#### `ReadWritePaths=/var/log/monitord`
Permite escritura solamente en el directorio de logs definido para el servicio.

#### `StandardOutput=journal` y `StandardError=journal`
Redirigen la salida y errores al journal de `systemd`, facilitando la depuración.

#### `WantedBy=multi-user.target`
Permite habilitar el servicio para que arranque automáticamente en el modo multiusuario del sistema.

## 6. Consideraciones de seguridad

Se aplicaron las siguientes medidas:

1. **Usuario dedicado**: el servicio corre como `monitord`, no como `root`.
2. **Shell bloqueado**: el usuario se crea con `/usr/sbin/nologin`.
3. **Permisos mínimos**:
   - lectura del archivo `/etc/monitord/config.conf`
   - escritura en `/var/log/monitord`
4. **Hardening en `systemd`** mediante `NoNewPrivileges`, `ProtectSystem`, `ProtectHome` y `PrivateTmp`.

## 7. Logging y rotación de logs

El proyecto usa el módulo `logging` de Python para registrar:

- inicio del servicio
- carga o recarga de configuración
- métricas periódicas
- alertas
- errores
- cierre ordenado

Los logs se escriben en:

```text
/var/log/monitord/monitord.log
```

Como mejora recomendada, se debe configurar `logrotate`. Un ejemplo de configuración sería:

```conf
/var/log/monitord/monitord.log {
    weekly
    rotate 4
    compress
    missingok
    notifempty
    copytruncate
}
```

## 8. Problemas encontrados y soluciones

### Problema 1: permisos del archivo de configuración

Al instalar el servicio, el archivo `/etc/monitord/config.conf` había quedado con propietario y grupo `root:root` y permisos `640`. Como el servicio se ejecuta con el usuario `monitord`, el proceso no podía leerlo y fallaba con:

```text
PermissionError: [Errno 13] Permission denied: '/etc/monitord/config.conf'
```

**Solución:**
Se ajustó la instalación para dejar el archivo con:

- propietario: `root`
- grupo: `monitord`
- permisos: `640`

De esta forma, el archivo sigue protegido, pero el servicio puede leerlo.

### Problema 2: integración de portapapeles en máquina virtual

Durante las pruebas en Ubuntu Server virtualizado, la consola inicial no facilitaba el pegado de comandos largos.

**Solución:**
Se usó una sesión SSH desde macOS hacia la máquina virtual, lo que simplificó la administración y las pruebas.

## 9. Flujo de instalación

El script `install.sh` realiza el siguiente proceso:

1. valida que se ejecute con `sudo`
2. instala dependencias (`python3`, `python3-psutil`, `mailutils`)
3. crea el usuario `monitord`
4. copia el script principal a `/usr/local/bin/`
5. copia la configuración a `/etc/monitord/`
6. crea el directorio de logs `/var/log/monitord/`
7. instala la unidad `systemd`
8. recarga `systemd`
9. habilita e inicia el servicio

## 10. Flujo de desinstalación

El script `uninstall.sh`:

1. detiene el servicio
2. lo deshabilita
3. elimina la unidad `systemd`
4. elimina binario, configuración y logs
5. elimina el usuario `monitord`

## 11. Pruebas realizadas

### 11.1 Ejecución manual

Se ejecutó el script directamente con:

```bash
python3 src/monitord.py
```

Resultado esperado:

- lectura correcta del archivo de configuración
- impresión de métricas en consola
- generación de logs
- cierre limpio con `Ctrl + C`

### 11.2 Alertas por umbral bajo

Se bajaron temporalmente los umbrales para provocar alertas inmediatas.

Resultado esperado:

- mensajes `WARNING` en log
- control de repetición mediante `cooldown`

### 11.3 Servicio `systemd`

Se probaron los comandos:

```bash
sudo systemctl start monitord
sudo systemctl status monitord
sudo systemctl reload monitord
sudo systemctl stop monitord
```

Resultado esperado:

- servicio en estado `active (running)`
- recarga correcta con `SIGHUP`
- cierre limpio con `SIGTERM`

### 11.4 Recarga de configuración en caliente

Se modificó `intervalo_segundos` en `/etc/monitord/config.conf` y luego se ejecutó:

```bash
sudo systemctl reload monitord
```

Resultado esperado:

- aparición en logs de `Señal SIGHUP recibida`
- recarga de configuración sin reiniciar el proceso

## 12. Conclusiones

El proyecto cumple con los objetivos planteados:

- usa un demonio implementado en Python
- carga configuración externa
- registra logs de actividad y alertas
- se integra correctamente con `systemd`
- ejecuta el servicio con un usuario dedicado sin privilegios
- soporta recarga de configuración y cierre ordenado mediante señales

Además, la estructura del repositorio facilita tanto la instalación como la revisión académica del proyecto.
