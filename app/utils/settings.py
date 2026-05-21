import re
from pathlib import Path
from typing import Any, Dict

import toml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.logger import LoggerManager
from models.config import ServerConfig, LogConfig

logger_manager = LoggerManager()
logger = logger_manager.get_logger(__name__)

ENV_PATTERN = re.compile(r"\$\{([^}:]+)(?::([^}]+))?\}")


def resolve_env_var(value: Any) -> Any:
    """
    Resolves environment variables in a given value.

    1. Matches ${VAR} and ${VAR:DEFAULT} patterns.
    2. Replaces matched variables with their corresponding environment variables or default values.
    3. Recursively resolves nested values.
    """
    if isinstance(value, str):
        matches = ENV_PATTERN.findall(value)

        for var, default in matches:
            if default is not None:
                env_val = default
                logger.debug(f"Using default value for {var}: {env_val}")
            else:
                raise ValueError(f"Environment variable {var} is not set and no default provided")

            value = value.replace(f"${{{var}{':' + default if default else ''}}}", env_val)

        return value
    elif isinstance(value, dict):
        return {k: resolve_env_var(v) for k, v in value.items()}
    elif isinstance(value, list):
        return [resolve_env_var(item) for item in value]

    return value


class GlobalSettings(BaseSettings):
    host: str = Field(default="0.0.0.0", validation_alias="HOST")
    port: int = Field(default=8000, validation_alias="PORT")
    log_level: str = Field(default="info", validation_alias="LOG_LEVEL")
    uvicorn_reload: bool = Field(default=True, validation_alias="UVICORN_RELOAD")
    uvicorn_log_level: str = Field(default="info", validation_alias="UVICORN_LOG_LEVEL")

    # Log settings
    log_file: str = Field(default="dyno.log", validation_alias="LOG_FILE")
    log_max_bytes: int = Field(default=10 * 1024 * 1024, validation_alias="LOG_MAX_BYTES")
    log_backup_count: int = Field(default=5, validation_alias="LOG_BACKUP_COUNT")
    log_retention_days: int = Field(default=14, validation_alias="LOG_RETENTION_DAYS")

    # Server settings
    server: ServerConfig = Field(default_factory=ServerConfig)

    # Log settings
    log: LogConfig = Field(default_factory=LogConfig)

    # Tell pydantic to read from .env automatically
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @classmethod
    def load_production_config(cls):
        toml_path = Path("config.toml")
        if not toml_path.exists():
            raise FileNotFoundError(f"Production config file not found at {toml_path}")

        toml_data = toml.load(toml_path)
        logger.debug(f"Loaded config toml > {toml_data}")

        init_data = {
            **toml_data,
        }

        try:
            init_data = resolve_env_var(init_data)
        except KeyError as e:
            raise ValueError(f"Environment variable {e} is not set") from e
        except ValueError as e:
            raise ValueError(f"Error resolving environment variables: {e}") from e

        obj = cls(**init_data)

        settings_dict = obj.model_dump()
        for key, value in settings_dict.items():
            logger.debug(f"Settings: key {key} to {value}")

        return obj

    def toml_config(self) -> Dict[str, Any]:
        return self.model_dump()


# Global instance
settings = GlobalSettings.load_production_config()
