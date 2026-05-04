"""
app/graph/workflow.py

把 5 个 Agent 用 LangGraph 编排成完整 pipeline。

【Step 4 升级】
增加 Review-Loop:ReviewAgent 评分 < 阈值时自动回流到 OptimizeAgent。

流程:
START → topic → select → structure → script → review →
                                                  │
                                            ┌─────┴─────┐
                                       optimize       finalize → END
                                            │
                                            └─→ review (循环)
                                                
死循环保护:最多回流 MAX_OPTIMIZATION_ROUNDS 次
"""

from langgraph.graph import StateGraph, START, END

from app.schemas.state import GraphState
from app.agents.topic_agent import topic_agent
from app.agents.structure_agent import structure_agent
from app.agents.script_agent import script_agent
from app.agents.review_agent import review_agent
from app.agents.optimize_agent import optimize_agent
from app.graph.conditions import route_after_review


# ============================================================================
# 选题选择器
# ============================================================================
def select_topic_node(state: GraphState) -> dict:
    """从 3 个候选里选一个。MVP 阶段取第一个 (TopicAgent 已按传播力排序)。"""
    candidates = state.get("topic_candidates", [])
    
    if not candidates:
        print("[SelectTopic] 候选为空,使用占位选题")
        return {
            "topic_chosen": {
                "title": state.get("user_input", "视频"),
                "angle": "通用",
                "appeal": "默认选题",
            }
        }
    
    chosen = candidates[0]
    print(f"\n[SelectTopic] 选定: {chosen.get('title', '')}")
    return {"topic_chosen": chosen}


# ============================================================================
# 终结节点
# ============================================================================
def finalize_node(state: GraphState) -> dict:
    """打包最终输出,附带迭代次数和 warnings 让上层知道质量情况。"""
    score = state.get("review_score", 0)
    iteration = state.get("iteration_count", 0)
    
    final_output = {
        "topic": state.get("topic_chosen"),
        "duration_estimate": state.get("structure", {}).get("duration_estimate"),
        "structure": state.get("structure"),
        "shot_list": state.get("shot_list", []),
        "title_suggestions": state.get("title_suggestions", []),
        "hashtags": state.get("hashtags", []),
        "review": {
            "score": score,
            "feedback": state.get("review_feedback"),
            "iterations_used": iteration,
        },
        "warnings": state.get("warnings", []),
    }
    
    print(f"\n[Finalize] 完成 | score={score} | 优化轮次={iteration}")
    return {"final_output": final_output}


# ============================================================================
# 构建 Graph (Step 4 升级版)
# ============================================================================
def build_workflow():
    workflow = StateGraph(GraphState)
    
    # 节点
    workflow.add_node("topic", topic_agent)
    workflow.add_node("select_topic", select_topic_node)
    workflow.add_node("structure", structure_agent)
    workflow.add_node("script", script_agent)
    workflow.add_node("review", review_agent)
    workflow.add_node("optimize", optimize_agent)        # ← 新增
    workflow.add_node("finalize", finalize_node)
    
    # 直线部分
    workflow.add_edge(START, "topic")
    workflow.add_edge("topic", "select_topic")
    workflow.add_edge("select_topic", "structure")
    workflow.add_edge("structure", "script")
    workflow.add_edge("script", "review")
    
    # ★ 关键:review 后的条件路由 ★
    workflow.add_conditional_edges(
        "review",                # 从 review 出发
        route_after_review,      # 用判断函数决定路径
        {
            "optimize": "optimize",   # 函数返回 "optimize" → 跳 optimize 节点
            "finalize": "finalize",   # 函数返回 "finalize" → 跳 finalize 节点
        },
    )
    
    # ★ 回流边:optimize 完了回 review (形成循环) ★
    workflow.add_edge("optimize", "review")
    
    # 终点
    workflow.add_edge("finalize", END)
    
    return workflow.compile()


