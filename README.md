# ADK Agentic Patterns（Google ADK + DeepSeek 智能体设计模式实战系列）

这是一个基于 **Google ADK（Agent Development Kit）** 与 **DeepSeek（通过 LiteLLM 接入）** 实战演练 AI Agent 设计模式的公开学习代码仓库，配套本系列原创中文讲解视频使用。

## 系列规划（7 集实战路线）

按 **编排模式 → 记忆与持久化 → MCP 生态 → 自动化评测** 体系推进：

- **EP01：基础与工作流编排模式**（[ep01-single-sequential-parallel/](./ep01-single-sequential-parallel/)）
  - **Single Agent（单智能体）**：工具调用、Tracing 观察与复杂流程失控痛点
  - **Sequential Agent（顺序智能体）**：固定流水线编排与 `Session State`（`output_key` / `{state}`）短期记忆传递
  - **Parallel Agent（并行智能体）**：多子智能体并发查询 + `SequentialAgent` 聚合收敛降延迟
- **EP02：进阶动态架构模式**（[ep02-loop-coordinator-agent-tool/](./ep02-loop-coordinator-agent-tool/)）
  - **Loop & Critique（循环评审模式）**：`LoopAgent` 迭代打磨住宿通勤硬约束 + `exit_loop` 达标退出
  - **Orchestrator / Coordinator（编排器/协调器动态路由）**：顶层 `LlmAgent` 挂载 `sub_agents` 按意图 `transfer_to_agent` 放权委派
  - **Agent as a Tool（将智能体作为工具）**：`AgentTool` 封装专职子智能体，主智能体全程掌控状态并单轮多工具协同汇总
- **EP03：短期记忆与本地持久化**（[ep03-sessions-state-sqlite/](./ep03-sessions-state-sqlite/)）
  - `Sessions` / `State` 原理 + SQLite 本地持久化，重启 `adk web` 对话与行程状态不丢失
- **EP04：跨会话长期记忆**（规划中）
  - 基于 ADK `MemoryService` 接口的本地轻量长期记忆，跨会话自动召回家庭出行偏好
- **EP05：接入外部 MCP Server**（规划中）
  - 使用 `MCPToolset` 为出行管家免胶水接入现成外部 MCP 工具生态
- **EP06：自建标准 MCP Server**（规划中）
  - 将本系列天气、路程、汇率与节假日工具封装为标准 MCP Server，供多客户端复用
- **EP07：智能体自动化评测收官**（规划中）
  - 工具调用轨迹（Trajectory）评测理念 + `adk web` Evals 面板与 `adk eval` 实战质量门禁

## 快速开始

```bash
cp .env.example .env
# 在 .env 中填入你的 DEEPSEEK_API_KEY
```

后续每集子目录均配有独立运行说明与 `adk web` 演示指南。

## 参考来源与开源协议

- 架构与学习灵感参考：[Google Cloud Tech - AI agent design patterns](https://www.youtube.com/watch?v=GDm_uH6VxPY) 及 [Google ADK 官方文档](https://google.github.io/adk-docs/)
- 本仓库代码遵循 [Apache-2.0](./LICENSE) 开源协议。
