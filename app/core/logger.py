import json
import logging
import os
from datetime import datetime, timezone, timedelta
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

import colorlog
from dotenv import load_dotenv


class SafeFormatterMixin:
    def _safe_format(self, record):
        if record.args:
            try:
                record.msg = record.msg % record.args
                record.args = ()
            except Exception:
                pass


class JSONFormatter(logging.Formatter):
    def format(self, record):
        if record.name.startswith("uvicorn.error"):
            record.name = "uvicorn"

        log_record = {
            "timestamp": datetime.fromtimestamp(
                record.created, tz=timezone.utc
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "file": record.pathname,
            "line": record.lineno,
        }

        if record.exc_info:
            log_record["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_record)


class SafeJsonFormatter(SafeFormatterMixin, JSONFormatter):
    def format(self, record):
        self._safe_format(record)
        return super().format(record)


class SafeColoredFormatter(SafeFormatterMixin, colorlog.ColoredFormatter):
    def format(self, record):
        self._safe_format(record)
        return super().format(record)


class LoggerManager:
    def __init__(self, env_path: str = ". env"):
        load_dotenv(env_path)

        self.log_level = os.getenv("LOG_LEVEL", "DEBUG").upper()
        self.base_log_file = os.getenv("LOG_FILE", "dyno.log")
        self.max_bytes = int(os.getenv("LOG_MAX_BYTES", 10 * 1024 * 1024))
        self.backup_count = int(os.getenv("LOG_BACKUP_COUNT", 5))
        self.retention_days = int(os.getenv("LOG_RETENTION_DAYS", 14))

        self._cleanup_old_logs()

    def _get_log_level(self):
        return getattr(logging, self.log_level, logging.INFO)

    def get_handlers(self, name: Optional[str] = None, propagate: bool = False):
        logger = self.get_logger(name)
        return logger.handlers

    def get_logger(self, name: Optional[str] = None, propagate: bool = False):
        logger = logging.getLogger(name)
        logger.setLevel(self._get_log_level())
        logger.propagate = propagate

        # Prevent duplicate handlers
        if logger.handlers:
            return logger

        # Normalise uvicorn loggers
        if name and name.startswith("uvicorn"):
            name = "uvicorn"

        log_file_path = self._build_log_path(name or "app")
        log_file_path.parent.mkdir(parents=True, exist_ok=True)

        console_formatter = SafeColoredFormatter(
            "%(log_color)s%(levelname)s:%(reset)s "
            "[%(asctime)s][%(name)s][%(funcName)s][%(lineno)d]: %(message)s",
            log_colors={
                "DEBUG": "cyan",
                "INFO": "green",
                "WARNING": "yellow",
                "ERROR": "red",
                "CRITICAL": "red,bg_white",
            },
        )

        file_handler = RotatingFileHandler(
            log_file_path,
            maxBytes=self.max_bytes,
            backupCount=self.backup_count,
            encoding="utf-8",
        )
        file_handler.setFormatter(SafeJsonFormatter())

        console_handler = logging.StreamHandler()
        console_handler.setFormatter(console_formatter)

        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

        return logger

    def _build_log_path(self, name: str) -> Path:
        base = Path(self.base_log_file)
        new_name = f"{base.stem}_{name}{base.suffix}"
        return base.parent / new_name

    def _cleanup_old_logs(self):
        base = Path(self.base_log_file)
        log_dir = base.parent if base.parent != Path("") else Path(".")

        cutoff_date = datetime.now() - timedelta(days=self.retention_days)

        for file in log_dir.glob(f"{base.stem}*{base.suffix}"):
            try:
                file_mtime = datetime.fromtimestamp(file.stat().st_mtime)
                if file_mtime < cutoff_date:
                    file.unlink()
            except Exception:
                pass
