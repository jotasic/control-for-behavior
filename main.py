"""진입점: 시나리오 또는 텍스트 시뮬레이션 모드로 BT를 실행한다.

사용법:
    uv run python main.py                      # 텍스트 시뮬레이션 (기본값)
    uv run python main.py --scenario patrol    # 순찰 시나리오 (Pygame)
"""

import argparse
import importlib


def run_sim() -> None:
    """텍스트 시뮬레이션 모드: 시각화 없이 BT 로직만 실행한다."""
    from src.behaviors.navigation import PatrolWaypoint
    from src.core.robot.robot import Waypoint
    from src.core.robot.sim_robot import SimRobot
    from src.core.utils.visualizer import create_snapshot_tree, print_tree, tick_and_print
    from src.trees.patrol_tree import build_patrol_tree

    robot = SimRobot(move_speed=2.0)
    move_action = PatrolWaypoint(
        robot,
        waypoints=[
            Waypoint(0.0, 0.0),
            Waypoint(10.0, 0.0),
            Waypoint(10.0, 10.0),
            Waypoint(0.0, 10.0),
        ],
    )
    root = build_patrol_tree(robot, move_action)

    print("=== 트리 구조 ===")
    print_tree(root)

    print("\n=== 틱 실행 (적 미감지 — 순찰 중) ===")
    tree, _ = create_snapshot_tree(root)
    tick_and_print(tree, tick_count=5, print_blackboard=True)

    print("\n=== 적 감지 — 알람 발동 ===")
    robot.enemy_detected = True
    tick_and_print(tree, tick_count=5, print_blackboard=True)

    print("\n=== 적 사라짐 — 순찰 재개 ===")
    robot.enemy_detected = False
    tick_and_print(tree, tick_count=5, print_blackboard=True)


def main() -> None:
    """실행 모드를 파싱하고 해당 모드로 BT를 실행한다."""
    parser = argparse.ArgumentParser(description="Behavior Tree 실행")
    parser.add_argument(
        "--scenario",
        metavar="SCENARIO",
        help="실행할 시나리오 이름 (예: patrol, maze)",
    )
    args = parser.parse_args()

    if args.scenario:
        module = importlib.import_module(f"src.scenarios.{args.scenario}")
        module.run()
    else:
        run_sim()


if __name__ == "__main__":
    main()
