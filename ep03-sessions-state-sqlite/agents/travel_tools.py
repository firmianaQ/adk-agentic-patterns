from __future__ import annotations

import json
import re
import time
import urllib.parse
import urllib.request

from google.adk.tools import ToolContext

HTTP_HEADERS = {"User-Agent": "adk-agentic-patterns/1.0"}
APP_SERIES_NAME = "ADK Agentic Patterns 家庭出行助手"
APP_DEFAULT_CURRENCY = "CNY"


def _get_json(url: str, retries: int = 2) -> dict | list:
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HTTP_HEADERS)
            with urllib.request.urlopen(req, timeout=15) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as err:
            last_err = err
            if attempt + 1 < retries:
                time.sleep(1.0)
    raise RuntimeError(f"请求失败: {url} ({last_err})")


def _ensure_app_defaults(tool_context: ToolContext) -> None:
    if not tool_context.state.get("app:series_name"):
        tool_context.state["app:series_name"] = APP_SERIES_NAME
    if not tool_context.state.get("app:default_currency"):
        tool_context.state["app:default_currency"] = APP_DEFAULT_CURRENCY


def _split_items(raw: str) -> list[str]:
    parts = re.split(r"[,，、;；\n]+", raw or "")
    return [item.strip() for item in parts if item.strip()]


# ---------------------------------------------------------------------------
# ADK Session & State tools (covering session / user: / app: / temp: scopes)
# ---------------------------------------------------------------------------


def save_user_profile(
    home_city: str,
    family_note: str,
    tool_context: ToolContext,
) -> dict:
    """Save cross-session user preferences into `user:` scope and initialize `app:` metadata."""
    _ensure_app_defaults(tool_context)
    clean_city = home_city.strip()
    clean_note = family_note.strip()
    if clean_city:
        tool_context.state["user:home_city"] = clean_city
    if clean_note:
        tool_context.state["user:family_note"] = clean_note
    return {
        "saved": True,
        "scope": "user:",
        "user:home_city": tool_context.state.get("user:home_city", ""),
        "user:family_note": tool_context.state.get("user:family_note", ""),
        "app:series_name": tool_context.state.get("app:series_name", ""),
        "app:default_currency": tool_context.state.get("app:default_currency", ""),
    }


def init_or_update_trip(
    trip_city: str,
    visit_date: str,
    budget_cny: float,
    tool_context: ToolContext,
    planned_spots: str = "",
) -> dict:
    """Create or update the current session's trip plan, budget, and planned spots in session state."""
    _ensure_app_defaults(tool_context)
    budget = round(float(budget_cny), 2)
    spent = round(float(tool_context.state.get("spent_cny", 0.0)), 2)
    remaining = round(budget - spent, 2)

    tool_context.state["trip_city"] = trip_city.strip()
    tool_context.state["visit_date"] = visit_date.strip()
    tool_context.state["budget_cny"] = budget
    tool_context.state["spent_cny"] = spent
    tool_context.state["remaining_cny"] = remaining

    existing_spots = list(tool_context.state.get("planned_spots") or [])
    for spot in _split_items(planned_spots):
        if spot not in existing_spots:
            existing_spots.append(spot)
    tool_context.state["planned_spots"] = existing_spots

    if "checklist" not in tool_context.state:
        tool_context.state["checklist"] = []

    return {
        "updated": True,
        "scope": "session",
        "trip_city": tool_context.state["trip_city"],
        "visit_date": tool_context.state["visit_date"],
        "budget_cny": budget,
        "spent_cny": spent,
        "remaining_cny": remaining,
        "planned_spots": existing_spots,
    }


def add_packing_items(items: str, tool_context: ToolContext) -> dict:
    """Add one or more packing checklist items (comma/Chinese-comma separated) to current session state."""
    _ensure_app_defaults(tool_context)
    checklist = list(tool_context.state.get("checklist") or [])
    added: list[str] = []
    for item in _split_items(items):
        if item not in checklist:
            checklist.append(item)
            added.append(item)
    tool_context.state["checklist"] = checklist
    return {
        "updated": True,
        "scope": "session",
        "added": added,
        "checklist": checklist,
    }


