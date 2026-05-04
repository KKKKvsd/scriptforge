"""
app/api/script.py

短视频脚本生成接口。

提供两个端点:
1. POST /api/v1/script/generate          → JSON 一次性返回
2. POST /api/v1/script/generate/stream   → SSE 流式推送各 Agent 进度
"""

import json
from typing import Iterator

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.core.logger import logger
from app.graph.workflow import run_pipeline, run_pipeline_stream
from app.schemas.api import GenerateRequest, GenerateResponse


router = APIRouter(prefix="/api/v1/script", tags=["script"])


# ============================================================================
# 普通版本(JSON 响应)
# ============================================================================
@router.post("/generate", response_model=GenerateResponse)
def generate_script(request: GenerateRequest):
    """
    生成短视频脚本(同步等待完整结果)。
    
    适合后台任务、批量调用、不需要 streaming UI 的场景。
    """
    try:
        logger.info(f"Generate request: input='{request.user_input}', style='{request.style_preference}'")
        
        result = run_pipeline(
            user_input=request.user_input,
            style_preference=request.style_preference,
        )
        
        logger.info(f"Generate done, score={result.get('review', {}).get('score')}")
        return GenerateResponse(code=0, message="ok", data=result)
    
    except Exception as e:
        logger.error(f"Generate failed: {repr(e)}")
        raise HTTPException(status_code=500, detail=f"Pipeline 执行失败: {repr(e)}")


# ============================================================================
# SSE 流式版本
# ============================================================================
def _format_sse(event: dict) -> str:
    """
    把单个事件 dict 转成 SSE 协议字符串。
    
    SSE 协议:
    - 单条 message 以 "data: <json>\n\n" 格式发送(末尾必须 2 个 \n)
    - 多行 payload 时每行加 data: 前缀
    """
    payload = json.dumps(event, ensure_ascii=False)
    if "\n" in payload:
        lines = payload.split("\n")
        return "".join(f"data: {line}\n" for line in lines) + "\n"
    return f"data: {payload}\n\n"


def _stream_to_sse(stream: Iterator[dict]) -> Iterator[str]:
    """
    把 pipeline 事件流转成 SSE 文本流。
    
    生成器异常时优雅 yield error event,不让前端连接断开后摸不到原因。
    """
    try:
        for event in stream:
            yield _format_sse(event)
    except Exception as exc:
        logger.error(f"SSE stream broke: {repr(exc)}")
        yield _format_sse({
            "type": "error",
            "data": {"message": "Pipeline 执行失败,请稍后重试", "detail": repr(exc)},
        })
        yield _format_sse({"type": "done", "data": None})


@router.post("/generate/stream")
def generate_script_stream(request: GenerateRequest):
    """
    流式生成,SSE 推送每个 Agent 的进度。
    
    前端用法:
    - 用 fetch + ReadableStream 消费(EventSource 不支持 POST + 自定义 header)
    - 按事件 type 分发到不同 UI 组件
    
    事件类型:
        status / agent_start / agent_done / iteration / error / done
    """
    logger.info(f"Stream request: input='{request.user_input}', style='{request.style_preference}'")
    
    pipeline_stream = run_pipeline_stream(
        user_input=request.user_input,
        style_preference=request.style_preference,
    )
    
    return StreamingResponse(
        _stream_to_sse(pipeline_stream),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",     # 关掉 nginx / 反代缓冲
            "Connection": "keep-alive",
        },
    )