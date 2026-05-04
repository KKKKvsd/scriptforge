/**
 * src/lib/api.ts
 * 
 * 后端 API 调用封装。核心是 streamScript 函数,跟后端 SSE 端点对话。
 */

// SSE 事件类型,跟后端定义一一对应
export type StreamEvent =
  | { type: "status"; data: { message: string } }
  | { type: "agent_start"; data: { agent: string } }
  | { type: "agent_done"; data: { agent: string; preview: Record<string, any> } }
  | { type: "iteration"; data: { round: number; reason: string } }
  | { type: "error"; data: { message: string; detail?: string } }
  | { type: "done"; data: ScriptResult };

// 最终脚本数据结构
export type ScriptResult = {
  topic: {
    title: string;
    angle: string;
    appeal: string;
  };
  duration_estimate: string;
  structure: {
    hook: { duration: string; content: string; technique: string };
    body: Array<{
      section_title: string;
      duration: string;
      key_points: string[];
    }>;
    ending: { duration: string; content: string; call_to_action: string };
  };
  shot_list: Array<{
    shot_id: number;
    duration: string;
    scene_type: string;
    visual: string;
    voiceover: string;
    subtitle: string;
  }>;
  title_suggestions: string[];
  hashtags: string[];
  review: {
    score: number;
    feedback: {
      strengths: string[];
      weaknesses: string[];
      suggestions: string[];
    };
    iterations_used: number;
  };
  warnings: string[];
};

/**
 * 调用流式生成接口。
 * 
 * @param userInput  视频主题想法
 * @param style      风格偏好
 * @param onEvent    每收到一个 SSE 事件就回调一次
 */
export async function streamScript(
  userInput: string,
  style: string,
  onEvent: (event: StreamEvent) => void,
  signal?: AbortSignal
): Promise<void> {
  const baseUrl = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8001";
  
  const response = await fetch(`${baseUrl}/api/v1/script/generate/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      user_input: userInput,
      style_preference: style,
    }),
    signal,
  });

  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`);
  }

  if (!response.body) {
    throw new Error("ReadableStream not supported");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });

    // SSE 协议:消息以 \n\n 分隔
    const messages = buffer.split("\n\n");
    buffer = messages.pop() ?? "";

    for (const msg of messages) {
      if (!msg.trim()) continue;
      const dataLines = msg
        .split("\n")
        .filter((line) => line.startsWith("data: "))
        .map((line) => line.slice(6));

      if (dataLines.length === 0) continue;

      try {
        const event = JSON.parse(dataLines.join("\n")) as StreamEvent;
        onEvent(event);
      } catch (e) {
        console.warn("Failed to parse SSE event:", dataLines, e);
      }
    }
  }
}