def record_expense(
    item_name: str,
    amount_cny: float,
    tool_context: ToolContext,
) -> dict:
    """Record a trip expense in CNY and recalculate `spent_cny` and `remaining_cny` in session state."""
    _ensure_app_defaults(tool_context)
    amount = round(float(amount_cny), 2)
    if amount < 0:
        return {"recorded": False, "error": "支出金额不能为负数"}

    budget = round(float(tool_context.state.get("budget_cny", 0.0)), 2)
    spent = round(float(tool_context.state.get("spent_cny", 0.0)) + amount, 2)
    remaining = round(budget - spent, 2)

    tool_context.state["spent_cny"] = spent
    tool_context.state["remaining_cny"] = remaining
    return {
        "recorded": True,
        "scope": "session",
        "item_name": item_name.strip(),
        "amount_cny": amount,
        "budget_cny": budget,
        "spent_cny": spent,
        "remaining_cny": remaining,
        "within_budget": remaining >= 0 if budget > 0 else True,
    }


def inspect_state_scopes(tool_context: ToolContext) -> dict:
    """Inspect all keys currently stored in ADK State, grouped by scope: session, user:, app:, and temp:."""
    raw = tool_context.state.to_dict()
    grouped: dict[str, dict] = {
        "session": {},
        "user": {},
        "app": {},
        "temp": {},
    }
    for key, val in sorted(raw.items()):
        if key.startswith("user:"):
            grouped["user"][key] = val
        elif key.startswith("app:"):
            grouped["app"][key] = val
        elif key.startswith("temp:"):
            grouped["temp"][key] = val
        else:
            grouped["session"][key] = val
    return grouped


# ---------------------------------------------------------------------------
# Public HTTP travel tools (reused from EP02 + writing `temp:` diagnostics)
# ---------------------------------------------------------------------------


def get_city_weather(
    city: str,
    tool_context: ToolContext,
    days: int = 3,
) -> dict:
    """Query daily weather forecast via Open-Meteo and cache a brief note in `temp:last_weather_note`."""
    qs = urllib.parse.urlencode({"name": city, "count": 5, "language": "zh"})
    hits = _get_json(f"https://geocoding-api.open-meteo.com/v1/search?{qs}").get("results") or []
    if not hits:
        return {"found": False, "error": f"未找到城市：{city}"}
    top = sorted(hits, key=lambda x: x.get("population") or 0, reverse=True)[0]
    wqs = urllib.parse.urlencode(
        {
            "latitude": top["latitude"],
            "longitude": top["longitude"],
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,wind_speed_10m_max",
            "timezone": "auto",
            "forecast_days": max(1, min(days, 7)),
        }
    )
    daily = _get_json(f"https://api.open-meteo.com/v1/forecast?{wqs}")["daily"]
    forecast = [
        {
            "date": daily["time"][i],
            "temp_min_c": daily["temperature_2m_min"][i],
            "temp_max_c": daily["temperature_2m_max"][i],
            "rain_prob_pct": daily["precipitation_probability_max"][i],
            "wind_kmh": daily["wind_speed_10m_max"][i],
        }
        for i in range(len(daily["time"]))
    ]
    city_label = f"{top['name']} ({top.get('country', '')})"
    if forecast:
        first = forecast[0]
        tool_context.state["temp:last_weather_note"] = (
            f"{top['name']} {first['date']} {first['temp_min_c']}~{first['temp_max_c']}°C "
            f"降水概率 {first['rain_prob_pct']}%"
        )
    return {
        "found": True,
        "city": city_label,
        "forecast": forecast,
        "temp:last_weather_note": tool_context.state.get("temp:last_weather_note", ""),
    }


def fetch_spot_wiki(spot_name: str) -> dict:
    """Fetch Chinese Wikipedia summary for a landmark or attraction."""
    url = f"https://zh.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(spot_name)}"
    try:
        data = _get_json(url)
    except Exception as err:
        return {"found": False, "title": spot_name, "error": str(err)}
    return {
        "found": True,
        "title": data.get("title", spot_name),
        "summary": (data.get("extract") or "")[:240],
        "coordinates": data.get("coordinates"),
    }


