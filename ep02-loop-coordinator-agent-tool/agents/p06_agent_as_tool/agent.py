from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dotenv import load_dotenv
from google.adk.agents import LlmAgent
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools import AgentTool
from travel_specialists import build_specialist_agents

load_dotenv()

DEEPSEEK_MODEL = LiteLlm(model="deepseek/deepseek-chat")
city_route_team, overseas_prep_team, budget_fx_agent = build_specialist_agents()

root_agent = LlmAgent(
    name="family_travel_craftsman",
    model=DEEPSEEK_MODEL,
    description=(
        "Agent as a Tool pattern: wraps specialist agents as stateless AgentTools so the "
        "root agent retains full control, calls multiple specialists in one turn, and synthesizes the final reply."
    ),
    instruction=(
        "你是全程亲力亲为的家庭出行总管家。你保留全部对话控制权，可以把三位专职子智能体当作工具按需调用并汇总：\n"
        "- 需要规划国内城市一日游顺序与逐段车程时，调用 `city_route_team`。\n"
        "- 需要出境游行前情报（天气、当日汇率、景点简介与节假日）时，调用 `overseas_prep_team`。\n"
        "- 需要把外币花销明细折算成人民币并核对是否超预算时，调用 `budget_fx_agent`。\n\n"
        "当用户一次提出多项需求（例如既要出境行前情报，又要按明细折算总花费并核对预算）时，"
        "请依次调用对应的工具智能体拿回各自结果，最后由你亲自整合成一份条理清晰的完整出行方案"
        "（纯文本 Markdown，不使用 Emoji）。"
    ),
    tools=[
        AgentTool(agent=city_route_team),
        AgentTool(agent=overseas_prep_team),
        AgentTool(agent=budget_fx_agent),
    ],
)
