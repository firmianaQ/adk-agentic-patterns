# EP03：Sessions & State + SQLite Persistence（Google ADK + DeepSeek）

本目录是 **ADK Agentic Patterns** 系列第 3 集的可运行示例，基于 **Google ADK (`google-adk`)** 与 **DeepSeek (`deepseek/deepseek-chat` via LiteLLM)**，承接 EP01–EP02 的日常出行主线，演练 **Sessions & State（短期记忆与四类作用域）** 以及 **DatabaseSessionService（SQLite 本地持久化）**。

所有出行查询工具均通过 Python 标准库直连 Open-Meteo、OSM/OSRM、ExchangeRate-API、维基百科与节假日公开服务，配置好 `DEEPSEEK_API_KEY` 即可运行。

## 示例一览

| 目录 / 脚本 | 核心机制 | 日常出行场景与演示重点 |
| :--- | :--- | :--- |
| [`agents/p07_session_state`](./agents/p07_session_state/agent.py) | **Sessions & State（四类作用域）** | **杭州周末筹备单智能体**：在对话中通过 `ToolContext.state` 分别读写默认 `session`、`user:`、`app:` 与 `temp:` 四个作用域，直观对比持久化字段与单轮临时字段 |
| [`agents/p08_sqlite_trip`](./agents/p08_sqlite_trip/agent.py) | **SQLite Persistence（本地持久化）** | **可重启的家庭出行单智能体**：配合 `DatabaseSessionService` 与 `adk web --session_service_uri`，演示服务重启后同一会话行程/预算/清单不丢失，以及新开会话自动沿用 `user:` 偏好 |
| [`demo_persistence.py`](./demo_persistence.py) | **InMemory vs SQLite 端到端对照脚本** | 自动对比 `InMemorySessionService` 重启丢失与 `DatabaseSessionService` 重启恢复、跨会话 `user:` 共享与 `session` 隔离，并巡检 SQLite 实际数据表结构 |

## State 四类作用域说明

| 前缀 | 作用域 | 本示例写入的键 | 生命周期 |
| :--- | :--- | :--- | :--- |
| 无前缀 | `session`（当前会话） | `trip_city`, `visit_date`, `budget_cny`, `spent_cny`, `remaining_cny`, `checklist`, `planned_spots` | 绑定单个 `session_id`，跨会话隔离 |
| `user:` | 用户级（跨会话） | `user:home_city`, `user:family_note` | 同一 `user_id` 下所有会话共享 |
| `app:` | 应用级（全局） | `app:series_name`, `app:default_currency` | 同一 `app_name` 下所有用户与会话共享 |
| `temp:` | 临时级（单次调用） | `temp:last_weather_note`, `temp:route_calc_ms` | 仅当前 invocation 可见，结束后自动清空不落库 |

## 快速运行

```bash
cd ep03-sessions-state-sqlite

# 1. 创建环境并安装依赖
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python -r pyproject.toml

# 2. 配置 DeepSeek API Key
cp ../.env.example .env
# 编辑 .env 填入 DEEPSEEK_API_KEY=...

# 3. 方式一：运行端到端持久化对照脚本（含 InMemory vs SQLite 与表结构巡检）
.venv/bin/python demo_persistence.py

# 4. 方式二：启动带 SQLite 持久化的 ADK Web UI
.venv/bin/adk web agents --port 8000 --session_service_uri sqlite+aiosqlite:///./trip_sessions.db
```

浏览器打开 `http://127.0.0.1:8000` 后，在左上角下拉框切换 `p07_session_state` 或 `p08_sqlite_trip`，可在右侧 **Events / Traces** 与左侧 **State** 面板实时查看四个作用域的变化；停止并重新执行 `adk web` 后，在左侧 **Sessions** 列表中点回原会话即可验证状态完整保留。

### 推荐演示提问

- **p07_session_state（四类作用域读写与对照）**：
  - 第 1 轮：`我常住上海虹桥，平时带 1 位娃出行。计划 2026-12-08 去杭州西湖玩两天，预算 1500 元，先把雨伞和儿童水壶加入行前清单，再查一下杭州未来三天天气。`
  - 第 2 轮：`帮我记一笔高铁票支出 146 元，然后调用状态检查工具，按 session、user:、app:、temp: 四个作用域告诉我现在分别存了什么。`
- **p08_sqlite_trip（重启恢复 + 跨会话 `user:` 沿用）**：
  - 会话 1 · 第 1 轮：`计划 2026-12-08 带 1 位娃从上海虹桥出发去杭州西湖两日游，预算 1500 元，把雨伞和儿童水壶加入行前清单。`
  - （重启 `adk web` 后切回会话 1）第 2 轮：`核对预算还剩多少，查明天杭州天气，再算西湖到灵隐寺的车程。`
  - （点击 **New Session** 新开会话 2）第 3 轮：`这是我新开的对话，请问你还记得我的常住出发地和家庭出行备注吗？另外当前新会话里有没有之前杭州行程的清单？`

## 参考来源与开源协议

- 架构与学习灵感参考：[Google Cloud Tech - How to add short-term memory to your AI agent](https://www.youtube.com/watch?v=vfVcDUCucSs)、[How to add persistent memory to your AI agent](https://www.youtube.com/watch?v=HDqzJJhZsxw) 及 [Google ADK 官方文档](https://google.github.io/adk-docs/sessions/)
- 代码遵循仓库根目录 [Apache-2.0](../LICENSE) 开源协议。
