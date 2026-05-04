"""
examples/run_workflow.py

跑一次完整 pipeline 的演示脚本。

用法:
    python examples/run_workflow.py
    
或带参数:
    python examples/run_workflow.py "程序员加班" "幽默吐槽"
"""

import json
import sys
import time

from app.graph.workflow import run_pipeline


def main():
    # 命令行参数,没传就用默认值
    user_input = sys.argv[1] if len(sys.argv) > 1 else "程序员加班"
    style = sys.argv[2] if len(sys.argv) > 2 else "幽默吐槽"
    
    print("=" * 70)
    print(f"输入: {user_input}")
    print(f"风格: {style}")
    print("=" * 70)
    
    start = time.perf_counter()
    
    final_output = run_pipeline(user_input, style)
    
    elapsed = time.perf_counter() - start
    
    print("\n" + "=" * 70)
    print(f"Pipeline 完成,耗时 {elapsed:.1f}s")
    print("=" * 70)
    
    # 打印各部分结果
    print("\n【选定选题】")
    topic = final_output.get("topic", {})
    print(f"  标题: {topic.get('title', '')}")
    print(f"  角度: {topic.get('angle', '')}")
    print(f"  传播力: {topic.get('appeal', '')}")
    
    print("\n【视频结构】")
    structure = final_output.get("structure", {})
    hook = structure.get("hook", {})
    print(f"  Hook ({hook.get('duration', '?')}): {hook.get('content', '')[:60]}")
    print(f"  Body sections: {len(structure.get('body', []))}")
    ending = structure.get("ending", {})
    print(f"  Ending ({ending.get('duration', '?')}): {ending.get('content', '')[:60]}")
    
    print("\n【镜头脚本】")
    shots = final_output.get("shot_list", [])
    for shot in shots:
        print(f"  Shot {shot.get('shot_id')}: [{shot.get('duration')}] {shot.get('voiceover', '')[:60]}")
    
    print("\n【标题候选】")
    for i, t in enumerate(final_output.get("title_suggestions", []), 1):
        print(f"  {i}. {t}")
    
    print("\n【Hashtags】")
    print(f"  {' '.join(final_output.get('hashtags', []))}")
    
    print("\n【审核评分】")
    review = final_output.get("review", {})
    print(f"  综合分: {review.get('score')}")
    feedback = review.get("feedback", {}) or {}
    if feedback.get("strengths"):
        print(f"  优点:")
        for s in feedback["strengths"][:3]:
            print(f"    + {s}")
    if feedback.get("weaknesses"):
        print(f"  问题:")
        for w in feedback["weaknesses"][:3]:
            print(f"    - {w}")
    if feedback.get("suggestions"):
        print(f"  建议:")
        for s in feedback["suggestions"][:3]:
            print(f"    → {s}")
    
    if final_output.get("warnings"):
        print("\n【警告】")
        for w in final_output["warnings"]:
            print(f"  ! {w}")
    
    # 保存完整 JSON 到文件,方便后续查看
    output_file = f"output_{int(time.time())}.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(final_output, f, ensure_ascii=False, indent=2)
    print(f"\n完整结果已保存到 {output_file}")


if __name__ == "__main__":
    main()