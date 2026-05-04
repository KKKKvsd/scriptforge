"""
app/agents/topic_agent.py

TopicAgent:从用户原始想法产出 3 个差异化短视频选题。

设计要点:
- temperature=0.9,要求多样性
- 要求 LLM 给"传播力分析",训练它从平台思维考虑
- 不强制选题数量,让 LLM 在 3-4 个之间自然产出
"""

import json
from app.llm.client import call_llm, parse_json_safe


# ============================================================================
# Prompt
# ============================================================================
TOPIC_AGENT_SYSTEM_PROMPT = """你是一个资深的短视频选题策划,专精快手/抖音平台。
你擅长把一个普通的想法转化为"用户愿意停留 5 秒"的爆款选题。
你思考的核心维度:情绪共鸣、好奇心钩子、对立冲突、实用价值。"""


def _build_prompt(user_input: str, style_preference: str) -> str:
    style_block = ""
    if style_preference:
        style_block = f"\n用户偏好的风格:{style_preference}"
    
    return f"""基于用户的原始想法,产出 3 个差异化的短视频选题候选。

用户想法:{user_input}{style_block}

要求:
1. 三个选题要从不同角度切入(比如:吐槽角度、科普角度、共鸣角度),不能同质化。
2. 每个选题给出"传播力分析"——为什么用户会愿意点开看?
3. 标题要有冲突感、好奇心钩子、或情绪共鸣点。
4. 不要写"5 个让你..."这种烂大街句式。

参考爆款选题示例:
- 想法 "地铁通勤" → 选题 "《北上广打工人的地铁修罗场,你中过几招?》"(共鸣角度)
- 想法 "做饭" → 选题 "《为什么你做的菜永远没饭店好吃?差的是这一步》"(科普角度)
- 想法 "大学生活" → 选题 "《大学室友最招人烦的 3 种行为,你最讨厌哪个?》"(吐槽角度)

只返回 JSON,不要 markdown,不要解释:

{{
  "candidates": [
    {{
      "title": "选题标题(15 字内)",
      "angle": "切入角度,一句话(吐槽/科普/共鸣/反转/教学 等)",
      "appeal": "传播力分析,为什么用户愿意点开"
    }}
  ]
}}
"""


# ============================================================================
# Fallback
# ============================================================================
def _fallback(user_input: str) -> list[dict]:
    """LLM 失败时的兜底:基于规则给出最简版本。"""
    return [
        {
            "title": f"关于{user_input}你不知道的事",
            "angle": "科普角度",
            "appeal": "用'你不知道'激发好奇心",
        },
        {
            "title": f"{user_input}的真实日常",
            "angle": "共鸣角度",
            "appeal": "贴近生活引发共鸣",
        },
        {
            "title": f"为什么大家都在讨论{user_input}",
            "angle": "热点角度",
            "appeal": "蹭热点 + 信息差",
        },
    ]


# ============================================================================
# Agent 主函数
# ============================================================================
def topic_agent(state: dict) -> dict:
    """LangGraph 节点函数:从 state 读取输入,返回 state 更新。"""
    user_input = state.get("user_input", "")
    style_preference = state.get("style_preference", "")
    warnings = list(state.get("warnings", []))
    
    print(f"\n[TopicAgent] user_input='{user_input}', style='{style_preference}'")
    
    if not user_input:
        warnings.append("TopicAgent: user_input 为空,使用默认 fallback")
        return {
            "topic_candidates": _fallback("视频"),
            "warnings": warnings,
        }
    
    prompt = _build_prompt(user_input, style_preference)
    
    try:
        raw = call_llm(
            prompt=prompt,
            system_prompt=TOPIC_AGENT_SYSTEM_PROMPT,
            temperature=0.9,
        )
        data = parse_json_safe(raw)
        candidates = data.get("candidates", [])
        
        # 校验:至少要 1 个候选
        if not candidates:
            raise ValueError("LLM 返回的 candidates 为空")
        
        # 校验:每个候选必须有 title
        for c in candidates:
            if not c.get("title"):
                raise ValueError(f"候选缺 title: {c}")
        
        print(f"[TopicAgent] 产出 {len(candidates)} 个候选")
        for i, c in enumerate(candidates, 1):
            print(f"  {i}. {c['title']} — {c.get('angle', '')}")
        
        return {
            "topic_candidates": candidates,
            "warnings": warnings,
        }
    
    except Exception as e:
        print(f"[TopicAgent] LLM 失败,走 fallback: {repr(e)}")
        warnings.append(f"TopicAgent fallback: {repr(e)}")
        return {
            "topic_candidates": _fallback(user_input),
            "warnings": warnings,
        }


# ============================================================================
# 独立测试入口
# ============================================================================
if __name__ == "__main__":
    test_state = {
        "user_input": "程序员加班",
        "style_preference": "幽默吐槽",
        "warnings": [],
    }
    result = topic_agent(test_state)
    print("\n" + "=" * 60)
    print("最终产出:")
    print("=" * 60)
    print(json.dumps(result, ensure_ascii=False, indent=2))