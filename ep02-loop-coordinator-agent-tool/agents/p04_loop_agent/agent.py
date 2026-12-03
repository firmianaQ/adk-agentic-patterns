from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dotenv import load_dotenv
from google.adk.agents import LlmAgent, LoopAgent, SequentialAgent
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools import ToolContext
from travel_tools import calculate_driving_route, get_city_weather

load_dotenv()

DEEPSEEK_MODEL = LiteLlm(model="deepseek/deepseek-chat")


def exit_loop(tool_context: ToolContext) -> dict:
    """Terminate the review loop once the proposed stay satisfies the hard commute constraint."""
    tool_context.actions.escalate = True
    return {"status": "approved", "message": "住宿方案已通过通勤硬指标校验，结束评审循环。"}


stay_planner_agent = LlmAgent(
    name="stay_planner_agent",
    model=DEEPSEEK_MODEL,
    description="Generator: proposes or revises a hotel neighborhood near the concert venue.",
    instruction=(
        "你是演唱会出行住宿规划师，负责拟定一份待评审的住宿商圈方案。\n"
        "上一轮评审反馈（首轮为空）：\n"
        "{critique_feedback?}\n\n"
        "规则：\n"
        "1. 若上一轮评审反馈为空（第 1 轮），优先采用用户最先提到的备选商圈地标（例如“上海虹桥站”），给出初步方案。\n"
        "2. 若上一轮评审反馈提示超时或驳回，必须放弃原商圈，按反馈改选距离场馆更近的明确上海地标商圈"
        "（例如：东方体育中心、世博公园、中华艺术宫、陆家嘴），给出修订方案。\n"
        "3. 每次只给出 1 个明确的商圈地标，写清【推荐商圈地标】【目标场馆】【选择理由】，"
        "使用简洁纯文本 Markdown 输出（不使用 Emoji）。"
    ),
    output_key="stay_plan",
)

commute_critic_agent = LlmAgent(
    name="commute_critic_agent",
    model=DEEPSEEK_MODEL,
    description=(
        "Critic: verifies driving duration with OSRM against the hard limit, "
        "rejects with feedback or calls exit_loop when approved."
    ),
    instruction=(
        "你是演唱会通勤硬约束评审员。当前待评审住宿方案如下：\n"
        "{stay_plan}\n\n"
        "请严格执行以下验收步骤：\n"
        "1. 必须调用 `calculate_driving_route` 测算【推荐商圈地标】到【目标场馆】的驾车距离与耗时"
        "（上海场景传 city_hint='上海'）。\n"
        "2. 对照用户提出的通勤时间上限（默认不超过 15 分钟）判断：\n"
        "   - 若未能定位或 `driving_minutes` 超过上限：绝对不要调用 `exit_loop`！"
        "     直接输出【评审驳回】，写明实测公里数、实测耗时与超标原因，并要求下一轮改选距离场馆更近的浦东世博/前滩/陆家嘴明确地标商圈。\n"
        "   - 若 `driving_minutes` 满足上限：再调用 `get_city_weather` 查上海天气，随后**必须调用 `exit_loop`** 终止循环，"
        "     并输出【评审通过】最终定稿方案（包含实测距离耗时、散场回程优势与当晚穿衣提醒）。\n"
        "使用纯文本 Markdown 输出（不使用 Emoji）。"
    ),
    tools=[calculate_driving_route, get_city_weather, exit_loop],
    output_key="critique_feedback",
)

stay_review_cycle = SequentialAgent(
    name="stay_review_cycle",
    description="One Generator -> Critic iteration.",
    sub_agents=[stay_planner_agent, commute_critic_agent],
)

root_agent = LoopAgent(
    name="concert_stay_loop",
    description=(
        "Loop / Review & Critique workflow: iteratively proposes and validates concert hotel areas "
        "until real driving time satisfies the hard threshold or max_iterations is reached."
    ),
    sub_agents=[stay_review_cycle],
    max_iterations=3,
)
