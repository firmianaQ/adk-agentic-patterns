from __future__ import annotations

import argparse
import asyncio
import json
import os
import sqlite3
import sys
from pathlib import Path

from dotenv import load_dotenv
from google.adk.runners import Runner
from google.adk.sessions import DatabaseSessionService, InMemorySessionService
from google.genai import types

PROJECT_DIR = Path(__file__).resolve().parent
AGENTS_DIR = PROJECT_DIR / "agents"
INBOX_ENV = Path("/home/rpp/workspaces/ytb-downloads/_inbox/adk-deepseek-tutorial/.env")

sys.path.insert(0, str(AGENTS_DIR))


def load_api_key() -> None:
    """Load DEEPSEEK_API_KEY from environment, local .env, or workspace inbox .env."""
    if not os.getenv("DEEPSEEK_API_KEY"):
        local_env = PROJECT_DIR / ".env"
        if local_env.is_file():
            load_dotenv(local_env)
    if not os.getenv("DEEPSEEK_API_KEY") and INBOX_ENV.is_file():
        load_dotenv(INBOX_ENV)
    if not os.getenv("DEEPSEEK_API_KEY"):
        raise RuntimeError(
            "未检测到 DEEPSEEK_API_KEY。请在环境变量、本目录 .env 或工作区配置文件中设置。"
        )


def split_scopes(state: dict) -> dict[str, dict]:
    grouped: dict[str, dict] = {"session": {}, "user": {}, "app": {}, "temp": {}}
    for key, val in sorted(state.items()):
        if key.startswith("user:"):
            grouped["user"][key] = val
        elif key.startswith("app:"):
            grouped["app"][key] = val
        elif key.startswith("temp:"):
            grouped["temp"][key] = val
        else:
            grouped["session"][key] = val
    return grouped


async def send_turn(
    runner: Runner,
    *,
    user_id: str,
    session_id: str,
    prompt: str,
) -> tuple[str, list[str]]:
    """Send one user turn through Runner and collect final text plus invoked tool names."""
    content = types.Content(role="user", parts=[types.Part.from_text(text=prompt)])
    tool_calls: list[str] = []
    final_parts: list[str] = []

    async for event in runner.run_async(
        user_id=user_id,
        session_id=session_id,
        new_message=content,
    ):
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.function_call and part.function_call.name:
                    tool_calls.append(part.function_call.name)
                if event.is_final_response() and part.text:
                    final_parts.append(part.text)

    return "\n".join(final_parts).strip(), tool_calls


async def demo_in_memory(agent) -> None:
    print("=" * 72)
    print("[Part A] InMemorySessionService：内存会话重启即失")
    print("=" * 72)

    app_name = "p08_sqlite_trip"
    user_id = "family_wang"
    session_id = "mem_sess_01"

    mem_service_1 = InMemorySessionService()
    await mem_service_1.create_session(
        app_name=app_name,
        user_id=user_id,
        session_id=session_id,
    )
    runner_1 = Runner(
        agent=agent,
        app_name=app_name,
        session_service=mem_service_1,
    )

    prompt = "计划 2026-12-08 去杭州西湖两日游，预算 1500 元，把雨伞加入行前清单。"
    reply, tools = await send_turn(
        runner_1, user_id=user_id, session_id=session_id, prompt=prompt
    )
    sess_before = await mem_service_1.get_session(
        app_name=app_name, user_id=user_id, session_id=session_id
    )
    print(f"Turn 1 工具调用: {tools}")
    print(f"Turn 1 回复摘要: {reply[:180]}{'...' if len(reply) > 180 else ''}")
    print("重启前内存 State:", json.dumps(split_scopes(sess_before.state), ensure_ascii=False))
    await runner_1.close()

    # Simulate process restart with a brand-new InMemorySessionService instance
    mem_service_2 = InMemorySessionService()
    sess_after = await mem_service_2.get_session(
        app_name=app_name, user_id=user_id, session_id=session_id
    )
    print(f"模拟重启后 get_session({session_id!r}) -> {sess_after!r}")
    assert sess_after is None, "InMemorySessionService 重启后不应保留旧会话"
    print("结论：InMemorySessionService 重启后会话与状态全部清空。\n")


