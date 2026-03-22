# monitord

Daemon de monitoreo para Linux/Ubuntu que supervisa el uso de CPU, memoria y disco, registra eventos en log, permite recargar configuración con `SIGHUP` y se integra con `systemd` para ejecutarse como servicio del sistema.

## Entregables incluidos

- `src/monitord.py`: script principal del demonio.
- `systemd/monitord.service`: unidad `systemd`.
- `config/config.conf`: configuración de ejemplo.
- `scripts/install.sh`: instalación automática.
- `scripts/uninstall.sh`: desinstalación automática.
- `docs/manual_usuario.md`: guía de uso.
- `docs/documentacion_tecnica.md`: explicación técnica y decisiones de diseño.

## Requisitos

- Ubuntu o distribución Linux con `systemd`
- Python 3
- Paquete `python3-psutil`
- Permisos de administrador para instalar el servicio

> El script `scripts/install.sh` instala automáticamente las dependencias necesarias.

## Estructura del proyecto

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

## Instalación rápida

Desde la raíz del repositorio:

```bash
chmod +x scripts/install.sh scripts/uninstall.sh
sudo ./scripts/install.sh
```

## Comandos principales

Iniciar servicio:

```bash
sudo systemctl start monitord
```

Detener servicio:

```bash
sudo systemctl stop monitord
```

Reiniciar servicio:

```bash
sudo systemctl restart monitord
```

Recargar configuración sin detener el servicio:

```bash
sudo systemctl reload monitord
```

Ver estado:

```bash
sudo systemctl status monitord
```

Ver logs con `journalctl`:

```bash
journalctl -u monitord -f
```

Ver log de archivo:

```bash
sudo tail -f /var/log/monitord/monitord.log
```

## Configuración

El archivo de configuración instalado queda en:

```text
/etc/monitord/config.conf
```

Parámetros disponibles:

- `intervalo_segundos`: frecuencia de monitoreo.
- `umbral_cpu`: porcentaje de CPU que dispara alerta.
- `umbral_mem`: porcentaje de memoria que dispara alerta.
- `umbral_disco`: porcentaje de uso de disco que dispara alerta.
- `particion_disco`: partición a monitorear.
- `alerta_email`: correo receptor de alertas. Use `none` para desactivar.
- `cooldown_minutos`: tiempo de espera para evitar alertas repetidas.

## Desinstalación

```bash
sudo ./scripts/uninstall.sh
```

## Ejecución manual para pruebas

Desde la raíz del repositorio:

```bash
python3 src/monitord.py
```

En este modo, el script toma por defecto:

- `config/config.conf`
- `logs/monitord.log`

## Evidencias sugeridas

- `sudo systemctl status monitord`
- `journalctl -u monitord -n 20 --no-pager`
- `sudo systemctl reload monitord`
- `sudo systemctl stop monitord`

## Documentación adicional

- [Manual de usuario](docs/manual_usuario.md)
- [Documentación técnica](docs/documentacion_tecnica.md)
