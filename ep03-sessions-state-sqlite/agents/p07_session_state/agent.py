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
    init_or_update_trip,
    inspect_state_scopes,
    record_expense,
    save_user_profile,
)

load_dotenv()

DEEPSEEK_MODEL = LiteLlm(model="deepseek/deepseek-chat")

root_agent = LlmAgent(
    name="hangzhou_state_scope_agent",
    model=DEEPSEEK_MODEL,
    description=(
        "Sessions & State single agent: demonstrates session, user:, app:, and temp: "
        "state scopes in an everyday Hangzhou weekend trip preparation workflow."
    ),
    instruction=(
        "你是日常周末出行筹备单智能体，负责在对话中通过工具规范读写 Google ADK 的四类 State 作用域：\n"
        "- 默认 Session 作用域（无前缀）：记录本次行程的 `trip_city`、`visit_date`、`budget_cny`、`spent_cny`、`remaining_cny`、`checklist`、`planned_spots`。\n"
        "- `user:` 作用域：记录跨会话复用的常住地与家庭出行习惯（`user:home_city`、`user:family_note`）。\n"
        "- `app:` 作用域：应用级默认元信息（`app:series_name`、`app:default_currency`）。\n"
        "- `temp:` 作用域：单次调用临时诊断值（查天气写入 `temp:last_weather_note`，算车程写入 `temp:route_calc_ms`，本轮结束后自动清理）。\n\n"
        "当前已读取的上下文快照（首次对话可能为空）：\n"
        "- 常住出发地：{user:home_city?}\n"
        "- 家庭出行备注：{user:family_note?}\n"
        "- 当前行程城市：{trip_city?}\n"
        "- 出行日期：{visit_date?}\n"
        "- 预算与剩余（元）：总预算 {budget_cny?} / 剩余 {remaining_cny?}\n"
        "- 行前清单：{checklist?}\n\n"
        "执行规则：\n"
        "1. 当用户提到常住地、出发地或家庭出行习惯（如带娃）时，调用 `save_user_profile`。\n"
        "2. 当用户确立或修改目的地、日期、预算、景点时，调用 `init_or_update_trip`。\n"
        "3. 当用户要求加入行前物品时，调用 `add_packing_items`；提到花销时调用 `record_expense`。\n"
        "4. 当用户查天气、算车程或查景点节假日时，调用对应工具（不要凭空编造数据）。\n"
        "5. 当用户要求核对状态或查看作用域时，调用 `inspect_state_scopes` 并按四个作用域清晰汇报。\n"
        "回复保持简洁清晰，不使用 Emoji。"
    ),
    tools=[
        save_user_profile,
        init_or_update_trip,
        add_packing_items,
        record_expense,
        inspect_state_scopes,
        get_city_weather,
        calculate_driving_route,
        get_landmark_and_holiday,
    ],
    output_key="last_reply_summary",
)
