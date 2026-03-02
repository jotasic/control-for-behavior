"""진입점: 실행 모드에 따라 시뮬레이션 또는 Godot 연동 BT를 실행한다.

사용법:
    uv run python main.py          # 시뮬레이션 모드 (기본값)
    uv run python main.py --godot  # Godot 연동 모드
"""

import argparse
import asyncio

import py_trees

from core.bt.runner import run_bt_loop
from core.bt.visualizer import create_snapshot_tree, print_tree
from src.behaviors.patrol import build_patrol_tree
from src.tasks.base.patrol_task import Waypoint


def run_sim() -> None:
    """시뮬레이션 모드: Unity 없이 내부 로직으로 BT를 실행한다."""
    from core.bt.visualizer import tick_and_print
    from src.tasks.sim.alarm_task import SimAlarmTask
    from src.tasks.sim.patrol_task import SimPatrolTask

    patrol_task = SimPatrolTask(
        waypoints=[
            Waypoint(0.0, 0.0),
            Waypoint(10.0, 0.0),
            Waypoint(10.0, 10.0),
            Waypoint(0.0, 10.0),
        ]
    )
    alarm_task = SimAlarmTask(ring_duration_sec=3.0)
    root = build_patrol_tree(patrol_task, alarm_task)

    print("=== 트리 구조 ===")
    print_tree(root)

    print("\n=== 틱 실행 (적 미감지 — 순찰 중) ===")
    tree, _ = create_snapshot_tree(root)
    tick_and_print(tree, tick_count=5, print_blackboard=True)

    print("\n=== 적 감지 — 알람 발동 ===")
    patrol_task.enemy_detected = True
    tick_and_print(tree, tick_count=5, print_blackboard=True)

    print("\n=== 적 사라짐 — 순찰 재개 ===")
    patrol_task.enemy_detected = False
    tick_and_print(tree, tick_count=5, print_blackboard=True)


async def run_godot() -> None:
    """Godot 연동 모드: TCP로 Godot와 통신하며 BT를 실행한다.

    아키텍처:
        GodotBridge (백그라운드 스레드)
            Godot TCP ↔ 내부 ZMQ 브리지 역할
        BT 태스크 (메인 스레드)
            내부 ZMQ 토픽으로 상태 수신 / 명령 송신
    """
    from core.network.godot_bridge import GodotBridge
    from src.tasks.godot.alarm_task import GodotAlarmTask
    from src.tasks.godot.patrol_task import GodotPatrolTask

    print("Godot 연결 대기 중... (Godot 씬을 먼저 실행하세요)")

    bridge = GodotBridge()
    bridge.start()

    patrol_task = GodotPatrolTask()
    alarm_task = GodotAlarmTask(ring_duration_sec=3.0)

    root = build_patrol_tree(patrol_task, alarm_task)

    print("=== 트리 구조 ===")
    print_tree(root)

    tree, _ = create_snapshot_tree(root)

    print("\n=== Godot 연동 BT 실행 중 (Ctrl+C로 종료) ===")
    try:
        await run_bt_loop(tree, tick_hz=10.0, print_blackboard=True)
    finally:
        bridge.stop()
        print("Godot 연결 종료.")


def main() -> None:
    """실행 모드를 파싱하고 해당 모드로 BT를 실행한다."""
    parser = argparse.ArgumentParser(description="Behavior Tree 실행")
    parser.add_argument("--godot", action="store_true", help="Godot 연동 모드로 실행")
    args = parser.parse_args()

    if args.godot:
        asyncio.run(run_godot())
    else:
        run_sim()


if __name__ == "__main__":
    main()
