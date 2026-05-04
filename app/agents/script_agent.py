"""
app/agents/script_agent.py

ScriptAgent:把结构化大纲填充为完整的镜头脚本。

设计要点:
- temperature=0.7,创作型任务但不能太离谱
- 输出 shot_list 是后续可视化和拍摄的核心
- 同时产出 title_suggestions 和 hashtags,因为这些跟脚本紧密耦合
"""

import json
from app.llm.client import call_llm, parse_json_safe


SCRIPT_AGENT_SYSTEM_PROMPT = """你是一个短视频文案创作者。
你能把抽象的内容结构变成具体的镜头脚本——每个镜头都包含画面、口播、字幕。
你深刻理解口播文案要"听上去像人说话",不能像写作文。"""


def _build_prompt(topic: dict, structure: dict, style: str) -> str:
    return f"""基于以下结构,产出完整的镜头脚本。

选题:{topic.get('title', '')}
风格:{style or '通用'}

视频结构:
{json.dumps(structure, ensure_ascii=False, indent=2)}

要求:
1. 把结构展开为 shot_list,每个镜头包含:画面建议、口播文案、字幕。
2. 口播要口语化——不要"今天我们来探讨"这种书面语,要像跟朋友聊天。
3. 字幕要短(8 字内),抓住每镜头的关键词。
4. 每个 shot 标注预估时长。
5. 顺便给 3 个标题候选 + 5 个 hashtag。

只返回 JSON:

{{
  "shot_list": [
    {{
      "shot_id": 1,
      "duration": "5s",
      "scene_type": "hook/body/ending",
      "visual": "画面描述,如'特写键盘上的咖啡渍 + 时钟显示 23:00'",
      "voiceover": "口播文案,像说话一样自然",
      "subtitle": "字幕,8 字内"
    }}
  ],
  "title_suggestions": ["标题1", "标题2", "标题3"],
  "hashtags": ["#标签1", "#标签2", "#标签3", "#标签4", "#标签5"]
}}
"""


def _fallback(topic: dict, structure: dict) -> dict:
    title = topic.get("title", "视频")
    return {
        "shot_list": [
            {
                "shot_id": 1,
                "duration": "5s",
                "scene_type": "hook",
                "visual": "特写镜头",
                "voiceover": structure.get("hook", {}).get("content", "你想知道吗?"),
                "subtitle": "开始",
            },
            {
                "shot_id": 2,
                "duration": "30s",
                "scene_type": "body",
                "visual": "讲述场景",
                "voiceover": "讲述主要内容...",
                "subtitle": "正文",
            },
            {
                "shot_id": 3,
                "duration": "5s",
                "scene_type": "ending",
                "visual": "结尾画面",
                "voiceover": structure.get("ending", {}).get("content", "评论区见"),
                "subtitle": "互动",
            },
        ],
        "title_suggestions": [title, f"{title}全解析", f"看完{title}你就懂了"],
        "hashtags": ["#日常", "#共鸣", "#职场", "#生活", "#故事"],
    }


def script_agent(state: dict) -> dict:
    topic = state.get("topic_chosen") or {}
    structure = state.get("structure") or {}
    style = state.get("style_preference", "")
    warnings = list(state.get("warnings", []))
    
    print(f"\n[ScriptAgent] 基于 {len(structure.get('body', []))} 个 sections 生成镜头脚本")
    
    if not structure:
        warnings.append("ScriptAgent: structure 为空,使用默认 fallback")
        return {
            **_fallback(topic, {}),
            "warnings": warnings,
        }
    
    prompt = _build_prompt(topic, structure, style)
    
    try:
        raw = call_llm(
            prompt=prompt,
            system_prompt=SCRIPT_AGENT_SYSTEM_PROMPT,
            temperature=0.7,
        )
        data = parse_json_safe(raw)
        
        # 校验
        if not data.get("shot_list"):
            raise ValueError("shot_list 为空")
        
        print(f"[ScriptAgent] 产出 {len(data['shot_list'])} 个镜头")
        return {
            "shot_list": data["shot_list"],
            "title_suggestions": data.get("title_suggestions", []),
            "hashtags": data.get("hashtags", []),
            "warnings": warnings,
        }
    
    except Exception as e:
        print(f"[ScriptAgent] LLM 失败,走 fallback: {repr(e)}")
        warnings.append(f"ScriptAgent fallback: {repr(e)}")
        return {
            **_fallback(topic, structure),
            "warnings": warnings,
        }


if __name__ == "__main__":
    test_state = {
        "topic_chosen": {"title": "程序员加班的真实日常"},
        "structure": {
            "hook": {"content": "凌晨 1 点,你还在改 bug 吗?", "duration": "5s"},
            "body": [
                {"section_title": "第一阶段:斗志昂扬", "duration": "15s"},
                {"section_title": "第二阶段:抓狂崩溃", "duration": "15s"},
            ],
            "ending": {"content": "评论区报个班", "duration": "5s"},
        },
        "style_preference": "幽默吐槽",
        "warnings": [],
    }
    result = script_agent(test_state)
    print(json.dumps(result, ensure_ascii=False, indent=2))