/**
 * Agent 状态卡片。
 * 4 个状态:idle (待开始) / running (跑动中) / done (完成) / error (失败)
 */

import { Check, Loader2, X, Circle } from "lucide-react";

export type AgentStatus = "idle" | "running" | "done" | "error";

type Props = {
  name: string;            // Agent 中文名,如 "选题"
  englishName: string;     // 后端 node 名,如 "topic"
  description: string;     // 一句话说明
  status: AgentStatus;
  preview?: Record<string, any>;  // agent_done 时后端推的预览数据
};

export default function AgentCard({ name, englishName, description, status, preview }: Props) {
  const statusConfig = {
    idle: {
      icon: <Circle className="w-5 h-5 text-zinc-300" />,
      bg: "bg-white",
      border: "border-zinc-200",
      text: "text-zinc-400",
    },
    running: {
      icon: <Loader2 className="w-5 h-5 text-blue-500 animate-spin" />,
      bg: "bg-blue-50",
      border: "border-blue-300",
      text: "text-blue-700",
    },
    done: {
      icon: <Check className="w-5 h-5 text-green-600" />,
      bg: "bg-green-50",
      border: "border-green-300",
      text: "text-green-700",
    },
    error: {
      icon: <X className="w-5 h-5 text-red-600" />,
      bg: "bg-red-50",
      border: "border-red-300",
      text: "text-red-700",
    },
  };

  const cfg = statusConfig[status];

  return (
    <div className={`${cfg.bg} ${cfg.border} border rounded-xl p-4 transition-all duration-300`}>
      <div className="flex items-start gap-3">
        <div className="mt-0.5">{cfg.icon}</div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <h3 className={`font-semibold ${cfg.text}`}>{name}</h3>
            <span className="text-xs text-zinc-400 font-mono">{englishName}</span>
          </div>
          <p className="text-sm text-zinc-600 mt-1">{description}</p >
          
          {/* 完成后展示 preview 数据 */}
          {status === "done" && preview && Object.keys(preview).length > 0 && (
            <div className="mt-2 pt-2 border-t border-green-200">
              {renderPreview(preview)}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

/**
 * 根据 preview 字段动态展示。
 * 字段名跟 workflow.py 里 _build_preview 函数的产出对齐。
 */
function renderPreview(preview: Record<string, any>) {
  const items: string[] = [];
  
  if (preview.candidates_count !== undefined) {
    items.push(`产出 ${preview.candidates_count} 个候选`);
  }
  if (preview.first_title) {
    items.push(`第一候选: ${preview.first_title}`);
  }
  if (preview.chosen_title) {
    items.push(`选定: ${preview.chosen_title}`);
  }
  if (preview.duration) {
    items.push(`时长: ${preview.duration}`);
  }
  if (preview.sections_count !== undefined) {
    items.push(`分 ${preview.sections_count} 个段落`);
  }
  if (preview.shots_count !== undefined) {
    items.push(`生成 ${preview.shots_count} 个镜头`);
  }
  if (preview.titles_count !== undefined) {
    items.push(`${preview.titles_count} 个标题候选`);
  }
  if (preview.score !== undefined) {
    items.push(`评分: ${preview.score}/10`);
  }
  if (preview.iteration !== undefined) {
    items.push(`第 ${preview.iteration} 次优化`);
  }
  
  return (
    <div className="text-xs text-zinc-600 space-y-0.5">
      {items.map((item, i) => (
        <div key={i}>• {item}</div>
      ))}
    </div>
  );
}