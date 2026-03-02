"""진입점: Task를 생성하고 BT에 주입하여 실행한다."""

from core.bt.visualizer import create_snapshot_tree, print_tree, tick_and_print
from src.behaviors.patrol import build_patrol_tree
from src.tasks.alarm_task import AlarmTask
from src.tasks.patrol_task import PatrolTask, Waypoint


def main() -> None:
    """순찰 태스크와 알람 태스크를 생성하고 트리에 주입한 뒤 실행한다."""
    patrol_task = PatrolTask(
        waypoints=[
            Waypoint(0.0, 0.0),
            Waypoint(10.0, 0.0),
            Waypoint(10.0, 10.0),
            Waypoint(0.0, 10.0),
        ]
    )
    alarm_task = AlarmTask(ring_duration=3)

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
