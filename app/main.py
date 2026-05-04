"""
app/main.py

FastAPI 主入口。
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.logger import logger
from app.api.script import router as script_router


app = FastAPI(
    title="ScriptForge",
    description="Multi-Agent 短视频脚本生成系统",
    version="0.1.0",
)


# ============================================================================
# CORS
# ============================================================================
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# 路由注册
# ============================================================================
app.include_router(script_router)


# ============================================================================
# 健康检查
# ============================================================================
@app.get("/")
def root():
    return {
        "name": "ScriptForge",
        "version": "0.1.0",
        "status": "running",
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.on_event("startup")
def on_startup():
    logger.info(f"ScriptForge starting on {settings.HOST}:{settings.PORT}")
    logger.info(f"CORS allowed origins: {settings.cors_origins}")
    logger.info(f"LLM model: {settings.LLM_MODEL}")