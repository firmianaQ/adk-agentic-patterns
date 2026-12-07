from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dotenv import load_dotenv
from google.adk.agents import LlmAgent
from google.adk.models.lite_llm import LiteLlm
from travel_specialists import build_specialist_agents

load_dotenv()

DEEPSEEK_MODEL = LiteLlm(model="deepseek/deepseek-chat")
city_route_team, overseas_prep_team, budget_fx_agent = build_specialist_agents()

root_agent = LlmAgent(
    name="family_travel_coordinator",
    model=DEEPSEEK_MODEL,
    description=(
        "Coordinator / Router pattern: dynamically delegates travel requests to "
        "specialized sub-agents via transfer_to_agent."
    ),
    instruction=(
        "你是家庭出行协调主智能体（Coordinator）。你手下有三支专职子智能体团队，请根据用户当前意图将任务委派给最合适的一位：\n"
        "1. 国内城市一日游路线定序与逐段车程测算（如杭州一日游）-> 委派给 `city_route_team`。\n"
        "2. 出境周末游出行筹备（并发查天气、汇率、景点简介与节假日，如东京浅草寺）-> 委派给 `overseas_prep_team`。\n"
        "3. 外币旅行花销明细折算人民币与预算核对 -> 委派给 `budget_fx_agent`。\n"
        "不要自己凭空编造天气、路程或汇率，直接通过委派交给对应子智能体处理（不使用 Emoji）。"
    ),
    sub_agents=[city_route_team, overseas_prep_team, budget_fx_agent],
)
