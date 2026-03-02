"""진입점: Task를 생성하고 BT에 주입하여 실행한다."""

from core.bt.visualizer import create_snapshot_tree, print_tree, tick_and_print
from src.behaviors.patrol import build_patrol_tree
from src.tasks.base.patrol_task import Waypoint
from src.tasks.sim.alarm_task import SimAlarmTask
from src.tasks.sim.patrol_task import SimPatrolTask


def main() -> None:
    """순찰 태스크와 알람 태스크를 생성하고 트리에 주입한 뒤 실행한다."""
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


if __name__ == "__main__":
    main()
