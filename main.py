import uvicorn

from app.core.logger import LoggerManager
from app.utils.settings import settings

logger_manager = LoggerManager()
logger = logger_manager.get_logger(__name__)

# Override uvicorn web server logger so that, it uses our custom logger instead
for name in ["uvicorn", "uvicorn.error", "uvicorn.access"]:
    uvicorn_logger = logger_manager.get_logger(name)
    uvicorn_logger.handlers = logger_manager.get_handlers("fastapi")
    uvicorn_logger.propagate = False

if __name__ == "__main__":
    uvicorn.run(
        "app.api.api:app",
        host=settings.server.host,
        port=settings.server.port,
        reload=settings.server.uvicorn_reload,
        log_level=settings.server.uvicorn_log_level,
        log_config=None
    )
