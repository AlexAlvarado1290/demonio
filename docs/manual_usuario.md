# Manual de usuario

## 1. Descripción general

`monitord` es un demonio de monitoreo para Linux que verifica periódicamente el uso de CPU, memoria y disco. Cuando una métrica supera el umbral configurado, registra una alerta en el log y opcionalmente puede enviar un correo electrónico.

## 2. Requisitos

- Ubuntu/Linux con `systemd`
- Acceso de administrador para instalar el servicio
- Python 3

## 3. Instalación

Ubíquese en la raíz del proyecto y ejecute:

```bash
chmod +x scripts/install.sh scripts/uninstall.sh
sudo ./scripts/install.sh
```

Este script realiza lo siguiente:

1. Instala dependencias.
2. Crea el usuario del sistema `monitord`.
3. Copia el script principal a `/usr/local/bin/monitord.py`.
4. Copia la configuración a `/etc/monitord/config.conf`.
5. Instala la unidad `systemd` en `/etc/systemd/system/monitord.service`.
6. Habilita e inicia el servicio.

## 4. Archivo de configuración

Ruta del archivo:

```text
/etc/monitord/config.conf
```

Ejemplo:

```ini
intervalo_segundos=60
umbral_cpu=90
umbral_mem=90
umbral_disco=90
particion_disco=/
alerta_email=none
cooldown_minutos=30
```

### Explicación de parámetros

- `intervalo_segundos`: intervalo entre mediciones.
- `umbral_cpu`: porcentaje máximo permitido de CPU antes de generar alerta.
- `umbral_mem`: porcentaje máximo permitido de memoria antes de generar alerta.
- `umbral_disco`: porcentaje máximo permitido de uso de disco antes de generar alerta.
- `particion_disco`: partición que será monitoreada, por ejemplo `/`.
- `alerta_email`: correo destinatario de alertas. Si se coloca `none`, no se envían correos.
- `cooldown_minutos`: evita repetir continuamente la misma alerta en un periodo corto.

## 5. Administración del servicio

### Iniciar

```bash
sudo systemctl start monitord
```

### Detener

```bash
sudo systemctl stop monitord
```

### Reiniciar

```bash
sudo systemctl restart monitord
```

### Recargar configuración sin detener el proceso

```bash
sudo systemctl reload monitord
```

### Ver estado

```bash
sudo systemctl status monitord
```

## 6. Ver logs

### Logs del servicio mediante `journalctl`

```bash
journalctl -u monitord -f
```

### Log persistente del archivo

```bash
sudo tail -f /var/log/monitord/monitord.log
```

## 7. Cambio de configuración en caliente

1. Editar el archivo:

```bash
sudo nano /etc/monitord/config.conf
```

2. Aplicar cambios sin detener el servicio:

```bash
sudo systemctl reload monitord
```

3. Verificar que la configuración fue recargada:

```bash
journalctl -u monitord -n 20 --no-pager
```

## 8. Desinstalación

```bash
sudo ./scripts/uninstall.sh
```

La desinstalación elimina:

- la unidad `systemd`
- el binario del demonio
- el archivo de configuración
- el directorio de logs
- el usuario del sistema `monitord`

## 9. Ejecución manual para pruebas

Sin instalar el servicio, el script puede ejecutarse desde la raíz del repositorio:

```bash
python3 src/monitord.py
```

En este modo utiliza por defecto:

- `config/config.conf`
- `logs/monitord.log`

## 10. Prueba básica de alertas

Para verificar rápidamente el funcionamiento, edite temporalmente `config.conf` y use valores bajos como:

```ini
intervalo_segundos=10
umbral_cpu=1
umbral_mem=1
umbral_disco=1
particion_disco=/
alerta_email=none
cooldown_minutos=1
```

Luego recargue el servicio:

```bash
sudo systemctl reload monitord
```

Esto provocará alertas casi de inmediato y permitirá comprobar el registro en logs.
