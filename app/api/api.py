from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from app.core.logger import LoggerManager

logger_manager = LoggerManager()
logger = logger_manager.get_logger(__name__)

TEMPLATES_DIR = Path(__file__).parent.parent / "templates"


@asynccontextmanager
async def lifespan(app):
    logger.info("Starting application")
    yield
    logger.info("Stopping application")


app = FastAPI(lifespan=lifespan)


class ReverseRequest(BaseModel):
    text: str


class ReverseResponse(BaseModel):
    reversed: str


@app.get("/", response_class=HTMLResponse)
async def root():
    logger.info("Serving index page")
    html_content = (TEMPLATES_DIR / "index.html").read_text(encoding="utf-8")
    return HTMLResponse(content=html_content)


@app.post("/api/reverse", response_model=ReverseResponse)
async def reverse_text(request: ReverseRequest) -> ReverseResponse:
    logger.info(f"Received reverse request with text length: {len(request.text)}")
    logger.debug(f"Input text: {request.text!r}")

    reversed_text = request.text[::-1]

    logger.info(f"Successfully reversed text, output length: {len(reversed_text)}")
    logger.debug(f"Reversed text: {reversed_text!r}")

    return ReverseResponse(reversed=reversed_text)
