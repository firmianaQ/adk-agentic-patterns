# EP01：Single / Sequential / Parallel Agent（Google ADK + DeepSeek）

本目录是 **ADK Agentic Patterns** 系列第 1 集的可运行示例，基于 **Google ADK (`google-adk`)** 与 **DeepSeek (`deepseek/deepseek-chat` via LiteLLM)**，用三个日常出行场景演练最核心的三种智能体编排模式。

所有工具均通过 Python 标准库直连 Open-Meteo、OSM/OSRM、ExchangeRate-API、维基百科与节假日公开服务，配置好 `DEEPSEEK_API_KEY` 即可运行。

## 模式一览

| Agent 目录 | 编排模式 | 日常出行场景与核心机制 |
| :--- | :--- | :--- |
| [`agents/p01_single_agent`](./agents/p01_single_agent/agent.py) | **Single Agent** | **日常带娃出门助手**：单个 `LlmAgent` 挂载天气、空气质量、节假日与驾车路程 4 个查询工具，演示单智能体自主循环 |
| [`agents/p02_sequential_agent`](./agents/p02_sequential_agent/agent.py) | **Sequential Agent** | **杭州一日游定序 → 逐段算车程**：Step 1 结合天气与景点百科敲定顺序存入 `day_plan` → Step 2 读取 `{day_plan}` 逐段测算站间公里数与耗时 |
| [`agents/p03_parallel_agent`](./agents/p03_parallel_agent/agent.py) | **Parallel Agent (Fan-out / Fan-in)** | **东京周末游同步筹备小组**：`ParallelAgent` 并发查询天气、汇率与景点假期，再由汇总智能体输出出行简报 |

## 快速运行

```bash
cd ep01-single-sequential-parallel

# 1. 创建环境并安装依赖
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python -r pyproject.toml

# 2. 配置 DeepSeek API Key
cp ../.env.example .env
# 编辑 .env 填入 DEEPSEEK_API_KEY=...

# 3. 启动 ADK Web UI
.venv/bin/adk web agents --port 8000
```

浏览器打开 `http://127.0.0.1:8000` 后，在左上角下拉框切换 `p01_single_agent`、`p02_sequential_agent` 或 `p03_parallel_agent`，可在右侧 **Events / Traces** 与左侧 **State** 面板实时观察工具调用链、并发瀑布流与 Session State 键值变化。

### 推荐演示提问

- **p01_single_agent**：`我明天（2026-12-04）打算从北京站开车带娃去奥林匹克森林公园玩半天，帮我查一下北京天气、空气质量、明天是不是节假日，再算一下开车要多久，顺便给大人和孩子穿衣带物建议。`
- **p02_sequential_agent**：`帮我规划明天（2026-12-04）从杭州东站出发的杭州一日游，备选景点有雷峰塔、灵隐寺和西溪国家湿地公园。先查天气和景点资料敲定合理顺序，再帮我算清每一段车程和要带的衣物。`
- **p03_parallel_agent**：`这周六（2026-12-05）准备带家人去东京浅草寺一带周末游，预算 5000 元人民币，请同时帮我查东京天气、今天人民币换日元的汇率、浅草寺简介和当天节假日情况，最后汇总成一份行前简报。`

## 参考来源与开源协议

- 架构与学习灵感参考：[Google Cloud Tech - AI agent design patterns](https://www.youtube.com/watch?v=GDm_uH6VxPY) 及 [Google ADK 官方文档](https://google.github.io/adk-docs/)
- 代码遵循仓库根目录 [Apache-2.0](../LICENSE) 开源协议。
