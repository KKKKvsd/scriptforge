"""
app/agents/structure_agent.py

StructureAgent:把选定的选题展开成"开头钩子 + 主体内容 + 结尾"三段结构。

设计要点:
- temperature=0.5,要严谨但保留一些创意
- 强制要求 hook 在 5 秒内,这是短视频的硬约束
- body 要分小节,为下一步 ScriptAgent 拆分镜做准备
"""

import json
from app.llm.client import call_llm, parse_json_safe


STRUCTURE_AGENT_SYSTEM_PROMPT = """你是一个短视频结构设计专家。
你的任务是把一个选题展开为可拍摄的内容结构。
你深刻理解短视频的"3 秒法则"——前 3 秒决定用户去留。"""


def _build_prompt(topic_chosen: dict, style_preference: str) -> str:
    title = topic_chosen.get("title", "")
    angle = topic_chosen.get("angle", "")
    
    return f"""基于以下选题,设计完整的视频结构。

选题:{title}
切入角度:{angle}
风格偏好:{style_preference or "通用"}

要求:
1. hook(开头 3-5 秒)必须有强吸引力——用悬念、反问、争议、数字冲击、画面冲击之一。
2. body 拆成 2-4 个小节,每节有自己的小标题。
3. ending 要么引导评论互动,要么留个让人想转发的金句,不要只说"谢谢观看"。
4. 整个视频建议时长 30-60 秒。

只返回 JSON:

{{
  "duration_estimate": "约 60 秒",
  "hook": {{
    "duration": "5 秒",
    "content": "开头说的话或画面动作描述",
    "technique": "悬念/反问/争议/数字/画面 之一"
  }},
  "body": [
    {{
      "section_title": "小节标题",
      "duration": "10-15 秒",
      "key_points": ["要点 1", "要点 2"]
    }}
  ],
  "ending": {{
    "duration": "5 秒",
    "content": "结尾文案或动作",
    "call_to_action": "评论引导/转发引导/关注引导"
  }}
}}
"""


def _fallback(topic_chosen: dict) -> dict:
    """规则兜底:给一个最简结构。"""
    title = topic_chosen.get("title", "视频")
    return {
        "duration_estimate": "约 45 秒",
        "hook": {
            "duration": "5 秒",
            "content": f"你知道{title}背后的真相吗?",
            "technique": "反问",
        },
        "body": [
            {
                "section_title": "现象",
                "duration": "15 秒",
                "key_points": ["描述常见现象"],
            },
            {
                "section_title": "原因",
                "duration": "20 秒",
                "key_points": ["分析背后原因"],
            },
        ],
        "ending": {
            "duration": "5 秒",
            "content": "你怎么看?评论区聊聊。",
            "call_to_action": "评论引导",
        },
    }


def structure_agent(state: dict) -> dict:
    topic_chosen = state.get("topic_chosen") or {}
    style_preference = state.get("style_preference", "")
    warnings = list(state.get("warnings", []))
    
    print(f"\n[StructureAgent] 选题: {topic_chosen.get('title', '(空)')}")
    
    if not topic_chosen.get("title"):
        warnings.append("StructureAgent: topic_chosen 为空,使用默认 fallback")
        return {
            "structure": _fallback({"title": "视频"}),
            "warnings": warnings,
        }
    
    prompt = _build_prompt(topic_chosen, style_preference)
    
    try:
        raw = call_llm(
            prompt=prompt,
            system_prompt=STRUCTURE_AGENT_SYSTEM_PROMPT,
            temperature=0.5,
        )
        structure = parse_json_safe(raw)
        
        # 校验:必须有 hook / body / ending
        for key in ("hook", "body", "ending"):
            if key not in structure:
                raise ValueError(f"结构缺少 '{key}' 字段")
        
        print(f"[StructureAgent] 结构: hook + {len(structure['body'])} sections + ending")
        return {
            "structure": structure,
            "warnings": warnings,
        }
    
    except Exception as e:
        print(f"[StructureAgent] LLM 失败,走 fallback: {repr(e)}")
        warnings.append(f"StructureAgent fallback: {repr(e)}")
        return {
            "structure": _fallback(topic_chosen),
            "warnings": warnings,
        }


if __name__ == "__main__":
    test_state = {
        "topic_chosen": {
            "title": "程序员加班的真实日常",
            "angle": "共鸣角度",
        },
        "style_preference": "幽默吐槽",
        "warnings": [],
    }
    result = structure_agent(test_state)
    print(json.dumps(result, ensure_ascii=False, indent=2))