# ============================================================================
# 顶层接口
# ============================================================================
def run_pipeline(user_input: str, style_preference: str = "") -> dict:
    """跑一次完整 pipeline,返回最终输出。"""
    graph = build_workflow()
    
    initial_state: GraphState = {
        "user_input": user_input,
        "style_preference": style_preference,
        "topic_candidates": [],
        "topic_chosen": {},
        "structure": {},
        "shot_list": [],
        "title_suggestions": [],
        "hashtags": [],
        "review_score": 0.0,
        "review_feedback": {},
        "iteration_count": 0,
        "warnings": [],
        "final_output": None,
    }
    
    final_state = graph.invoke(initial_state)
    return final_state["final_output"]

# ============================================================================
# Step 5 新增:Streaming 版本
# ============================================================================
from typing import Iterator


def run_pipeline_stream(
    user_input: str,
    style_preference: str = "",
) -> Iterator[dict]:
    """
    流式跑 pipeline,每个 Agent 完成后 yield 一次事件。
    
    yield 的事件格式:
        {"type": "status", "data": {"message": "正在生成选题..."}}
        {"type": "agent_start", "data": {"agent": "topic"}}
        {"type": "agent_done", "data": {"agent": "topic", "preview": {...}}}
        {"type": "iteration", "data": {"round": 1, "score": 5.0}}
        {"type": "done", "data": {完整 final_output}}
        {"type": "error", "data": {"message": "..."}}
    """
    graph = build_workflow()
    
    initial_state: GraphState = {
        "user_input": user_input,
        "style_preference": style_preference,
        "topic_candidates": [],
        "topic_chosen": {},
        "structure": {},
        "shot_list": [],
        "title_suggestions": [],
        "hashtags": [],
        "review_score": 0.0,
        "review_feedback": {},
        "iteration_count": 0,
        "warnings": [],
        "final_output": None,
    }
    
    yield {"type": "status", "data": {"message": "Pipeline 启动"}}
    
    # LangGraph 的 stream 接口:每个 node 完成后 yield 一次
    # 返回格式: {"node_name": {state 增量}}
    last_iteration = 0
    
    for chunk in graph.stream(initial_state):
        # chunk 长这样: {"topic": {"topic_candidates": [...], "warnings": []}}
        for node_name, node_output in chunk.items():
            yield {"type": "agent_start", "data": {"agent": node_name}}
            
            # 根据节点类型生成不同的预览信息
            preview = _build_preview(node_name, node_output)
            yield {
                "type": "agent_done",
                "data": {"agent": node_name, "preview": preview},
            }
            
            # 检测 review-loop 触发
            iter_count = node_output.get("iteration_count", 0)
            if iter_count > last_iteration:
                last_iteration = iter_count
                yield {
                    "type": "iteration",
                    "data": {
                        "round": iter_count,
                        "reason": "review 评分低,触发优化",
                    },
                }
            
            # finalize 节点完成后,推 done 事件
            if node_name == "finalize" and node_output.get("final_output"):
                yield {"type": "done", "data": node_output["final_output"]}


def _build_preview(node_name: str, node_output: dict) -> dict:
    """
    根据节点类型生成给前端展示的产出预览。
    
    避免推送大对象(比如完整 shot_list),只推关键摘要。
    """
    if node_name == "topic":
        candidates = node_output.get("topic_candidates", [])
        return {
            "candidates_count": len(candidates),
            "first_title": candidates[0].get("title") if candidates else None,
        }
    
    if node_name == "select_topic":
        chosen = node_output.get("topic_chosen", {})
        return {"chosen_title": chosen.get("title")}
    
    if node_name == "structure":
        s = node_output.get("structure", {})
        return {
            "duration": s.get("duration_estimate"),
            "sections_count": len(s.get("body", [])),
        }
    
    if node_name == "script":
        return {
            "shots_count": len(node_output.get("shot_list", [])),
            "titles_count": len(node_output.get("title_suggestions", [])),
        }
    
    if node_name == "review":
        return {
            "score": node_output.get("review_score"),
            "weaknesses_count": len(
                node_output.get("review_feedback", {}).get("weaknesses", [])
            ),
        }
    
    if node_name == "optimize":
        return {"iteration": node_output.get("iteration_count", 0)}
    
    if node_name == "finalize":
        return {"completed": True}
    
    return {}