/**
 * App.tsx
 * 
 * 单页面应用主组件。
 * 流程:
 *   1. 用户输入 topic + style
 *   2. 点击生成 → streamScript() → 实时更新 5 个 Agent 状态
 *   3. 收到 done 事件后展示完整脚本
 */

import { useState } from "react";
import { Sparkles, Send, AlertCircle } from "lucide-react";
import AgentCard from "./components/AgentCard";
import type { AgentStatus } from "./components/AgentCard";
import ScriptResultPanel from "./components/ScriptResult";
import { streamScript } from "./lib/api";
import type { ScriptResult, StreamEvent } from "./lib/api";

// Agent 元数据,前端展示用
const AGENTS = [
  { key: "topic", name: "选题策划", description: "产出 3 个差异化选题候选" },
  { key: "select_topic", name: "选题决策", description: "从候选中选择最佳选题" },
  { key: "structure", name: "结构设计", description: "设计 hook + 主体 + 结尾" },
  { key: "script", name: "文案创作", description: "生成镜头脚本与口播" },
  { key: "review", name: "质量审核", description: "多维度评分与反馈" },
  { key: "optimize", name: "定向优化", description: "根据反馈精准修改(必要时)" },
  { key: "finalize", name: "汇总输出", description: "打包最终脚本" },
];

const QUICK_INPUTS = [
  "程序员加班",
  "外卖小哥的一天",
  "大学室友潜规则",
  "上班通勤的痛",
];

export default function App() {
  const [userInput, setUserInput] = useState("");
  const [style, setStyle] = useState("幽默吐槽");
  const [agentStatus, setAgentStatus] = useState<Record<string, AgentStatus>>({});
  const [agentPreview, setAgentPreview] = useState<Record<string, any>>({});
  const [iteration, setIteration] = useState(0);
  const [result, setResult] = useState<ScriptResult | null>(null);
  const [error, setError] = useState("");
  const [isRunning, setIsRunning] = useState(false);

  function resetState() {
    setAgentStatus({});
    setAgentPreview({});
    setIteration(0);
    setResult(null);
    setError("");
  }

  async function handleGenerate() {
    if (!userInput.trim()) {
      setError("请输入视频主题");
      return;
    }

    resetState();
    setIsRunning(true);

    try {
      await streamScript(userInput.trim(), style, handleEvent);
    } catch (err: any) {
      setError(`生成失败: ${err?.message || "未知错误"}`);
    } finally {
      setIsRunning(false);
    }
  }

  function handleEvent(event: StreamEvent) {
    switch (event.type) {
      case "agent_start":
        setAgentStatus((prev) => ({ ...prev, [event.data.agent]: "running" }));
        break;

      case "agent_done":
        setAgentStatus((prev) => ({ ...prev, [event.data.agent]: "done" }));
        setAgentPreview((prev) => ({ ...prev, [event.data.agent]: event.data.preview }));
        break;

      case "iteration":
        setIteration(event.data.round);
        // review 进入新一轮时,把 review 和 optimize 重置成 running
        setAgentStatus((prev) => ({
          ...prev,
          review: "running",
          optimize: "running",
        }));
        break;

      case "error":
        setError(event.data.message);
        break;

      case "done":
        setResult(event.data);
        break;

      case "status":
        // 普通状态消息,日志即可
        console.log("[Status]", event.data.message);
        break;
    }
  }

  return (
    <div className="min-h-screen bg-zinc-50">
      {/* 顶部 */}
      <header className="border-b border-zinc-200 bg-white">
        <div className="max-w-5xl mx-auto px-6 py-5">
          <div className="flex items-center gap-2">
            <Sparkles className="w-6 h-6 text-blue-600" />
            <h1 className="text-xl font-bold text-zinc-900">ScriptForge</h1>
            <span className="text-xs text-zinc-500 font-mono ml-2">Multi-Agent 短视频脚本工坊</span>
          </div>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-6 py-8">
        {/* 输入区 */}
        <section className="bg-white border border-zinc-200 rounded-xl p-6">
          <h2 className="font-semibold text-zinc-900 mb-4">输入视频想法</h2>
          
          <div className="space-y-4">
            <div>
              <label className="text-xs text-zinc-600 uppercase tracking-wide">主题</label>
              <input
                type="text"
                value={userInput}
                onChange={(e) => setUserInput(e.target.value)}
                placeholder="例如:程序员加班"
                disabled={isRunning}
                className="w-full mt-1 px-3 py-2 border border-zinc-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-zinc-100"
                onKeyDown={(e) => e.key === "Enter" && !isRunning && handleGenerate()}
              />
              
              <div className="flex flex-wrap gap-2 mt-2">
                {QUICK_INPUTS.map((q) => (
                  <button
                    key={q}
                    onClick={() => setUserInput(q)}
                    disabled={isRunning}
                    className="text-xs px-2 py-1 border border-zinc-200 rounded-full hover:bg-zinc-50 disabled:opacity-50"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="text-xs text-zinc-600 uppercase tracking-wide">风格</label>
              <select
                value={style}
                onChange={(e) => setStyle(e.target.value)}
                disabled={isRunning}
                className="w-full mt-1 px-3 py-2 border border-zinc-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-zinc-100"
              >
                <option value="幽默吐槽">幽默吐槽</option>
                <option value="温情">温情</option>
                <option value="干货分享">干货分享</option>
                <option value="反转剧情">反转剧情</option>
              </select>
            </div>

            <button
              onClick={handleGenerate}
              disabled={isRunning || !userInput.trim()}
              className="w-full bg-zinc-900 hover:bg-zinc-800 disabled:bg-zinc-400 text-white font-medium py-2.5 rounded-lg flex items-center justify-center gap-2"
            >
              <Send className="w-4 h-4" />
              {isRunning ? "生成中..." : "生成脚本"}
            </button>
          </div>

          {error && (
            <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded-lg flex items-start gap-2">
              <AlertCircle className="w-4 h-4 text-red-600 mt-0.5 flex-shrink-0" />
              <span className="text-sm text-red-700">{error}</span>
            </div>
          )}
        </section>

        {/* Agent 工作进度 */}
        {(isRunning || Object.keys(agentStatus).length > 0) && (
          <section className="mt-6">
            <div className="flex items-center justify-between mb-3">
              <h2 className="font-semibold text-zinc-900">Multi-Agent 工作流</h2>
              {iteration > 0 && (
                <span className="text-xs px-2 py-1 bg-blue-100 text-blue-700 rounded-full">
                  Review-Loop 第 {iteration} 轮
                </span>
              )}
            </div>
            
            <div className="space-y-2">
              {AGENTS.map((agent) => (
                <AgentCard
                  key={agent.key}
                  englishName={agent.key}
                  name={agent.name}
                  description={agent.description}
                  status={agentStatus[agent.key] || "idle"}
                  preview={agentPreview[agent.key]}
                />
              ))}
            </div>
          </section>
        )}

        {/* 最终结果 */}
        {result && (
          <section className="mt-6">
            <h2 className="font-semibold text-zinc-900 mb-3">生成结果</h2>
            <ScriptResultPanel result={result} />
          </section>
        )}
      </main>

      <footer className="mt-12 py-6 text-center text-xs text-zinc-500">
        ScriptForge · Powered by LangGraph + GPT
      </footer>
    </div>
  );
}