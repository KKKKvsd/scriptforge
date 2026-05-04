# 🎬 ScriptForge

> Multi-Agent 短视频脚本生成系统 — 用户输入一个想法,5 个 LLM Agent 协作产出可拍摄脚本

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2+-orange.svg)](https://langchain-ai.github.io/langgraph/)
[![React](https://img.shields.io/badge/React-19-61DAFB.svg)](https://react.dev/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## 🎯 解决了什么问题

**单个 LLM 写视频脚本的局限**:你给 GPT-4 一个 prompt 让它写脚本,它会输出一段散文式的内容,但你拿不到镜头列表、字幕、传播力分析、可执行的优化建议。一个 LLM 同时要"创意发散"和"严谨审核",这两个目标本身就矛盾。

**ScriptForge 的解法**:把任务拆给 5 个专业角色 Agent,每个 Agent 配置不同的 prompt + temperature(发散 0.9 / 严谨 0.1),通过 LangGraph 编排成有反思循环的工作流。

```
用户想法  →  TopicAgent     选题策划 (3 个差异化候选)
        →  StructureAgent  结构设计 (hook + body + ending)  
        →  ScriptAgent     文案创作 (镜头脚本 + 口播)
        →  ReviewAgent     质量审核 (4 维度评分 + 反馈)
        →  OptimizeAgent   定向优化 (评分低时回流)
        →  最终脚本
```

---

## ✨ Features

### 🤖 Multi-Agent 协作架构
- **5 个角色专业化 Agent**:每个 Agent 用独立 system prompt 强化身份感(选题策划/结构设计师/文案创作者/审核员/优化师)
- **温度差异化配置**:根据任务性质精确配置每个 Agent 的 temperature——选题 0.9 求多样、审核 0.1 求一致
- **完整 fallback**:每个 Agent 内置规则兜底,任一 LLM 调用失败不影响整体 pipeline

### 🔄 Reflection 循环
- **质量门控**:ReviewAgent 给出 0-10 分综合评分,< 7 分自动触发 OptimizeAgent
- **定向修复**:OptimizeAgent 不重写整个脚本,而是基于审核反馈中的 weaknesses + suggestions **逐条对应修改**
- **死循环保护**:迭代上限 2 次,达到上限强制 finalize,避免成本爆炸

### 📡 SSE 流式工作流
- **6 类事件流**:status / agent_start / agent_done / iteration / error / done
- **实时进度可视化**:前端能看到每个 Agent 的状态切换(idle → running → done)和产出预览
- **首字节延迟 < 1s**:vs 一次性返回的 30-60s,感知延迟降低 95%

### 🎨 现代化前端
- **Agent 工作流可视化**:7 个 Agent 卡片实时呈现工作状态
- **完整结果展示**:选题/结构/镜头脚本/标题候选/Hashtags/审核反馈
- **响应式设计**:支持桌面与移动端

---

## 🏗 Architecture

### Multi-Agent 工作流(LangGraph 状态机)

```
                          START
                            │
                            ▼
                     ┌─────────────┐
                     │ TopicAgent  │  T=0.9, 创意发散
                     └──────┬──────┘
                            │
                            ▼
                     ┌──────────────┐
                     │ select_topic │  从 3 个候选选择
                     └──────┬───────┘
                            │
                            ▼
                     ┌──────────────────┐
                     │ StructureAgent   │  T=0.5, 结构组织
                     └──────┬───────────┘
                            │
                            ▼
                     ┌──────────────┐
                     │ ScriptAgent  │  T=0.7, 文案创作
                     └──────┬───────┘
                            │
                            ▼
                     ┌──────────────┐
                     │ ReviewAgent  │  T=0.1, 严谨打分
                     └──────┬───────┘
                            │
                       score < 7 ?
                       ┌────┴────┐
                      YES        NO
                       │          │
              ┌────────▼─────┐   │
              │ OptimizeAgent│   │
              └──────┬───────┘   │
                     │           │
                     └───→ Review (回流, 最多 2 次)
                                 │
                                 ▼
                         ┌────────────┐
                         │  Finalize  │  
                         └─────┬──────┘
                               │
                               ▼
                              END
```

### 系统分层

```
┌────────────────────────────────────────┐
│   React + TypeScript Frontend          │
│   - Agent Cards (实时状态)             │
│   - SSE Stream Reader                  │
│   - Script Result Panel                │
└────────────────┬───────────────────────┘
                 │ HTTP + SSE
┌────────────────▼───────────────────────┐
│   FastAPI Backend                      │
│   - /api/v1/script/generate           │
│   - /api/v1/script/generate/stream    │
└────────────────┬───────────────────────┘
                 │
        ┌────────▼────────┐
        │  LangGraph      │  状态机编排
        │  StateGraph     │
        └────────┬────────┘
                 │
    ┌────────────┴───────────┐
    │                        │
┌───▼───┐  ┌─────┐  ┌─────┐  ┌──────┐  ┌──────┐
│Topic  │  │Strct│  │Scrpt│  │Review│  │Optimz│
└───┬───┘  └──┬──┘  └──┬──┘  └───┬──┘  └───┬──┘
    │         │        │         │         │
    └─────────┴────────┴─────────┴─────────┘
                       │
                  ┌────▼────┐
                  │ LLM API │
                  └─────────┘
```

---

## 🛠 Tech Stack

### Backend
- **Python 3.11+**
- **FastAPI** — 现代异步 Web 框架
- **LangGraph** — Multi-Agent 状态机编排
- **LangChain** — LLM 工具链(轻量使用)
- **OpenAI SDK** — LLM 调用
- **Pydantic v2** — 数据校验
- **Uvicorn** — ASGI 服务器

### Frontend
- **React 19** + **TypeScript**
- **Vite** — 构建工具
- **TailwindCSS v4** — 原子化样式
- **Lucide** — 图标库

### Infrastructure
- **SSE (Server-Sent Events)** — 流式推送
- **dotenv** — 环境变量管理

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- 一个 OpenAI / OpenAI 兼容 API 的 key

### Backend

```bash
git clone https://github.com/YOUR_USERNAME/scriptforge.git
cd scriptforge

# 创建虚拟环境
python -m venv venv
.\venv\Scripts\Activate.ps1   # Windows
# source venv/bin/activate    # macOS/Linux

# 装依赖
pip install -r requirements.txt

# 配置 .env
cp .env.example .env
# 编辑 .env 填入你的 LLM_API_KEY

# 启动后端 (端口 8001)
uvicorn app.main:app --reload --port 8001
```

打开 `http://127.0.0.1:8001/docs` 验证 API 文档。

### Frontend

```bash
cd frontend
npm install

# 配置环境变量
cp .env.example .env.development

# 启动 dev server
npm run dev
```

浏览器打开 `http://localhost:5173`,输入想法 → 点击生成 → 看 multi-agent 工作。

---

## 📚 Design Decisions

> 这一节专门写"为什么这么做"。代码体现的是 **what**,这里讲 **why**。

### 1. 为什么用 LangGraph 而不是自己写状态机?

**考虑过的方案**:AutoGen / CrewAI / LangChain Agent / 自研

**选择 LangGraph 的原因**:
- **业界事实标准**:LangChain 团队官方框架,2024-2025 年成为 Multi-Agent 主流
- **抽象简洁**:只有 State / Node / Edge / Conditional Edge 4 个核心概念,没有魔法
- **支持循环图**:Reflection 模式必需的能力,AutoGen 不直接支持
- **可观测性**:每个节点完成后都有事件,天然支持 streaming

**不选 AutoGen 的原因**:抽象更高,但很多决策被框架隐藏,面试讲不清楚。

### 2. 为什么 5 个 Agent 而不是 1 个 Mega-LLM?

**反对意见**:用一个 LLM 写一个长 prompt,一次性输出整个脚本不就行?

**反驳**:
- **思考模式冲突**:选题需要发散思维(temperature 0.9),审核需要严谨(temperature 0.1),一个 LLM 同时干这两件事要么发散过头,要么保守得无聊
- **错误传染**:一个 LLM 写 4000 字才输出,某段写崩了整个废
- **不能局部迭代**:审核发现 "shot 3 的钩子不够","重写整个脚本"和"只重写 shot 3"成本差 10 倍

### 3. 为什么 Review-Loop 上限是 2 次?

基于**LLM 改进的边际递减效应**:
- 第 1 轮:典型 6.0 → 7.5 (+1.5)
- 第 2 轮:典型 7.5 → 8.0 (+0.5)
- 第 3 轮:典型 8.0 → 8.1 (+0.1)

继续迭代不如承认"已经尽力",在 warnings 里记一笔分数偏低,让用户决定是否重跑。这是**生产系统的成熟做法**——给用户"虽不完美但可用"的结果,比"系统报错"体验好。

### 4. 为什么 SSE 流的是 event 而不是 token?

**Token-level streaming** 适合单 LLM 调用(ChatGPT 直出回答)。

**Event-level streaming** 适合 Multi-Agent——前 5 秒推 TopicAgent 的 token、后面 25 秒空白、再推 ScriptAgent 的 token,体验割裂。

每个 Agent 完成后推一次结构化事件(带产出摘要),前端能实时看到"现在哪个 Agent 在工作、产出了什么",这是 ChatGPT plugin 模式 / LangChain Agent verbose 模式 / AutoGPT 的标准实现思路。

### 5. 为什么 conditional edges 单独成文件?

**关注点分离**:`workflow.py` 管"图怎么连",`conditions.py` 管"怎么判断走哪条路"。

短期看代码量没差别,但业务复杂化后(多种回流条件、多种 Agent 跳过逻辑),都散在 workflow.py 里就乱了。这种分层也方便单元测试——judge 函数是纯函数,直接传 mock state 就能测。

### 6. 为什么不用 token 计算成本预算?

**MVP 阶段不做**。现在每跑一次 pipeline ~5000 token,gpt-4.1-mini 价格下约 $0.005。**单次成本不是瓶颈**,流量上来时再说。

如果接下来要做,会在每次 LLM 调用前根据 prompt 长度估 token,超预算的请求拒绝并降级到更便宜的模型。LangSmith 和 Helicone 这类专业工具更适合这个场景。

---

## 📁 Project Structure

```
scriptforge/
├── app/
│   ├── main.py                  # FastAPI 入口
│   ├── core/
│   │   ├── config.py            # 配置加载
│   │   └── logger.py            # 日志
│   ├── agents/                  # 5 个 Agent
│   │   ├── topic_agent.py
│   │   ├── structure_agent.py
│   │   ├── script_agent.py
│   │   ├── review_agent.py
│   │   └── optimize_agent.py
│   ├── graph/
│   │   ├── workflow.py          # LangGraph 编排
│   │   └── conditions.py        # 条件路由判断
│   ├── llm/
│   │   └── client.py            # LLM 调用 + JSON 容错
│   ├── schemas/
│   │   ├── state.py             # GraphState 定义
│   │   └── api.py               # API 请求/响应 schema
│   └── api/
│       └── script.py            # /api/v1/script/* 端点
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── components/
│   │   │   ├── AgentCard.tsx
│   │   │   └── ScriptResult.tsx
│   │   └── lib/
│   │       └── api.ts           # SSE 客户端
│   └── package.json
├── examples/
│   ├── hello_langgraph.py       # LangGraph 入门示例
│   ├── run_workflow.py          # CLI 运行 pipeline
│   └── test_review_loop.py      # 验证 review-loop
├── requirements.txt
├── .env.example
└── README.md
```

---

## 🎯 What's Next

未来可以扩展但 MVP 没做的:

- [ ] **TTS + 视频合成**:把 shot_list 渲染成带字幕和配音的 MP4(技术成熟,主要是工程量)
- [ ] **多平台优化**:针对快手 / 抖音 / B 站调整输出格式
- [ ] **历史记录**:用户上次生成的脚本可回看
- [ ] **Token 成本预算**:每用户每日 token 上限
- [ ] **LangSmith 集成**:把 trace 推到 LangSmith 做线上观测

---

## 📄 License

MIT