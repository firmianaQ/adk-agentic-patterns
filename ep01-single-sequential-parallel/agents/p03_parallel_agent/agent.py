from __future__ import annotations

import json
import urllib.parse
import urllib.request

from dotenv import load_dotenv
from google.adk.agents import LlmAgent, ParallelAgent, SequentialAgent
from google.adk.models.lite_llm import LiteLlm

load_dotenv()

DEEPSEEK_MODEL = LiteLlm(model="deepseek/deepseek-chat")
HTTP_HEADERS = {"User-Agent": "adk-agentic-patterns/1.0"}


def _get_json(url: str) -> dict | list:
    req = urllib.request.Request(url, headers=HTTP_HEADERS)
    with urllib.request.urlopen(req, timeout=12) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_destination_weather(city: str) -> dict:
    """Fetch live 5-day destination weather forecast via Open-Meteo (prefer English city name like Tokyo)."""
    qs = urllib.parse.urlencode({"name": city, "count": 5, "language": "zh"})
    hits = _get_json(f"https://geocoding-api.open-meteo.com/v1/search?{qs}").get("results") or []
    ranked = sorted(hits, key=lambda x: x.get("population") or 0, reverse=True)
    top = ranked[0]
    wqs = urllib.parse.urlencode(
        {
            "latitude": top["latitude"],
            "longitude": top["longitude"],
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,uv_index_max",
            "timezone": "auto",
            "forecast_days": 5,
        }
    )
    daily = _get_json(f"https://api.open-meteo.com/v1/forecast?{wqs}")["daily"]
    return {
        "source": "Open-Meteo Live API",
        "city": f"{top['name']} ({top.get('country', '')})",
        "forecast": [
            {
                "date": daily["time"][i],
                "temp_min_c": daily["temperature_2m_min"][i],
                "temp_max_c": daily["temperature_2m_max"][i],
                "rain_prob_pct": daily["precipitation_probability_max"][i],
                "uv_max": daily["uv_index_max"][i],
            }
            for i in range(len(daily["time"]))
        ],
    }


def get_live_exchange_rate(target_currency: str, budget_cny: float = 5000.0) -> dict:
    """Fetch live CNY exchange rate from ExchangeRate-API and convert a CNY travel budget."""
    code = target_currency.upper().strip()
    data = _get_json("https://open.er-api.com/v6/latest/CNY")
    rate = data["rates"][code]
    return {
        "source": "ExchangeRate-API Live",
        "updated_utc": data.get("time_last_update_utc"),
        "pair": f"1 CNY = {rate:.4f} {code}",
        "budget_cny": budget_cny,
        "converted_amount": round(budget_cny * rate, 1),
        "target_currency": code,
    }


def get_landmark_and_holiday(landmark: str, date: str) -> dict:
    """Fetch live Chinese Wikipedia summary for a landmark plus Chinese holiday calendar status."""
    wiki = _get_json(
        f"https://zh.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(landmark)}"
    )
    hol = _get_json(f"https://timor.tech/api/holiday/info/{urllib.parse.quote(date)}")
    return {
        "source": "Wikipedia ZH + Timor Holiday API",
        "landmark": wiki.get("title", landmark),
        "summary": (wiki.get("extract") or "")[:240],
        "date": date,
        "calendar_type": hol.get("type"),
        "holiday_info": hol.get("holiday"),
    }


weather_scout = LlmAgent(
    name="weather_scout",
    model=DEEPSEEK_MODEL,
    description="Concurrently fetches live destination weather forecast.",
    instruction=(
        "你是目的地天气情报员。调用 `get_destination_weather` 查询实时 3 天天气（国际城市优先传英文名如 Tokyo），"
        "只汇报天气与穿衣防雨要点，不要提及汇率或景点（不使用 Emoji）。"
    ),
    tools=[get_destination_weather],
    output_key="weather_report",
)

currency_scout = LlmAgent(
    name="currency_scout",
    model=DEEPSEEK_MODEL,
    description="Concurrently fetches live CNY exchange rate and converts travel budget.",
    instruction=(
        "你是汇率换算子智能体。调用 `get_live_exchange_rate` 查询今天人民币对目标币种（如日元传 JPY）的实时汇率并换算预算，"
        "只汇报汇率与换算结果，不要提及天气或景点（不使用 Emoji）。"
    ),
    tools=[get_live_exchange_rate],
    output_key="currency_report",
)

destination_scout = LlmAgent(
    name="destination_scout",
    model=DEEPSEEK_MODEL,
    description="Concurrently fetches Wikipedia landmark summary and holiday calendar info.",
    instruction=(
        "你是目的地百科与日历专员。调用 `get_landmark_and_holiday` 查询核心景点真实简介与出发日期节假日属性，"
        "只汇报景点看点与日期属性，不要提及天气或汇率（不使用 Emoji）。"
    ),
    tools=[get_landmark_and_holiday],
    output_key="destination_report",
)

parallel_trip_intel = ParallelAgent(
    name="parallel_trip_intel",
    description="Fan-out stage: queries weather, FX rate, and landmark/holiday APIs concurrently.",
    sub_agents=[weather_scout, currency_scout, destination_scout],
)

trip_briefing_agent = LlmAgent(
    name="trip_briefing_agent",
    model=DEEPSEEK_MODEL,
    description=(
        "Fan-in stage: merges live weather, FX rate, and destination reports into "
        "a ready-to-go weekend briefing."
    ),
    instruction=(
        "你是出行简报汇总智能体。三位并行子智能体已分别将真实接口数据写入 Session State：\n"
        "- 实时天气：{weather_report}\n"
        "- 当日汇率：{currency_report}\n"
        "- 景点与假期：{destination_report}\n\n"
        "请综合三份真实数据输出一份结构清晰的出行总简报（含预算换汇、穿衣带物、景点看点与假期贴士），"
        "使用纯文本 Markdown 输出（不使用 Emoji）。"
    ),
    output_key="final_briefing",
)

root_agent = SequentialAgent(
    name="overseas_trip_pipeline",
    description=(
        "Fan-out / Fan-in live-API workflow: ParallelAgent queries 3 public APIs "
        "simultaneously, then trip_briefing_agent synthesizes the final travel briefing."
    ),
    sub_agents=[parallel_trip_intel, trip_briefing_agent],
)
