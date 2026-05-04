"""
app/schemas/state.py

整个 Multi-Agent Pipeline 的全局状态。

设计原则:
- 每个 Agent 读取所需字段,写入自己的产出字段。
- 用 TypedDict 而不是 Pydantic BaseModel,因为 LangGraph 对 TypedDict 支持更原生。
- 字段类型保持简单(基础类型 + dict / list),避免序列化坑。
"""

from typing import TypedDict, Optional


class GraphState(TypedDict):
    # ===== 输入 =====
    user_input: str              # 用户原始想法,如 "关于程序员加班的短视频"
    style_preference: str        # 风格偏好,如 "幽默吐槽" / "干货分享"
    
    # ===== TopicAgent 产出 =====
    topic_candidates: list[dict] # 3 个候选选题,格式 [{title, angle, appeal}]
    topic_chosen: dict           # 用户选择 / 自动选择的那一个
    
    # ===== StructureAgent 产出 =====
    structure: dict              # {hook, body, ending} 三段式
    
    # ===== ScriptAgent 产出 =====
    shot_list: list[dict]        # 完整分镜列表
    title_suggestions: list[str] # 标题候选
    hashtags: list[str]          # 推荐标签
    
    # ===== ReviewAgent 产出 =====
    review_score: float          # 综合评分 0-10
    review_feedback: dict        # {strengths: [], weaknesses: [], suggestions: []}
    
    # ===== OptimizeAgent 产出(更新原字段)=====
    iteration_count: int         # 当前是第几次迭代,用于死循环保护
    
    # ===== 流程控制 =====
    warnings: list[str]          # 任意 Agent 产生的非阻塞警告
    final_output: Optional[dict] # 最终汇总结果