"""
app/agents/review_agent.py

ReviewAgent:对完整脚本打分(0-10)+ 给出改进建议。

设计要点:
- temperature=0.1,严谨打分,同样输入要给一致结论
- 多维度打分:钩子吸引力 / 节奏 / 文案 / 完整度
- 输出 strengths + weaknesses + suggestions,给 OptimizeAgent 用
"""

import json
from app.llm.client import call_llm, parse_json_safe


REVIEW_AGENT_SYSTEM_PROMPT = """你是一个严谨的短视频内容审核员。
你必须客观、批判性地评估脚本质量,不能放水。
给出的反馈必须可执行——不是"加强一下"这种模糊表达,而是具体到改哪一句。"""


def _build_prompt(state: dict) -> str:
    return f"""审核以下短视频脚本,给出综合评分和具体反馈。

选题:{state.get("topic_chosen", {}).get("title", "")}
结构概览:{json.dumps(state.get("structure", {}), ensure_ascii=False)[:500]}

完整镜头脚本:
{json.dumps(state.get("shot_list", []), ensure_ascii=False, indent=2)}

打分维度(各项 0-10,综合分取平均):
- hook_score:开头 5 秒的钩子吸引力
- pacing_score:整体节奏与时长合理性
- copy_score:口播文案的口语化与可读性
- completeness_score:结构完整度(开头/主体/结尾)

只返回 JSON,严格按以下格式:

{{
  "scores": {{
    "hook_score": 0-10,
    "pacing_score": 0-10,
    "copy_score": 0-10,
    "completeness_score": 0-10
  }},
  "overall_score": 0-10,
  "strengths": ["具体优点 1", "具体优点 2"],
  "weaknesses": ["具体问题 1,引用是哪个 shot 哪句话", "具体问题 2"],
  "suggestions": [
    "建议要可执行,不能模糊。例如:'shot 2 的口播太书面化,改成口语版:xxx'"
  ]
}}
"""


def _fallback() -> dict:
    return {
        "scores": {
            "hook_score": 5.0,
            "pacing_score": 5.0,
            "copy_score": 5.0,
            "completeness_score": 5.0,
        },
        "overall_score": 5.0,
        "strengths": ["脚本结构基本完整"],
        "weaknesses": ["LLM 审核不可用,以下内容为兜底"],
        "suggestions": ["建议人工 review"],
    }


def review_agent(state: dict) -> dict:
    warnings = list(state.get("warnings", []))
    
    if not state.get("shot_list"):
        print("[ReviewAgent] shot_list 为空,跳过审核")
        warnings.append("ReviewAgent: shot_list 为空,无法审核")
        fb = _fallback()
        return {
            "review_score": fb["overall_score"],
            "review_feedback": fb,
            "warnings": warnings,
        }
    
    print(f"\n[ReviewAgent] 审核 {len(state['shot_list'])} 个镜头")
    
    prompt = _build_prompt(state)
    
    try:
        raw = call_llm(
            prompt=prompt,
            system_prompt=REVIEW_AGENT_SYSTEM_PROMPT,
            temperature=0.1,
        )
        data = parse_json_safe(raw)
        
        # 校验:overall_score 必须是数字 0-10
        score = float(data.get("overall_score", 0))
        if not (0 <= score <= 10):
            raise ValueError(f"overall_score 越界: {score}")
        
        print(f"[ReviewAgent] 评分: {score} | 优点 {len(data.get('strengths', []))} 条 | 问题 {len(data.get('weaknesses', []))} 条")
        return {
            "review_score": score,
            "review_feedback": data,
            "warnings": warnings,
        }
    
    except Exception as e:
        print(f"[ReviewAgent] LLM 失败,走 fallback: {repr(e)}")
        warnings.append(f"ReviewAgent fallback: {repr(e)}")
        fb = _fallback()
        return {
            "review_score": fb["overall_score"],
            "review_feedback": fb,
            "warnings": warnings,
        }


if __name__ == "__main__":
    test_state = {
        "topic_chosen": {"title": "程序员加班的真实日常"},
        "structure": {"hook": {"content": "..."}},
        "shot_list": [
            {
                "shot_id": 1,
                "duration": "5s",
                "voiceover": "凌晨 1 点你还在改 bug 吗?",
                "visual": "特写键盘",
                "subtitle": "深夜",
            },
            {
                "shot_id": 2,
                "duration": "30s",
                "voiceover": "我们今天来探讨这个问题",
                "visual": "办公室全景",
                "subtitle": "讨论",
            },
        ],
        "warnings": [],
    }
    result = review_agent(test_state)
    print(json.dumps(result, ensure_ascii=False, indent=2))