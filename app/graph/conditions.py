"""
app/graph/conditions.py

LangGraph conditional edges 的判断函数集合。

设计原则:
- 每个函数读取 state,返回字符串(下一个节点的名字)
- 纯函数,无副作用,易于单元测试
- 把"业务路由逻辑"集中管理,workflow.py 只负责编排
"""

from typing import Literal

from app.schemas.state import GraphState


# ============================================================================
# 配置常量
# ============================================================================
SCORE_THRESHOLD = 7.0          # 通过分数线
MAX_OPTIMIZATION_ROUNDS = 2    # 最多回流次数


# ============================================================================
# Review 后的路由判断
# ============================================================================
def route_after_review(state: GraphState) -> Literal["optimize", "finalize"]:
    """
    Review 完了之后走哪条路?
    
    判断优先级 (重要,顺序不能乱):
    1. 已经达到迭代上限 → 强制 finalize (无论分数)
    2. 分数 < 阈值 → optimize (触发回流)
    3. 分数 >= 阈值 → finalize (通过)
    
    Returns:
        "optimize" 或 "finalize" — 必须跟 graph 里 add_conditional_edges 的 mapping key 一致
    """
    score = float(state.get("review_score", 0))
    iteration = int(state.get("iteration_count", 0))
    
    # 优先级 1: 上限保护 — 必须放最前面,防止死循环
    if iteration >= MAX_OPTIMIZATION_ROUNDS:
        print(f"[Route] 已迭代 {iteration} 次,达到上限,强制 finalize (score={score})")
        return "finalize"
    
    # 优先级 2: 分数不达标,继续优化
    if score < SCORE_THRESHOLD:
        print(f"[Route] 分数 {score} < {SCORE_THRESHOLD},第 {iteration + 1} 次进入 optimize")
        return "optimize"
    
    # 优先级 3: 通过
    print(f"[Route] 分数 {score} >= {SCORE_THRESHOLD},通过,进入 finalize")
    return "finalize"