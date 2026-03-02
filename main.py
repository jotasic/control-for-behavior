"""진입점: Task를 생성하고 BT에 주입하여 실행한다."""

from core.bt.visualizer import create_snapshot_tree, print_tree, tick_and_print
from src.behaviors.patrol import build_patrol_tree
from src.tasks.patrol_task import PatrolTask, Waypoint


def main() -> None:
    """순찰 태스크를 생성하고 트리에 주입한 뒤 시각화 데모를 실행한다."""
    task = PatrolTask(
        waypoints=[
            Waypoint(0.0, 0.0),
            Waypoint(10.0, 0.0),
            Waypoint(10.0, 10.0),
            Waypoint(0.0, 10.0),
        ]
    )

    root = build_patrol_tree(task)

    print("=== 트리 구조 ===")
    print_tree(root)

    print("\n=== 틱 실행 (적 미감지) — Blackboard 포함 ===")
    tree, _ = create_snapshot_tree(root)
    tick_and_print(tree, tick_count=5, print_blackboard=True)

    print("\n=== 적 감지 상태로 변경 ===")
    task.enemy_detected = True
    tick_and_print(tree, tick_count=2, print_blackboard=True)


if __name__ == "__main__":
    main()
