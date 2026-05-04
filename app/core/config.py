"""
app/core/config.py

集中管理配置。从环境变量读,有合理默认值。
"""

import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    # LLM
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", "")
    LLM_BASE_URL: str = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gpt-4.1-mini")
    
    # 服务
    HOST: str = os.getenv("HOST", "127.0.0.1")
    PORT: int = int(os.getenv("PORT", "8001"))   # 注意:用 8001,避免跟 Resume Matcher 的 8000 冲突
    
    # CORS
    @property
    def cors_origins(self) -> list[str]:
        # 默认允许本地前端 + 未来线上前端(从 env 读)
        defaults = [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:4173",
        ]
        extra = os.getenv("FRONTEND_ORIGIN", "")
        if extra:
            defaults.append(extra)
        return defaults


settings = Settings()


if not settings.LLM_API_KEY:
    raise RuntimeError("LLM_API_KEY 没配置,请检查 .env 文件")