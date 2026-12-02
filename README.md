# ADK Agentic Patterns（Google ADK + DeepSeek 智能体设计模式实战系列）

这是一个基于 **Google ADK（Agent Development Kit）** 与 **DeepSeek（通过 LiteLLM 接入）** 实战演练 AI Agent 设计模式的公开学习代码仓库，配套本系列原创中文讲解视频使用。

## 系列规划

- **EP01：基础与工作流编排模式**（[ep01-single-sequential-parallel/](./ep01-single-sequential-parallel/)）
  - **Single Agent（单智能体）**：工具调用、Tracing 观察与复杂流程失控痛点
  - **Sequential Agent（顺序智能体）**：固定流水线编排与 `Session State`（`output_key` / `{state}`）短期记忆传递
  - **Parallel Agent（并行智能体）**：多子智能体并发搜索 + `SequentialAgent` 聚合收敛降延迟
- **EP02：进阶动态架构模式**（后续更新）
  - **Loop & Critique（循环评审模式）**
  - **Orchestrator / Coordinator（编排器/协调器动态路由）**
  - **Agent as a Tool（将智能体作为工具）**

## 快速开始

```bash
cp .env.example .env
# 在 .env 中填入你的 DEEPSEEK_API_KEY
```

后续每集子目录均配有独立运行说明与 `adk web` 演示指南。

## 参考来源与开源协议

- 架构与学习灵感参考：[Google Cloud Tech - AI agent design patterns](https://www.youtube.com/watch?v=GDm_uH6VxPY) 及 [Google ADK 官方文档](https://google.github.io/adk-docs/)
- 本仓库代码遵循 [Apache-2.0](./LICENSE) 开源协议。
