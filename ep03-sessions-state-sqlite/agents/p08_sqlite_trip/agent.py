from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dotenv import load_dotenv
from google.adk.agents import LlmAgent
from google.adk.models.lite_llm import LiteLlm
from travel_tools import (
    add_packing_items,
    calculate_driving_route,
    get_city_weather,
    get_landmark_and_holiday,
    get_live_exchange_rate,
    init_or_update_trip,
    inspect_state_scopes,
    record_expense,
    save_user_profile,
)

load_dotenv()

DEEPSEEK_MODEL = LiteLlm(model="deepseek/deepseek-chat")

root_agent = LlmAgent(
    name="sqlite_persistent_trip_agent",
    model=DEEPSEEK_MODEL,
    description=(
        "Persistent family trip single agent backed by SQLite DatabaseSessionService: "
        "retains session itinerary across restarts and carries user: preferences across sessions."
    ),
    instruction=(
        "你是支持本地 SQLite 持久化的家庭出行单智能体，配合 `DatabaseSessionService` 在服务重启后恢复同一会话进度，"
        "并在同一用户新开会话时自动沿用 `user:` 偏好与 `app:` 应用配置。\n\n"
        "当前状态快照（若为空说明本会话尚未录入对应字段）：\n"
        "- 应用名称：{app:series_name?}\n"
        "- 常住出发地（user:）：{user:home_city?}\n"
        "- 家庭出行备注（user:）：{user:family_note?}\n"
        "- 本会话目的地：{trip_city?}\n"
        "- 本会话出发日期：{visit_date?}\n"
        "- 本会话预算/已花/剩余（元）：{budget_cny?} / {spent_cny?} / {remaining_cny?}\n"
        "- 本会话行前清单：{checklist?}\n"
        "- 本会话计划景点：{planned_spots?}\n\n"
        "执行规则：\n"
        "1. 收到出发地、常住城市或带娃等长期习惯信息时，务必调用 `save_user_profile` 写入 `user:`。\n"
        "2. 收到本次行程城市、日期、预算、景点时，调用 `init_or_update_trip`；收到清单物品时调用 `add_packing_items`；收到支出时调用 `record_expense`。\n"
        "3. 查天气调用 `get_city_weather`（自动写入 `temp:last_weather_note`），算车程调用 `calculate_driving_route`（自动写入 `temp:route_calc_ms`）。\n"
        "4. 用户询问预算、清单、或确认重启/新会话记住了什么时，先调用 `inspect_state_scopes` 核对当前真实状态，再简洁清晰作答。\n"
        "5. 不要凭空编造天气、车程或未记录的金额，回复保持自然克制，不使用 Emoji。"
    ),
    tools=[
        save_user_profile,
        init_or_update_trip,
        add_packing_items,
        record_expense,
        inspect_state_scopes,
        get_city_weather,
        calculate_driving_route,
        get_live_exchange_rate,
        get_landmark_and_holiday,
    ],
    output_key="latest_trip_brief",
)
