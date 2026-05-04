"""
app/agents/optimize_agent.py

OptimizeAgent:基于 ReviewAgent 的反馈,定向优化脚本。

设计要点:
- temperature=0.5,既要采纳建议又要保持原稿调性
- 关键:它要"读懂"reviewer 给的具体建议,而不是重写
- 维护 iteration_count,防止死循环
"""

import json
from app.llm.client import call_llm, parse_json_safe


OPTIMIZE_AGENT_SYSTEM_PROMPT = """你是一个短视频脚本优化师。
你的任务是基于审核员的具体建议,精准修改脚本——不大改、不离题、只改问题。
你必须把审核员的反馈逐条对应到具体的 shot 上修改。"""


def _build_prompt(state: dict) -> str:
    return f"""根据审核反馈,优化以下短视频脚本。

【当前脚本】
{json.dumps(state.get("shot_list", []), ensure_ascii=False, indent=2)}

【审核反馈】
{json.dumps(state.get("review_feedback", {}), ensure_ascii=False, indent=2)}

要求:
1. 严格按 weaknesses 和 suggestions 逐条修改,不要发挥
2. 保留 strengths 提到的好部分,不要重写
3. 只改有问题的 shot,其他 shot 保持原样
4. shot 数量不能变,shot_id 保持不变

只返回 JSON,格式与原 shot_list 一致:

{{
  "shot_list": [
    {{
      "shot_id": 1,
      "duration": "5s",
      "scene_type": "hook/body/ending",
      "visual": "...",
      "voiceover": "...",
      "subtitle": "..."
    }}
  ],
  "changes_made": ["具体改了什么,如:'shot 2 voiceover 由 xxx 改为 yyy'"]
}}
"""


def optimize_agent(state: dict) -> dict:
    warnings = list(state.get("warnings", []))
    iteration = state.get("iteration_count", 0)
    
    if not state.get("review_feedback") or not state.get("shot_list"):
        print("[OptimizeAgent] 缺少审核反馈或脚本,跳过")
        warnings.append("OptimizeAgent: 缺少必要输入")
        return {
            "iteration_count": iteration + 1,
            "warnings": warnings,
        }
    
    print(f"\n[OptimizeAgent] 第 {iteration + 1} 次优化")
    
    prompt = _build_prompt(state)
    
    try:
        raw = call_llm(
            prompt=prompt,
            system_prompt=OPTIMIZE_AGENT_SYSTEM_PROMPT,
            temperature=0.5,
        )
        data = parse_json_safe(raw)
        
        new_shots = data.get("shot_list", [])
        if not new_shots:
            raise ValueError("优化后 shot_list 为空")
        
        # 校验:shot 数量不能变
        if len(new_shots) != len(state["shot_list"]):
            warnings.append(
                f"OptimizeAgent: shot 数量变化 {len(state['shot_list'])} → {len(new_shots)},可能是 LLM 偏离指令"
            )
        
        changes = data.get("changes_made", [])
        print(f"[OptimizeAgent] 改动 {len(changes)} 处:")
        for c in changes[:3]:
            print(f"  - {c}")
        
        return {
            "shot_list": new_shots,
            "iteration_count": iteration + 1,
            "warnings": warnings,
        }
    
    except Exception as e:
        print(f"[OptimizeAgent] LLM 失败,保持原脚本: {repr(e)}")
        warnings.append(f"OptimizeAgent failed: {repr(e)}")
        return {
            "iteration_count": iteration + 1,
            "warnings": warnings,
        }


if __name__ == "__main__":
    test_state = {
        "shot_list": [
            {
                "shot_id": 1,
                "duration": "5s",
                "voiceover": "我们今天来探讨这个问题",
                "visual": "...",
                "subtitle": "...",
            }
        ],
        "review_feedback": {
            "weaknesses": ["shot 1 voiceover 太书面化"],
            "suggestions": ["shot 1 改成口语版:'凌晨 1 点你还在加班吗?'"],
        },
        "iteration_count": 0,
        "warnings": [],
    }
    result = optimize_agent(test_state)
    print(json.dumps(result, ensure_ascii=False, indent=2))