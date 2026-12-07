# EP02：Loop / Coordinator / Agent as a Tool（Google ADK + DeepSeek）

本目录是 **ADK Agentic Patterns** 系列第 2 集的可运行示例，基于 **Google ADK (`google-adk`)** 与 **DeepSeek (`deepseek/deepseek-chat` via LiteLLM)**，承接 EP01 的日常出行主线，演练三大进阶多智能体设计模式。

所有工具均通过 Python 标准库直连 Open-Meteo、OSM/OSRM、ExchangeRate-API、维基百科与节假日公开服务，配置好 `DEEPSEEK_API_KEY` 即可运行。

## 模式一览

| Agent 目录 | 编排模式 | 日常出行场景与核心机制 |
| :--- | :--- | :--- |
| [`agents/p04_loop_agent`](./agents/p04_loop_agent/agent.py) | **Loop / Review & Critique** | **看演唱会挑住宿（硬性通勤 ≤ 15 分钟）**：`LoopAgent` 包裹生成器与评审员，首轮试算虹桥站超时打回，次轮自动改选场馆附近商圈复测达标后调用 `exit_loop` 结束 |
| [`agents/p05_coordinator_agent`](./agents/p05_coordinator_agent/agent.py) | **Coordinator / Router** | **协调主智能体（动态委派）**：顶层 `LlmAgent` 挂载杭州顺序小队、东京并行小队与多币种预算子智能体作为 `sub_agents`，按多轮对话意图动态 `transfer_to_agent` 放权委派 |
| [`agents/p06_agent_as_tool`](./agents/p06_agent_as_tool/agent.py) | **Agent as a Tool** | **工具化主智能体（控制权不移交）**：同样三位子智能体改用 `AgentTool` 包装，主智能体全程掌握控制权，单轮连续调取出行情报与预算核算并亲自整合最终答复 |

## 快速运行

```bash
cd ep02-loop-coordinator-agent-tool

# 1. 创建环境并安装依赖
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python -r pyproject.toml

# 2. 配置 DeepSeek API Key
cp ../.env.example .env
# 编辑 .env 填入 DEEPSEEK_API_KEY=...

# 3. 启动 ADK Web UI
.venv/bin/adk web agents --port 8000
```

浏览器打开 `http://127.0.0.1:8000` 后，在左上角下拉框切换 `p04_loop_agent`、`p05_coordinator_agent` 或 `p06_agent_as_tool`，可在右侧 **Events / Traces** 与左侧 **State** 面板观察迭代循环、`transfer_to_agent` 委派链以及 `AgentTool` 工具调用。

### 推荐演示提问

- **p04_loop_agent（循环评审）**：
  `我周末要去上海梅赛德斯-奔驰文化中心看演唱会，想先看看住上海虹桥站附近方不方便，硬性要求住处开车到场馆不能超过 15 分钟，帮我挑一个合适的住宿商圈。`
- **p05_coordinator_agent（协调器多轮路由）**：
  - 第 1 轮：`帮我规划明天（2026-12-08）从杭州东站出发的杭州一日游，备选景点有雷峰塔、灵隐寺和西溪国家湿地公园，排个顺路顺序并算清每段车程。`
  - 第 2 轮：`这周五（2026-12-11）我还打算带家人去东京浅草寺短途游，预算 5000 元人民币，帮我同时查一下东京天气、今天日元汇率、浅草寺简介和当天节假日情况。`
- **p06_agent_as_tool（复合需求连续调工具）**：
  `这周五（2026-12-11）准备带家人去东京浅草寺短途游，请先帮我准备一份出行简报（东京天气、当日日元汇率、浅草寺简介和节假日情况），再帮我按住宿 28000 日元、餐饮交通 18000 日元、门票手信 9000 日元折算成人民币总花费，核对 3500 元人民币预算够不够，最后合成一份完整攻略给我。`

## 参考来源与开源协议

- 架构与学习灵感参考：[Google Cloud Tech - 3 Advanced AI agent design patterns](https://www.youtube.com/watch?v=89KKm_a4M7A) 及 [Google ADK 官方文档](https://google.github.io/adk-docs/)
- 代码遵循仓库根目录 [Apache-2.0](../LICENSE) 开源协议。