def calculate_driving_route(
    origin: str,
    destination: str,
    tool_context: ToolContext,
    city_hint: str = "杭州",
) -> dict:
    """Compute driving distance (km) and duration (minutes) via OSM Nominatim + OSRM and store elapsed ms in `temp:route_calc_ms`."""
    started = time.perf_counter()

    def locate(place: str) -> tuple[float, float, str] | None:
        q = place if city_hint in place else f"{place}, {city_hint}"
        qs = urllib.parse.urlencode(
            {"q": q, "format": "json", "limit": 1, "accept-language": "zh-CN"}
        )
        hits = _get_json(f"https://nominatim.openstreetmap.org/search?{qs}")
        if not hits:
            return None
        return float(hits[0]["lat"]), float(hits[0]["lon"]), hits[0].get("display_name", place)

    o_loc = locate(origin)
    if not o_loc:
        return {"found": False, "from": origin, "to": destination, "error": f"无法定位起点：{origin}"}
    # Nominatim public endpoint asks for ~1 req/s spacing
    time.sleep(1.0)
    d_loc = locate(destination)
    if not d_loc:
        return {"found": False, "from": origin, "to": destination, "error": f"无法定位终点：{destination}"}

    route = _get_json(
        f"https://router.project-osrm.org/route/v1/driving/"
        f"{o_loc[1]},{o_loc[0]};{d_loc[1]},{d_loc[0]}?overview=false"
    )["routes"][0]
    elapsed_ms = round((time.perf_counter() - started) * 1000)
    tool_context.state["temp:route_calc_ms"] = elapsed_ms
    return {
        "found": True,
        "from": origin,
        "to": destination,
        "distance_km": round(route["distance"] / 1000, 1),
        "driving_minutes": round(route["duration"] / 60),
        "temp:route_calc_ms": elapsed_ms,
    }


def get_live_exchange_rate(target_currency: str, budget_cny: float = 5000.0) -> dict:
    """Query CNY exchange rate from ExchangeRate-API and convert a CNY travel budget."""
    code = target_currency.upper().strip()
    data = _get_json("https://open.er-api.com/v6/latest/CNY")
    rates = data.get("rates") or {}
    if code not in rates:
        return {"found": False, "error": f"不支持的币种代码：{code}"}
    rate = rates[code]
    return {
        "found": True,
        "updated_utc": data.get("time_last_update_utc"),
        "pair": f"1 CNY = {rate:.4f} {code}",
        "rate_per_cny": rate,
        "budget_cny": budget_cny,
        "converted_amount": round(budget_cny * rate, 1),
        "target_currency": code,
    }


def convert_expenses_to_cny(currency: str, items_json: str, budget_cny: float = 0.0) -> dict:
    """Convert foreign-currency expense items (JSON object like '{"酒店": 28000, "餐饮": 18000}') into CNY and check budget."""
    code = currency.upper().strip()
    try:
        items = json.loads(items_json)
        if not isinstance(items, dict):
            raise ValueError("items_json must be a JSON object")
    except Exception as err:
        return {"found": False, "error": f"明细格式错误，请传入 JSON 对象：{err}"}

    data = _get_json("https://open.er-api.com/v6/latest/CNY")
    rates = data.get("rates") or {}
    if code not in rates:
        return {"found": False, "error": f"不支持的币种代码：{code}"}
    rate = rates[code]

    breakdown = []
    total_foreign = 0.0
    total_cny = 0.0
    for name, amount in items.items():
        val = float(amount)
        cny_val = round(val / rate, 2)
        total_foreign += val
        total_cny += cny_val
        breakdown.append({"item": str(name), "foreign_amount": val, "cny_amount": cny_val})

    total_cny = round(total_cny, 2)
    result = {
        "found": True,
        "currency": code,
        "pair": f"1 CNY = {rate:.4f} {code}",
        "updated_utc": data.get("time_last_update_utc"),
        "breakdown": breakdown,
        "total_foreign": round(total_foreign, 2),
        "total_cny": total_cny,
    }
    if budget_cny > 0:
        diff = round(budget_cny - total_cny, 2)
        result["budget_cny"] = budget_cny
        result["within_budget"] = diff >= 0
        result["balance_cny"] = diff
    return result


def get_landmark_and_holiday(landmark: str, date: str) -> dict:
    """Fetch Chinese Wikipedia summary for a landmark plus Chinese holiday calendar status."""
    wiki = fetch_spot_wiki(landmark)
    hol = _get_json(f"https://timor.tech/api/holiday/info/{urllib.parse.quote(date)}")
    return {
        "landmark": wiki.get("title", landmark),
        "summary": wiki.get("summary", ""),
        "date": date,
        "calendar_type": hol.get("type"),
        "holiday_info": hol.get("holiday"),
    }
