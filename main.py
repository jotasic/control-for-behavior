"""진입점: 행동 트리를 조합하고 실행한다."""

from core.bt.visualizer import create_snapshot_tree, print_tree, tick_and_print
from src.behaviors.patrol import build_patrol_tree


def main() -> None:
    """순찰 트리를 빌드하고 시각화 데모를 실행한다."""
    root = build_patrol_tree()

    print("=== 트리 구조 ===")
    print_tree(root)

    print("\n=== 틱 실행 ===")
    tree, _ = create_snapshot_tree(root)
    tick_and_print(tree, tick_count=3)


if __name__ == "__main__":
    main()