async def demo_sqlite_persistence(agent, db_path: Path) -> None:
    print("=" * 72)
    print(f"[Part B] DatabaseSessionService (SQLite): {db_path}")
    print("=" * 72)

    if db_path.exists():
        db_path.unlink()

    db_url = f"sqlite+aiosqlite:///{db_path}"
    app_name = "p08_sqlite_trip"
    user_id = "family_wang"
    sess_01 = "sess_01"
    sess_02 = "sess_02"

    # --- Phase 1: Record trip plan + user profile, then close service ---
    print("\n--- Phase 1：首次运行（记录行程、预算、清单与用户偏好） ---")
    service_1 = DatabaseSessionService(db_url=db_url)
    await service_1.create_session(
        app_name=app_name,
        user_id=user_id,
        session_id=sess_01,
    )
    runner_1 = Runner(
        agent=agent,
        app_name=app_name,
        session_service=service_1,
    )

    turn1_prompt = (
        "计划 2026-12-08 带 1 位娃从上海虹桥出发去杭州西湖两日游，"
        "预算 1500 元，把雨伞和儿童水壶加入行前清单。"
    )
    reply_1, tools_1 = await send_turn(
        runner_1, user_id=user_id, session_id=sess_01, prompt=turn1_prompt
    )
    state_p1 = (
        await service_1.get_session(
            app_name=app_name, user_id=user_id, session_id=sess_01
        )
    ).state
    print(f"Phase 1 Turn 1 工具调用: {tools_1}")
    print(f"Phase 1 Turn 1 回复:\n{reply_1}\n")
    print("Phase 1 落盘后 State:", json.dumps(split_scopes(state_p1), ensure_ascii=False))
    await runner_1.close()
    await service_1.close()

    # --- Phase 2: Brand-new DatabaseSessionService + Runner on the same SQLite DB ---
    print("\n--- Phase 2：模拟服务重启（全新 DatabaseSessionService + Runner） ---")
    service_2 = DatabaseSessionService(db_url=db_url)
    runner_2 = Runner(
        agent=agent,
        app_name=app_name,
        session_service=service_2,
    )

    restored = await service_2.get_session(
        app_name=app_name, user_id=user_id, session_id=sess_01
    )
    assert restored is not None, "重启后应能从 SQLite 恢复 sess_01"
    restored_scopes = split_scopes(restored.state)
    print("重启后直接读取 sess_01 State:", json.dumps(restored_scopes, ensure_ascii=False))
    assert restored.state.get("trip_city"), "trip_city 应在重启后保留"
    assert restored.state.get("budget_cny") == 1500.0, "budget_cny 应在重启后保留为 1500.0"
    assert restored.state.get("checklist"), "checklist 应在重启后保留"
    assert not restored_scopes["temp"], "temp: 键不应被持久化到重启后"

    # Turn 2 on SAME session_id
    turn2_prompt = "核对预算还剩多少，查明天杭州天气，再算西湖到灵隐寺的车程。"
    reply_2, tools_2 = await send_turn(
        runner_2, user_id=user_id, session_id=sess_01, prompt=turn2_prompt
    )
    after_turn2 = await service_2.get_session(
        app_name=app_name, user_id=user_id, session_id=sess_01
    )
    turn2_scopes = split_scopes(after_turn2.state)
    print(f"\nPhase 2 Turn 2 (同 sess_01) 工具调用: {tools_2}")
    print(f"Phase 2 Turn 2 回复:\n{reply_2}\n")
    print("Turn 2 结束后 sess_01 持久化 State:", json.dumps(turn2_scopes, ensure_ascii=False))
    assert not turn2_scopes["temp"], "Turn 2 结束后 temp: 键应自动清空不落库"

    # Turn 3 on NEW session_id with SAME user_id
    await service_2.create_session(
        app_name=app_name,
        user_id=user_id,
        session_id=sess_02,
    )
    turn3_prompt = (
        "这是我新开的对话，请问你还记得我的常住出发地和家庭出行备注吗？"
        "另外当前新会话里有没有之前杭州行程的清单？请先核对状态再回答。"
    )
    reply_3, tools_3 = await send_turn(
        runner_2, user_id=user_id, session_id=sess_02, prompt=turn3_prompt
    )
    after_turn3 = await service_2.get_session(
        app_name=app_name, user_id=user_id, session_id=sess_02
    )
    turn3_scopes = split_scopes(after_turn3.state)
    print(f"\nPhase 2 Turn 3 (新 sess_02, 同 user_id) 工具调用: {tools_3}")
    print(f"Phase 2 Turn 3 回复:\n{reply_3}\n")
    print("Turn 3 结束后 sess_02 State:", json.dumps(turn3_scopes, ensure_ascii=False))

    assert after_turn3.state.get("user:home_city"), "user:home_city 应跨会话保留"
    assert after_turn3.state.get("user:family_note"), "user:family_note 应跨会话保留"
    assert after_turn3.state.get("app:series_name"), "app:series_name 应跨会话保留"
    assert "trip_city" not in after_turn3.state, "旧会话 trip_city 不应泄露到 sess_02"
    assert "checklist" not in after_turn3.state, "旧会话 checklist 不应泄露到 sess_02"

    await runner_2.close()
    await service_2.close()


def inspect_sqlite_schema(db_path: Path) -> None:
    print("\n" + "=" * 72)
    print(f"[Part C] SQLite 实际表结构与行数巡检: {db_path}")
    print("=" * 72)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        tables = [
            row[0]
            for row in cur.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            ).fetchall()
        ]
        print(f"发现数据表 ({len(tables)} 张): {tables}")
        for table in tables:
            count = cur.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
            cols = [
                info[1] for info in cur.execute(f'PRAGMA table_info("{table}")').fetchall()
            ]
            print(f"  - {table}: {count} 行 | 列: {cols}")


async def main() -> None:
    parser = argparse.ArgumentParser(
        description="EP03 Sessions & State + SQLite Persistence end-to-end demo"
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=Path("/tmp/ep03_trip_sessions.db"),
        help="Path to SQLite DB file (default: /tmp/ep03_trip_sessions.db)",
    )
    parser.add_argument(
        "--keep-db",
        action="store_true",
        help="Keep the generated SQLite DB file after finishing",
    )
    args = parser.parse_args()

    load_api_key()
    from p08_sqlite_trip.agent import root_agent

    await demo_in_memory(root_agent)
    await demo_sqlite_persistence(root_agent, args.db)
    inspect_sqlite_schema(args.db)

    if not args.keep_db and args.db.exists():
        args.db.unlink()
        print(f"\n已清理临时数据库文件: {args.db}")

    print("\n全部持久化与作用域隔离校验通过。")


if __name__ == "__main__":
    asyncio.run(main())
