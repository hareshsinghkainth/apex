from typing import Optional

from pydantic import BaseModel, Field, field_validator


class ServerConfig(BaseModel):
    host: Optional[str] = Field(default="0.0.0.0", alias="host")
    port: Optional[int] = Field(default=9893, alias="port")
    uvicorn_reload: bool = Field(default=True, alias="uvicorn_reload")
    uvicorn_log_level: str = Field(default="debug", alias="uvicorn_log_level")


class LogConfig(BaseModel):
    level: Optional[str] = Field(default="info", alias="level")
    file_name: Optional[str] = Field(default="dyno.log", alias="file_name")
    max_bytes: Optional[int] = Field(default=10 * 1024 * 1024, alias="max_bytes")
    backup_count: Optional[int] = Field(default=5, alias="backup_count")
    retention_days: Optional[int] = Field(default=14, alias="retention_days")

    @field_validator("file_name")
    @classmethod
    def validate_log_extension(cls, value: str) -> str | None:
        if value is not None and not value.strip().endswith(".log"):
            raise ValueError("Log file must end with .log")

        return value

    @field_validator("file_name")
    @classmethod
    def validate_log_name(cls, value: str) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("Log file name cannot be empty")

        return value

    @field_validator("retention_days")
    @classmethod
    def validate_retention_days(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("Retention days must be a positive integer")

        if not (1 <= value <= 24):
            raise ValueError("Retention days must be between 1 and 24")

        return value

    @field_validator("max_bytes")
    @classmethod
    def validate_max_bytes(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("Max bytes must be a positive integer")

        min_bytes = 1024 * 1024
        max_bytes = 50 * 1024 * 1024

        if not (min_bytes <= value <= max_bytes):
            raise ValueError(f"Max bytes must be between {min_bytes} and {max_bytes}")

        return value

    @field_validator("backup_count")
    @classmethod
    def validate_backup_count(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("Backup count must be a positive integer")

        if not (1 <= value <= 8):
            raise ValueError("Backup count must be between 1 and 8")

        return value
