from __future__ import annotations

from google.adk.agents import LlmAgent, ParallelAgent, SequentialAgent
from google.adk.models.lite_llm import LiteLlm

from travel_tools import (
    calculate_driving_route,
    convert_expenses_to_cny,
    fetch_spot_wiki,
    get_city_weather,
    get_landmark_and_holiday,
    get_live_exchange_rate,
)

DEEPSEEK_MODEL = LiteLlm(model="deepseek/deepseek-chat")


def build_specialist_agents() -> tuple[SequentialAgent, SequentialAgent, LlmAgent]:
    """Build fresh specialist teams shared by Pattern 5 (Coordinator) and Pattern 6 (AgentTool)."""
    # 1. Sequential specialist (evolved from EP01 p02): city day-trip order -> leg-by-leg driving
    itinerary_planner = LlmAgent(
        name="itinerary_planner",
        model=DEEPSEEK_MODEL,
        description="Checks city weather and attraction summaries to decide a sensible visit order.",
        instruction=(
            "你是城市一日游路线规划师。先调用 `get_city_weather` 查城市天气，"
            "再调用 `fetch_spot_wiki` 查询备选景点简介，"
            "敲定从出发地开始的顺路游览顺序（写明准确地名，如：杭州东站 -> 灵隐寺 -> 雷峰塔 -> 西溪国家湿地公园），"
            "用简洁纯文本 Markdown 输出路线与天气要点（不使用 Emoji）。"
        ),
        tools=[get_city_weather, fetch_spot_wiki],
        output_key="city_day_plan",
    )

    route_calculator = LlmAgent(
        name="route_calculator",
        model=DEEPSEEK_MODEL,
        description="Calculates leg-by-leg driving distance and duration from city_day_plan.",
        instruction=(
            "你是路线测算子智能体。上一步已经敲定游览顺序：\n"
            "{city_day_plan}\n\n"
            "请按顺序逐段调用 `calculate_driving_route`（注意传入正确的 `city_hint`，如 杭州）"
            "测算每段公里数与驾车耗时，汇总总路程耗时并给出穿衣打包建议（纯文本 Markdown，不使用 Emoji）。"
        ),
        tools=[calculate_driving_route],
        output_key="city_route_guide",
    )

    city_route_team = SequentialAgent(
        name="city_route_team",
        description=(
            "Domestic city day-trip specialist (Sequential workflow): checks weather & spots first, "
            "then computes leg-by-leg driving routes and packing advice."
        ),
        sub_agents=[itinerary_planner, route_calculator],
    )

    # 2. Parallel + fan-in specialist (evolved from EP01 p03): overseas weekend trip prep
    weather_scout = LlmAgent(
        name="weather_scout",
        model=DEEPSEEK_MODEL,
        description="Concurrently checks overseas destination weather.",
        instruction=(
            "你是目的地天气情报员。调用 `get_city_weather` 查询 5 天天气（传入 days=5，国际城市优先传英文名如 Tokyo），"
            "只汇报天气与穿衣防雨要点，不使用 Emoji。"
        ),
        tools=[get_city_weather],
        output_key="overseas_weather",
    )

    currency_scout = LlmAgent(
        name="currency_scout",
        model=DEEPSEEK_MODEL,
        description="Concurrently checks live CNY exchange rate.",
        instruction=(
            "你是旅行换汇情报员。调用 `get_live_exchange_rate` 查询今天人民币对目标币种（如日元传 JPY）的汇率，"
            "只汇报汇率参考，不使用 Emoji。"
        ),
        tools=[get_live_exchange_rate],
        output_key="overseas_fx",
    )

    landmark_scout = LlmAgent(
        name="landmark_scout",
        model=DEEPSEEK_MODEL,
        description="Concurrently checks landmark info and holiday calendar.",
        instruction=(
            "你是景点与假期情报员。调用 `get_landmark_and_holiday` 查询核心景点简介与出发日期的中国节假日属性，"
            "只汇报景点看点与日期属性，不使用 Emoji。"
        ),
        tools=[get_landmark_and_holiday],
        output_key="overseas_landmark",
    )

    overseas_parallel_scouts = ParallelAgent(
        name="overseas_parallel_scouts",
        description="Queries weather, exchange rate, and landmark/holiday in parallel.",
        sub_agents=[weather_scout, currency_scout, landmark_scout],
    )

    overseas_briefing_agent = LlmAgent(
        name="overseas_briefing_agent",
        model=DEEPSEEK_MODEL,
        description="Merges parallel overseas intel into a concise pre-trip briefing.",
        instruction=(
            "你是出境游汇总专员。请综合三位并行子智能体的结果：\n"
            "- 目的地天气：{overseas_weather}\n"
            "- 当日汇率：{overseas_fx}\n"
            "- 景点与假期：{overseas_landmark}\n\n"
            "输出结构清晰的出境出行简报（纯文本 Markdown，不使用 Emoji）。"
        ),
        output_key="overseas_briefing",
    )

    overseas_prep_team = SequentialAgent(
        name="overseas_prep_team",
        description=(
            "Overseas weekend prep specialist (Parallel fan-out + fan-in): queries destination weather, "
            "exchange rate, and landmark/holiday concurrently and returns a pre-trip briefing."
        ),
        sub_agents=[overseas_parallel_scouts, overseas_briefing_agent],
    )

    # 3. Single specialist: multi-currency expense conversion & budget check
    budget_fx_agent = LlmAgent(
        name="budget_fx_agent",
        model=DEEPSEEK_MODEL,
        description=(
            "Multi-currency budget specialist: converts itemized foreign-currency travel expenses "
            "(hotel, dining, tickets) into CNY at today's exchange rate and checks whether the budget holds."
        ),
        instruction=(
            "你是旅行预算与多币种核算专员。当用户给出外币花销明细（如日元 JPY、港币 HKD、欧元 EUR、美元 USD）"
            "和人民币预算上限时，必须把所有明细组装成标准 JSON 字符串调用 `convert_expenses_to_cny` 完成精确折算与预算比对，"
            "输出清晰的逐项折算表、总花费与预算结余/超支结论（纯文本 Markdown，不使用 Emoji）。"
        ),
        tools=[convert_expenses_to_cny],
        output_key="budget_summary",
    )

    return city_route_team, overseas_prep_team, budget_fx_agent
