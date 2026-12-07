from __future__ import annotations

import json
import urllib.parse
import urllib.request

from dotenv import load_dotenv
from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.models.lite_llm import LiteLlm

load_dotenv()

DEEPSEEK_MODEL = LiteLlm(model="deepseek/deepseek-chat")
HTTP_HEADERS = {"User-Agent": "adk-agentic-patterns/1.0"}


def _get_json(url: str) -> dict | list:
    req = urllib.request.Request(url, headers=HTTP_HEADERS)
    with urllib.request.urlopen(req, timeout=12) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_city_weather(city: str) -> dict:
    """Fetch live 3-day weather forecast for a city via Open-Meteo."""
    qs = urllib.parse.urlencode({"name": city, "count": 5, "language": "zh"})
    res = _get_json(f"https://geocoding-api.open-meteo.com/v1/search?{qs}").get("results") or []
    top = sorted(res, key=lambda x: x.get("population") or 0, reverse=True)[0]
    wqs = urllib.parse.urlencode(
        {
            "latitude": top["latitude"],
            "longitude": top["longitude"],
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,wind_speed_10m_max",
            "timezone": "Asia/Shanghai",
            "forecast_days": 3,
        }
    )
    daily = _get_json(f"https://api.open-meteo.com/v1/forecast?{wqs}")["daily"]
    return {
        "source": "Open-Meteo Live API",
        "city": top["name"],
        "forecast": [
            {
                "date": daily["time"][i],
                "temp_min_c": daily["temperature_2m_min"][i],
                "temp_max_c": daily["temperature_2m_max"][i],
                "rain_prob_pct": daily["precipitation_probability_max"][i],
                "wind_kmh": daily["wind_speed_10m_max"][i],
            }
            for i in range(len(daily["time"]))
        ],
    }


def fetch_spot_wiki(spot_name: str) -> dict:
    """Fetch real Chinese Wikipedia summary for a scenic spot or landmark."""
    url = f"https://zh.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(spot_name)}"
    data = _get_json(url)
    return {
        "source": "Wikipedia ZH REST API",
        "title": data.get("title", spot_name),
        "summary": (data.get("extract") or "")[:240],
        "coordinates": data.get("coordinates"),
    }


def calculate_leg_distance(origin: str, destination: str, city_hint: str = "杭州") -> dict:
    """Compute real driving distance (km) and duration (minutes) between two places via OSM + OSRM."""
    def locate(place: str) -> tuple[float, float]:
        q = place if city_hint in place else f"{place}, {city_hint}"
        qs = urllib.parse.urlencode(
            {"q": q, "format": "json", "limit": 1, "accept-language": "zh-CN"}
        )
        hits = _get_json(f"https://nominatim.openstreetmap.org/search?{qs}")
        if not hits:
            raise ValueError(f"无法定位：{q}")
        return float(hits[0]["lat"]), float(hits[0]["lon"])

    o_lat, o_lon = locate(origin)
    d_lat, d_lon = locate(destination)
    route = _get_json(
        f"https://router.project-osrm.org/route/v1/driving/"
        f"{o_lon},{o_lat};{d_lon},{d_lat}?overview=false"
    )["routes"][0]
    return {
        "source": "OSM Nominatim + OSRM Live API",
        "from": origin,
        "to": destination,
        "distance_km": round(route["distance"] / 1000, 1),
        "driving_minutes": round(route["duration"] / 60),
    }


itinerary_planner_agent = LlmAgent(
    name="itinerary_planner_agent",
    model=DEEPSEEK_MODEL,
    description=(
        "Step 1: Checks live weather and Wikipedia spot info to decide visit order "
        "and saves it to Session State."
    ),
    instruction=(
        "你是一日游路线规划师。必须先调用 `get_city_weather` 查实时天气，"
        "再调用 `fetch_spot_wiki` 查询每个备选景点的真实简介，"
        "综合天气与地理特点，确定从出发站开始的 3 站游览顺序（写明准确地名，如：杭州东站 -> 灵隐寺 -> 雷峰塔 -> 西溪国家湿地公园），"
        "用清晰纯文本 Markdown 输出路线方案与实时天气摘要（不使用 Emoji）。"
    ),
    tools=[get_city_weather, fetch_spot_wiki],
    output_key="day_plan",
)

route_and_packing_agent = LlmAgent(
    name="route_and_packing_agent",
    model=DEEPSEEK_MODEL,
    description=(
        "Step 2: Reads day_plan from Session State, calculates real driving legs "
        "via OSRM, and outputs a timed schedule & packing list."
    ),
    instruction=(
        "你是路线测算与打包子智能体。上一步已经根据真实天气和百科敲定了游览顺序并写入 Session State：\n"
        "{day_plan}\n\n"
        "请严格按照上述停靠顺序，逐段调用 `calculate_leg_distance` 测算每两站之间的真实公里数和驾车耗时，"
        "汇总全天路途总耗时，再结合实时温差与降雨概率输出【逐段交通时间表】与【穿衣打包清单】"
        "（纯文本 Markdown，不使用 Emoji）。"
    ),
    tools=[calculate_leg_distance],
    output_key="final_trip_guide",
)

root_agent = SequentialAgent(
    name="day_trip_pipeline",
    description=(
        "Deterministic two-stage live-API travel pipeline: decide visit order "
        "from weather & wiki first, then compute real leg-by-leg OSRM routes via Session State."
    ),
    sub_agents=[itinerary_planner_agent, route_and_packing_agent],
)
