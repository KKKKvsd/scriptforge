"""
examples/hello_langgraph.py

一个最小的 LangGraph 例子,演示 4 个核心概念:
1. State (TypedDict 定义的全局状态)
2. Node (普通函数,签名都是 state -> state-update)
3. Edge (节点之间的箭头)
4. Conditional Edge (带 if-else 的箭头)

这个例子不调真实 LLM,纯模拟。
目标:让你跑起来 → 看到流程 → 理解 LangGraph 在做什么。
"""

from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END


# ============================================================================
# 1. 定义 State
#    State 是整个流程里的"全局状态",所有 Node 都能读写。
#    用 TypedDict 定义字段,LangGraph 会自动管理状态合并。
# ============================================================================
class GraphState(TypedDict):
    user_input: str        # 用户原始输入
    topic: str             # TopicAgent 产出的选题
    review_score: int      # ReviewAgent 给的分数(0-10)
    final_output: str      # 最终输出


# ============================================================================
# 2. 定义 Node (节点 = Agent)
#    每个 Node 都是一个函数:输入完整 state,返回 state 的"部分更新"。
#    LangGraph 会自动把返回的 dict 合并进 state。
# ============================================================================
def topic_agent(state: GraphState) -> dict:
    """模拟 TopicAgent:从用户输入产出一个选题。"""
    user_input = state["user_input"]
    print(f"\n[TopicAgent] 收到用户输入: {user_input}")
    
    # 真实场景这里会调 LLM,我们先用假数据
    fake_topic = f"《{user_input} 背后那些不为人知的故事》"
    print(f"[TopicAgent] 产出选题: {fake_topic}")
    
    # 关键:返回 dict,字段名必须是 GraphState 里定义的
    return {"topic": fake_topic}


def review_agent(state: GraphState) -> dict:
    """模拟 ReviewAgent:给选题打分。"""
    topic = state["topic"]
    print(f"\n[ReviewAgent] 审核选题: {topic}")
    
    # 假打分:标题里包含"故事"就 9 分,否则 5 分
    score = 9 if "故事" in topic else 5
    print(f"[ReviewAgent] 评分: {score}")
    
    return {"review_score": score}


def optimize_agent(state: GraphState) -> dict:
    """模拟 OptimizeAgent:分数低时优化选题。"""
    topic = state["topic"]
    print(f"\n[OptimizeAgent] 选题分数低,正在优化: {topic}")
    
    # 假优化:在末尾加"故事"
    optimized = topic.replace("》", "背后的故事》")
    print(f"[OptimizeAgent] 优化后: {optimized}")
    
    return {"topic": optimized}


def finalize(state: GraphState) -> dict:
    """终结节点:打包最终输出。"""
    print(f"\n[Finalize] 流程完成")
    return {
        "final_output": f"[已通过] 选题: {state['topic']} (分数: {state['review_score']})"
    }


# ============================================================================
# 3. 定义 Conditional Edge 的判断函数
#    这个函数读 state,返回一个字符串(下一个节点的名字)。
# ============================================================================
def should_optimize(state: GraphState) -> Literal["optimize", "done"]:
    """根据 review_score 判断走哪条路。"""
    if state["review_score"] < 7:
        print(f"[Decision] 分数 {state['review_score']} < 7, 跳 optimize")
        return "optimize"
    else:
        print(f"[Decision] 分数 {state['review_score']} >= 7, 跳 done")
        return "done"


# ============================================================================
# 4. 构建 Graph
#    把 Node 加进去,把 Edge 连起来。
# ============================================================================
def build_graph():
    # 用 GraphState 类型实例化一个 StateGraph
    workflow = StateGraph(GraphState)
    
    # 4.1 添加节点 (节点名, 处理函数)
    workflow.add_node("topic", topic_agent)
    workflow.add_node("review", review_agent)
    workflow.add_node("optimize", optimize_agent)
    workflow.add_node("done", finalize)
    
    # 4.2 添加边 (从哪到哪)
    workflow.add_edge(START, "topic")        # 流程入口
    workflow.add_edge("topic", "review")     # topic 完了去 review
    
    # 4.3 添加条件边 (从某节点出发,根据函数返回值跳到不同节点)
    workflow.add_conditional_edges(
        "review",          # 从 review 出发
        should_optimize,   # 用这个函数判断
        {                  # 函数返回值 → 跳到哪个节点
            "optimize": "optimize",
            "done": "done",
        },
    )
    
    workflow.add_edge("optimize", "review")  # optimize 完回 review (形成循环)
    workflow.add_edge("done", END)           # done 之后流程结束
    
    # 4.4 编译成可执行 graph
    return workflow.compile()


# ============================================================================
# 5. 运行入口
# ============================================================================
def main():
    print("=" * 60)
    print("LangGraph Hello World")
    print("=" * 60)
    
    graph = build_graph()
    
    # 运行 graph,初始 state 只填 user_input
    initial_state: GraphState = {
        "user_input": "程序员加班",
        "topic": "",
        "review_score": 0,
        "final_output": "",
    }
    
    # invoke 同步执行整个流程,返回最终 state
    final_state = graph.invoke(initial_state)
    
    print("\n" + "=" * 60)
    print("最终状态:")
    print("=" * 60)
    for k, v in final_state.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()