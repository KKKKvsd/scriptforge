"""
app/llm/client.py

最小可用的 LLM 调用封装。
- 加载 .env 配置
- 提供 call_llm() 函数,带超时、温度、JSON 模式
- 提供 parse_json() 工具函数,容错解析 LLM 输出
"""

import json
import os
import re
from typing import Any

from dotenv import load_dotenv
from openai import OpenAI

# 加载 .env
load_dotenv()


# ============================================================================
# 配置
# ============================================================================
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4.1-mini")

if not LLM_API_KEY:
    raise RuntimeError("LLM_API_KEY 没配置,请检查 .env 文件")

# 单例 client
_client = OpenAI(api_key=LLM_API_KEY, base_url=LLM_BASE_URL)


# ============================================================================
# 主函数
# ============================================================================
def call_llm(
    prompt: str,
    temperature: float = 0.7,
    system_prompt: str = "你是一个严谨、稳定、擅长结构化输出的 AI 助手。",
    timeout: float = 60.0,
) -> str:
    """
    调用 LLM,返回纯文本响应。

    设计选择:
    - 不做重试(Step 5 的工程化阶段再加)
    - 失败时直接抛异常,让上层 Agent 走 fallback
    """
    response = _client.chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
        temperature=temperature,
        timeout=timeout,
    )
    return (response.choices[0].message.content or "").strip()


# ============================================================================
# JSON 容错解析
# ============================================================================
def clean_json_text(text: str) -> str:
    """
    LLM 经常会输出 ```json ... ``` 这种带 markdown 的 JSON,需要清理。
    同时处理 BOM、前后空白等小问题。
    """
    text = (text or "").strip()
    
    # 去掉 markdown 代码块标记
    if text.startswith("```"):
        text = re.sub(r"^```(json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)
    
    # 截取第一个 { 到最后一个 }
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start:end + 1]
    
    return text.strip()


def parse_json_safe(text: str) -> dict:
    """
    安全地把 LLM 输出的文本解析成 dict。
    解析失败抛 ValueError,Agent 层接住后走 fallback。
    """
    cleaned = clean_json_text(text)
    if not cleaned:
        raise ValueError("LLM 返回空内容")
    
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValueError(f"JSON 解析失败: {e}; 原文: {cleaned[:200]}")