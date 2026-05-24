import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config import settings
from exceptions import (
    OpsInsightsError,
    SessionNotFoundError,
    DataValidationError,
    AnalysisError,
    LLMError,
)
from logging_config import setup_logging
from routes import upload, query, sessions

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging(settings.log_level)
    logger.info("Application starting", extra={"config": settings.log_level})
    yield
    logger.info("Application shutting down")


app = FastAPI(
    title="Operational Insights Assistant",
    description="Multi-agent system for operational data analysis",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload.router)
app.include_router(query.router)
app.include_router(sessions.router)


@app.exception_handler(SessionNotFoundError)
async def session_not_found_handler(request: Request, exc: SessionNotFoundError):
    return JSONResponse(status_code=404, content={"error": str(exc), "type": "session_not_found"})


@app.exception_handler(DataValidationError)
async def data_validation_handler(request: Request, exc: DataValidationError):
    return JSONResponse(status_code=422, content={"error": str(exc), "type": "data_validation"})


@app.exception_handler(AnalysisError)
async def analysis_error_handler(request: Request, exc: AnalysisError):
    return JSONResponse(status_code=500, content={"error": str(exc), "type": "analysis_error"})


@app.exception_handler(LLMError)
async def llm_error_handler(request: Request, exc: LLMError):
    return JSONResponse(status_code=502, content={"error": str(exc), "type": "llm_error"})


@app.exception_handler(Exception)
async def generic_error_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception")
    return JSONResponse(status_code=500, content={"error": "Internal server error", "type": "internal"})


@app.get("/health")
async def health():
    return {"status": "healthy"}
