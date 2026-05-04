"""
app/schemas/api.py

API 层的请求/响应 schema。
"""

from typing import Any, Optional
from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    user_input: str = Field(..., min_length=1, max_length=200, description="视频主题想法")
    style_preference: str = Field(default="", max_length=50, description="风格偏好,如'幽默吐槽'")


class GenerateResponse(BaseModel):
    code: int = 0
    message: str = "ok"
    data: Optional[dict] = None


class ErrorResponse(BaseModel):
    code: int
    message: str
    detail: Optional[str] = None