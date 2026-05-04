"""
examples/test_review_loop.py

专门验证 review-loop 是否正确工作。

测试 3 种情况:
1. 正常 pipeline (review 一次通过 / 通过回流后通过)
2. mock 一个低分 ReviewAgent,看是否真的触发 optimize
3. mock 持续低分,看是否在第 2 轮强制 finalize
"""

import json
from app.graph.workflow import build_workflow
from app.schemas.state import GraphState


# ============================================================================
# Case 1: 正常运行
# ============================================================================
def test_normal_run():
    print("\n" + "=" * 70)
    print("Case 1: 正常运行 (LLM 真实评分)")
    print("=" * 70)
    
    graph = build_workflow()
    
    initial_state: GraphState = {
        "user_input": "程序员加班",
        "style_preference": "幽默吐槽",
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
    output = final_state["final_output"]
    
    print(f"\n最终结果: score={output['review']['score']}, iterations={output['review']['iterations_used']}")
    return output


# ============================================================================
# Case 2: 用 monkey-patch 强制触发 review-loop
# ============================================================================
def test_force_loop():
    """
    把 review_agent 临时替换成"第一次给低分,第二次给高分"的 mock,
    验证回流逻辑。
    """
    print("\n" + "=" * 70)
    print("Case 2: 强制触发回流 (mock review_agent)")
    print("=" * 70)
    
    # mock: 第一次给低分,第二次给高分
    call_count = [0]
    
    def mock_review_agent(state):
        call_count[0] += 1
        if call_count[0] == 1:
            print(f"[MockReview] 第 {call_count[0]} 次评估,故意给低分 5.0")
            return {
                "review_score": 5.0,
                "review_feedback": {
                    "strengths": ["结构完整"],
                    "weaknesses": ["开头太平淡", "口播不够口语化"],
                    "suggestions": ["改写 hook 增加冲突感", "shot 1 改成口语版"],
                },
                "warnings": list(state.get("warnings", [])),
            }
        else:
            print(f"[MockReview] 第 {call_count[0]} 次评估,优化后给高分 8.5")
            return {
                "review_score": 8.5,
                "review_feedback": {
                    "strengths": ["开头钩子有冲突感", "口播自然"],
                    "weaknesses": [],
                    "suggestions": [],
                },
                "warnings": list(state.get("warnings", [])),
            }
    
    # monkey-patch
    from app.graph import workflow as workflow_module
    original = workflow_module.review_agent
    workflow_module.review_agent = mock_review_agent
    
    try:
        graph = workflow_module.build_workflow()
        
        initial_state: GraphState = {
            "user_input": "测试输入",
            "style_preference": "",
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
        output = final_state["final_output"]
        
        print(f"\n结果: score={output['review']['score']}, iterations={output['review']['iterations_used']}")
        
        # 验证
        assert output["review"]["iterations_used"] == 1, \
            f"预期 1 次优化,实际 {output['review']['iterations_used']}"
        assert output["review"]["score"] >= 7.0, \
            f"最终分应 >= 7,实际 {output['review']['score']}"
        assert call_count[0] == 2, f"预期 review 调用 2 次,实际 {call_count[0]}"
        print("✓ Case 2 通过:第 1 次低分触发 optimize,第 2 次通过")
        
    finally:
        workflow_module.review_agent = original
    
    return output


# ============================================================================
# Case 3: 持续低分,验证强制 finalize
# ============================================================================
def test_force_max_iteration():
    """
    review_agent 永远给低分,验证迭代到 MAX 次后强制结束。
    """
    print("\n" + "=" * 70)
    print("Case 3: 持续低分 (验证最大迭代保护)")
    print("=" * 70)
    
    call_count = [0]
    
    def mock_always_low(state):
        call_count[0] += 1
        score = 5.0 + call_count[0] * 0.1  # 微涨,但永远不到 7
        print(f"[MockReview] 第 {call_count[0]} 次评估,返回 {score}")
        return {
            "review_score": score,
            "review_feedback": {
                "weaknesses": ["质量不行"],
                "suggestions": ["重写"],
            },
            "warnings": list(state.get("warnings", [])),
        }
    
    from app.graph import workflow as workflow_module
    original = workflow_module.review_agent
    workflow_module.review_agent = mock_always_low
    
    try:
        graph = workflow_module.build_workflow()
        
        initial_state: GraphState = {
            "user_input": "测试输入",
            "style_preference": "",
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
        output = final_state["final_output"]
        
        print(f"\n结果: score={output['review']['score']}, iterations={output['review']['iterations_used']}")
        
        # 验证: 持续低分时,必须在 MAX_OPTIMIZATION_ROUNDS=2 后强制结束
        from app.graph.conditions import MAX_OPTIMIZATION_ROUNDS
        assert output["review"]["iterations_used"] == MAX_OPTIMIZATION_ROUNDS, \
            f"预期迭代 {MAX_OPTIMIZATION_ROUNDS} 次后停,实际 {output['review']['iterations_used']}"
        # review 总次数 = 初始 1 次 + MAX 次循环 = MAX + 1
        assert call_count[0] == MAX_OPTIMIZATION_ROUNDS + 1, \
            f"预期 review 调用 {MAX_OPTIMIZATION_ROUNDS + 1} 次,实际 {call_count[0]}"
        print(f"✓ Case 3 通过:持续低分时,在 {MAX_OPTIMIZATION_ROUNDS} 次后强制结束,无死循环")
        
    finally:
        workflow_module.review_agent = original
    
    return output


# ============================================================================
# 主入口
# ============================================================================
if __name__ == "__main__":
    # Case 2 和 3 先跑(用 mock,快、不消耗真实 LLM)
    test_force_loop()
    test_force_max_iteration()
    
    # Case 1 真实跑(消耗 LLM)
    print("\n" + "=" * 70)
    print("以下测试会消耗真实 LLM 调用,继续? (y/N)")
    print("=" * 70)
    answer = input().strip().lower()
    if answer == "y":
        result = test_normal_run()
        print("\n完整最终结果:")
        print(json.dumps(result, ensure_ascii=False, indent=2)[:1000] + "...")
    else:
        print("跳过 Case 1")
    
    print("\n✅ 所有测试完成")