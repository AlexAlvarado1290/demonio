#!/usr/bin/env python3
"""monitord

Daemon de monitoreo de CPU, memoria y disco para Ubuntu/Linux.

Características principales:
- Carga configuración desde archivo externo.
- Registra eventos en archivo de log y salida estándar.
- Soporta recarga de configuración con SIGHUP.
- Soporta cierre ordenado con SIGTERM y SIGINT.
- Puede enviar alertas por correo con el comando `mail`.
"""

from __future__ import annotations

import argparse
import logging
import os
import shutil
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict

import psutil


@dataclass
class Config:
    intervalo_segundos: int = 60
    umbral_cpu: float = 90.0
    umbral_mem: float = 90.0
    umbral_disco: float = 90.0
    particion_disco: str = "/"
    alerta_email: str = "none"
    cooldown_minutos: int = 30


class MonitorDaemon:
    def __init__(self, config_path: str, log_file: str) -> None:
        self.config_path = config_path
        self.log_file = log_file
        self.running = True
        self.reload_requested = False
        self.config = Config()
        self.last_alert_time: Dict[str, float] = {
            "cpu": 0.0,
            "mem": 0.0,
            "disk": 0.0,
        }

        self._setup_logging()
        self.load_config()

    def _setup_logging(self) -> None:
        log_path = Path(self.log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)

        formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
        logger = logging.getLogger()
        logger.setLevel(logging.INFO)
        logger.handlers.clear()

        file_handler = logging.FileHandler(log_path)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

        stream_handler = logging.StreamHandler(sys.stdout)
        stream_handler.setFormatter(formatter)
        logger.addHandler(stream_handler)

    def load_config(self) -> None:
        try:
            data = self._parse_config_file(self.config_path)
            self.config = Config(
                intervalo_segundos=max(1, int(data.get("intervalo_segundos", 60))),
                umbral_cpu=float(data.get("umbral_cpu", 90)),
                umbral_mem=float(data.get("umbral_mem", 90)),
                umbral_disco=float(data.get("umbral_disco", 90)),
                particion_disco=data.get("particion_disco", "/"),
                alerta_email=data.get("alerta_email", "none").strip(),
                cooldown_minutos=max(0, int(data.get("cooldown_minutos", 30))),
            )
            logging.info("Configuración cargada desde %s", self.config_path)
            logging.info(
                (
                    "intervalo=%ss cpu=%.1f mem=%.1f disco=%.1f "
                    "particion=%s email=%s cooldown=%sm"
                ),
                self.config.intervalo_segundos,
                self.config.umbral_cpu,
                self.config.umbral_mem,
                self.config.umbral_disco,
                self.config.particion_disco,
                self.config.alerta_email,
                self.config.cooldown_minutos,
            )
        except Exception as exc:
            logging.error("Error cargando configuración: %s", exc)
            raise

    @staticmethod
    def _parse_config_file(path: str) -> Dict[str, str]:
        config_path = Path(path)
        if not config_path.exists():
            raise FileNotFoundError(f"No existe el archivo de configuración: {path}")

        parsed: Dict[str, str] = {}
        with config_path.open("r", encoding="utf-8") as file:
            for line_num, raw_line in enumerate(file, start=1):
                line = raw_line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" not in line:
                    raise ValueError(
                        f"Línea inválida en config ({line_num}): {raw_line.rstrip()}"
                    )
                key, value = line.split("=", 1)
                parsed[key.strip()] = value.strip()

        return parsed

    def handle_sighup(self, signum, frame) -> None:  # type: ignore[no-untyped-def]
        logging.info("Señal SIGHUP recibida. Se recargará la configuración.")
        self.reload_requested = True

    def handle_sigterm(self, signum, frame) -> None:  # type: ignore[no-untyped-def]
        logging.info("Señal de terminación recibida (%s). Cerrando monitord...", signum)
        self.running = False

    def send_email_alert(self, subject: str, body: str) -> None:
        if self.config.alerta_email.lower() == "none":
            logging.info("Alerta por correo omitida: alerta_email=none")
            return

        try:
            subprocess.run(
                ["mail", "-s", subject, self.config.alerta_email],
                input=body,
                text=True,
                check=True,
            )
            logging.info("Correo de alerta enviado a %s", self.config.alerta_email)
        except Exception as exc:
            logging.error("No se pudo enviar correo de alerta: %s", exc)

    def _is_in_cooldown(self, metric: str) -> bool:
        cooldown_seconds = self.config.cooldown_minutos * 60
        if cooldown_seconds <= 0:
            return False
        return (time.time() - self.last_alert_time[metric]) < cooldown_seconds

    def _mark_alert_sent(self, metric: str) -> None:
        self.last_alert_time[metric] = time.time()

    def check_metrics(self) -> None:
        cpu_percent = psutil.cpu_percent(interval=1)
        mem_percent = psutil.virtual_memory().percent

        try:
            usage = shutil.disk_usage(self.config.particion_disco)
            disk_percent = (usage.used / usage.total) * 100
        except FileNotFoundError:
            logging.error("La partición configurada no existe: %s", self.config.particion_disco)
            disk_percent = 0.0

        logging.info(
            "Métricas | CPU: %.2f%% | MEM: %.2f%% | DISCO(%s): %.2f%%",
            cpu_percent,
            mem_percent,
            self.config.particion_disco,
            disk_percent,
        )

        self._evaluate_alert("cpu", cpu_percent, self.config.umbral_cpu)
        self._evaluate_alert("mem", mem_percent, self.config.umbral_mem)
        self._evaluate_alert("disk", disk_percent, self.config.umbral_disco)

    def _evaluate_alert(self, metric: str, value: float, threshold: float) -> None:
        if value < threshold:
            return

        if self._is_in_cooldown(metric):
            logging.warning(
                "ALERTA %s omitida por cooldown. Valor actual: %.2f%%, umbral: %.2f%%",
                metric.upper(),
                value,
                threshold,
            )
            return

        message = (
            f"ALERTA {metric.upper()}: valor actual {value:.2f}% "
            f"supera el umbral configurado {threshold:.2f}%"
        )

        logging.warning(message)
        self.send_email_alert(
            subject=f"[monitord] Alerta {metric.upper()}",
            body=message,
        )
        self._mark_alert_sent(metric)

    def run(self) -> None:
        logging.info("monitord iniciado correctamente.")
        while self.running:
            try:
                if self.reload_requested:
                    self.load_config()
                    self.reload_requested = False

                self.check_metrics()

                sleep_seconds = max(1, self.config.intervalo_segundos)
                for _ in range(sleep_seconds):
                    if not self.running or self.reload_requested:
                        break
                    time.sleep(1)

            except Exception as exc:
                logging.exception("Error en el ciclo principal: %s", exc)
                time.sleep(5)

        logging.info("monitord finalizado limpiamente.")


def default_paths() -> tuple[str, str]:
    repo_root = Path(__file__).resolve().parent.parent
    config_path = repo_root / "config" / "config.conf"
    log_path = repo_root / "logs" / "monitord.log"
    return str(config_path), str(log_path)


def parse_args() -> argparse.Namespace:
    default_config, default_log = default_paths()

    parser = argparse.ArgumentParser(
        description="Daemon de monitoreo de CPU, memoria y disco."
    )
    parser.add_argument(
        "--config",
        default=os.environ.get("MONITORD_CONFIG", default_config),
        help="Ruta del archivo de configuración.",
    )
    parser.add_argument(
        "--log-file",
        default=os.environ.get("MONITORD_LOG_FILE", default_log),
        help="Ruta del archivo de log.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    daemon = MonitorDaemon(config_path=args.config, log_file=args.log_file)

    signal.signal(signal.SIGHUP, daemon.handle_sighup)
    signal.signal(signal.SIGTERM, daemon.handle_sigterm)
    signal.signal(signal.SIGINT, daemon.handle_sigterm)

    daemon.run()


if __name__ == "__main__":
    main()
