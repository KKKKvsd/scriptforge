/**
 * 最终脚本展示组件。
 * 三个区块:核心信息 / 镜头脚本 / 标题与标签
 */

import { Copy } from "lucide-react";
import type { ScriptResult } from "../lib/api";

type Props = {
  result: ScriptResult;
};

export default function ScriptResultPanel({ result }: Props) {
  const { topic, duration_estimate, shot_list, title_suggestions, hashtags, review } = result;

  function copyAll() {
    const text = formatAsText(result);
    navigator.clipboard.writeText(text);
    alert("已复制完整脚本到剪贴板");
  }

  return (
    <div className="space-y-6">
      {/* 头部:选题 + 评分 */}
      <div className="bg-white border border-zinc-200 rounded-xl p-6">
        <div className="flex items-start justify-between gap-4">
          <div className="flex-1 min-w-0">
            <p className="text-xs text-zinc-500 uppercase tracking-wide">视频选题</p>
            <h2 className="text-xl font-semibold text-zinc-900 mt-1">{topic.title}</h2>
            <p className="text-sm text-zinc-600 mt-2">
              <span className="text-zinc-500">切入角度:</span> {topic.angle}
            </p>
            <p className="text-sm text-zinc-600 mt-1">
              <span className="text-zinc-500">传播力:</span> {topic.appeal}
            </p>
          </div>
          
          <div className="flex flex-col items-end gap-1">
            <div className={`text-3xl font-bold ${review.score >= 7 ? "text-green-600" : "text-amber-600"}`}>
              {review.score.toFixed(1)}
            </div>
            <div className="text-xs text-zinc-500">综合评分</div>
            {review.iterations_used > 0 && (
              <div className="text-xs text-blue-600 mt-1">优化 {review.iterations_used} 次</div>
            )}
          </div>
        </div>
        
        <div className="flex items-center gap-4 mt-4 pt-4 border-t border-zinc-100 text-sm text-zinc-600">
          <span>时长 {duration_estimate}</span>
          <span>·</span>
          <span>{shot_list.length} 个镜头</span>
        </div>
      </div>

      {/* 镜头脚本 */}
      <div className="bg-white border border-zinc-200 rounded-xl p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-semibold text-zinc-900">镜头脚本</h3>
          <button
            onClick={copyAll}
            className="text-xs text-zinc-600 hover:text-zinc-900 flex items-center gap-1"
          >
            <Copy className="w-3 h-3" />
            复制全文
          </button>
        </div>
        
        <div className="space-y-3">
          {shot_list.map((shot) => (
            <div key={shot.shot_id} className="border-l-2 border-zinc-200 pl-4">
              <div className="flex items-center gap-2 text-xs text-zinc-500">
                <span className="font-mono">Shot {shot.shot_id}</span>
                <span>·</span>
                <span>{shot.duration}</span>
                <span>·</span>
                <span className="px-1.5 py-0.5 bg-zinc-100 rounded">{shot.scene_type}</span>
              </div>
              <p className="text-sm text-zinc-900 mt-1.5 font-medium">"{shot.voiceover}"</p>
              <p className="text-xs text-zinc-500 mt-1">📷 {shot.visual}</p>
              {shot.subtitle && (
                <p className="text-xs text-zinc-500 mt-0.5">字幕: {shot.subtitle}</p>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* 标题候选 + Hashtags */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="bg-white border border-zinc-200 rounded-xl p-6">
          <h3 className="font-semibold text-zinc-900 mb-3">标题候选</h3>
          <ul className="space-y-2">
            {title_suggestions.map((title, i) => (
              <li key={i} className="text-sm text-zinc-700 flex gap-2">
                <span className="text-zinc-400">{i + 1}.</span>
                <span>{title}</span>
              </li>
            ))}
          </ul>
        </div>
        
        <div className="bg-white border border-zinc-200 rounded-xl p-6">
          <h3 className="font-semibold text-zinc-900 mb-3">Hashtags</h3>
          <div className="flex flex-wrap gap-2">
            {hashtags.map((tag, i) => (
              <span
                key={i}
                className="text-xs bg-blue-50 text-blue-700 px-2 py-1 rounded-full"
              >
                {tag}
              </span>
            ))}
          </div>
        </div>
      </div>

      {/* 审核反馈 */}
      {(review.feedback.strengths.length > 0 || review.feedback.weaknesses.length > 0) && (
        <div className="bg-white border border-zinc-200 rounded-xl p-6">
          <h3 className="font-semibold text-zinc-900 mb-3">审核反馈</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
            {review.feedback.strengths.length > 0 && (
              <div>
                <h4 className="text-xs text-green-700 uppercase tracking-wide mb-2">优点</h4>
                <ul className="space-y-1">
                  {review.feedback.strengths.map((s, i) => (
                    <li key={i} className="text-zinc-700">+ {s}</li>
                  ))}
                </ul>
              </div>
            )}
            {review.feedback.weaknesses.length > 0 && (
              <div>
                <h4 className="text-xs text-amber-700 uppercase tracking-wide mb-2">待改进</h4>
                <ul className="space-y-1">
                  {review.feedback.weaknesses.map((w, i) => (
                    <li key={i} className="text-zinc-700">- {w}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function formatAsText(result: ScriptResult): string {
  const lines: string[] = [];
  lines.push(`# ${result.topic.title}\n`);
  lines.push(`**时长**: ${result.duration_estimate}`);
  lines.push(`**评分**: ${result.review.score.toFixed(1)}/10\n`);
  lines.push(`## 镜头脚本\n`);
  result.shot_list.forEach(shot => {
    lines.push(`### Shot ${shot.shot_id} (${shot.duration})`);
    lines.push(`- 画面: ${shot.visual}`);
    lines.push(`- 口播: "${shot.voiceover}"`);
    lines.push(`- 字幕: ${shot.subtitle}\n`);
  });
  lines.push(`## 标题候选`);
  result.title_suggestions.forEach((t, i) => lines.push(`${i + 1}. ${t}`));
  lines.push(`\n## Hashtags`);
  lines.push(result.hashtags.join(" "));
  return lines.join("\n");
}