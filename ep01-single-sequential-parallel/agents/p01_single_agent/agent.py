from __future__ import annotations

import json
import urllib.parse
import urllib.request

from dotenv import load_dotenv
from google.adk.agents import LlmAgent
from google.adk.models.lite_llm import LiteLlm

load_dotenv()

DEEPSEEK_MODEL = LiteLlm(model="deepseek/deepseek-chat")
HTTP_HEADERS = {"User-Agent": "adk-agentic-patterns/1.0"}


def _get_json(url: str) -> dict | list:
    req = urllib.request.Request(url, headers=HTTP_HEADERS)
    with urllib.request.urlopen(req, timeout=12) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _geocode_city(city: str) -> tuple[float, float, str]:
    qs = urllib.parse.urlencode({"name": city, "count": 5, "language": "zh"})
    data = _get_json(f"https://geocoding-api.open-meteo.com/v1/search?{qs}")
    results = data.get("results") or []
    ranked = sorted(results, key=lambda x: x.get("population") or 0, reverse=True)
    if ranked and (ranked[0].get("population") or 0) > 0:
        top = ranked[0]
        return float(top["latitude"]), float(top["longitude"]), top["name"]
    nom_qs = urllib.parse.urlencode(
        {"q": city, "format": "json", "limit": 1, "accept-language": "zh-CN"}
    )
    nom = _get_json(f"https://nominatim.openstreetmap.org/search?{nom_qs}")
    if not nom:
        raise ValueError(f"找不到地点：{city}")
    return float(nom[0]["lat"]), float(nom[0]["lon"]), city


def get_live_weather(city: str) -> dict:
    """Fetch real-time 3-day weather forecast (temp, rain, wind, UV) via Open-Meteo."""
    lat, lon, resolved = _geocode_city(city)
    qs = urllib.parse.urlencode(
        {
            "latitude": lat,
            "longitude": lon,
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,uv_index_max,wind_speed_10m_max",
            "timezone": "Asia/Shanghai",
            "forecast_days": 3,
        }
    )
    data = _get_json(f"https://api.open-meteo.com/v1/forecast?{qs}")
    daily = data["daily"]
    days = []
    for i, day in enumerate(daily["time"]):
        days.append(
            {
                "date": day,
                "temp_min_c": daily["temperature_2m_min"][i],
                "temp_max_c": daily["temperature_2m_max"][i],
                "rain_prob_pct": daily["precipitation_probability_max"][i],
                "uv_max": daily["uv_index_max"][i],
                "wind_kmh": daily["wind_speed_10m_max"][i],
            }
        )
    return {"source": "Open-Meteo Live API", "city": resolved, "forecast": days}


def get_live_air_quality(city: str) -> dict:
    """Fetch current real-time AQI, PM2.5, and PM10 via Open-Meteo Air Quality API."""
    lat, lon, resolved = _geocode_city(city)
    qs = urllib.parse.urlencode(
        {
            "latitude": lat,
            "longitude": lon,
            "current": "european_aqi,pm2_5,pm10",
            "timezone": "Asia/Shanghai",
        }
    )
    data = _get_json(f"https://air-quality-api.open-meteo.com/v1/air-quality?{qs}")
    cur = data.get("current", {})
    return {
        "source": "Open-Meteo Air Quality API",
        "city": resolved,
        "time": cur.get("time"),
        "european_aqi": cur.get("european_aqi"),
        "pm2_5": cur.get("pm2_5"),
        "pm10": cur.get("pm10"),
    }


def check_china_holiday(date: str) -> dict:
    """Check whether a YYYY-MM-DD date is a workday, weekend, or Chinese public holiday."""
    data = _get_json(f"https://timor.tech/api/holiday/info/{urllib.parse.quote(date)}")
    return {
        "source": "Timor CN Holiday API",
        "date": date,
        "type": data.get("type"),
        "holiday": data.get("holiday"),
    }


def estimate_driving_route(origin: str, destination: str) -> dict:
    """Geocode origin & destination via OSM Nominatim and compute real driving route via OSRM."""
    def locate(place: str) -> tuple[float, float, str]:
        qs = urllib.parse.urlencode(
            {"q": place, "format": "json", "limit": 1, "accept-language": "zh-CN"}
        )
        res = _get_json(f"https://nominatim.openstreetmap.org/search?{qs}")
        if not res:
            raise ValueError(f"无法定位地点：{place}")
        return float(res[0]["lat"]), float(res[0]["lon"]), res[0]["display_name"]

    o_lat, o_lon, o_name = locate(origin)
    d_lat, d_lon, d_name = locate(destination)
    route_url = (
        f"https://router.project-osrm.org/route/v1/driving/"
        f"{o_lon},{o_lat};{d_lon},{d_lat}?overview=false"
    )
    route = _get_json(route_url)["routes"][0]
    return {
        "source": "OSM Nominatim + OSRM Live API",
        "origin": o_name.split(",")[0],
        "destination": d_name.split(",")[0],
        "distance_km": round(route["distance"] / 1000, 1),
        "driving_minutes": round(route["duration"] / 60),
    }


root_agent = LlmAgent(
    name="weekend_outing_agent",
    model=DEEPSEEK_MODEL,
    description=(
        "Single ReAct-style family outing assistant powered by live Open-Meteo, "
        "holiday, and OSRM routing APIs."
    ),
    instruction=(
        "你是贴心的日常出门生活助手。所有天气、空气质量、节假日和车程都必须调用工具获取真实实时数据，"
        "严禁编造数字；拿到真实接口结果后，结合气温、风力、空气质量和路程，给出大人和小孩的实用穿衣与出行建议"
        "（纯文本 Markdown，不使用 Emoji）。"
    ),
    tools=[
        get_live_weather,
        get_live_air_quality,
        check_china_holiday,
        estimate_driving_route,
    ],
)
