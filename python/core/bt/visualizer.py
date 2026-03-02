"""py-trees 내장 도구를 활용한 행동 트리 시각화 유틸리티."""

import py_trees


def print_tree(root: py_trees.behaviour.Behaviour, show_status: bool = False) -> None:
    """트리 구조를 유니코드 문자로 콘솔에 출력한다.

    Args:
        root: 트리의 루트 노드.
        show_status: True이면 각 노드의 현재 상태를 함께 표시한다.
    """
    print(py_trees.display.unicode_tree(root=root, show_status=show_status))


def create_snapshot_tree(
    root: py_trees.behaviour.Behaviour,
) -> tuple[py_trees.trees.BehaviourTree, py_trees.visitors.SnapshotVisitor]:
    """SnapshotVisitor가 부착된 BehaviourTree를 생성한다.

    틱 단위 디버깅에 사용한다.

    Args:
        root: 트리의 루트 노드.

    Returns:
        (BehaviourTree, SnapshotVisitor) 튜플.
    """
    tree = py_trees.trees.BehaviourTree(root=root)
    snapshot_visitor = py_trees.visitors.SnapshotVisitor()
    tree.add_visitor(snapshot_visitor)
    tree.setup(timeout=15)
    return tree, snapshot_visitor


def tick_and_print(
    tree: py_trees.trees.BehaviourTree,
    tick_count: int = 1,
    print_blackboard: bool = False,
) -> None:
    """트리를 틱하고 각 틱 이후 상태를 출력한다.

    Args:
        tree: 실행할 행동 트리.
        tick_count: 실행할 틱 횟수.
        print_blackboard: True이면 각 틱 이후 블랙보드 내용도 출력한다.
    """
    py_trees.logging.level = py_trees.logging.Level.DEBUG
    for _ in range(tick_count):
        print(f"\n--- Tick {tree.count + 1} ---")
        tree.tick()
        print_tree(tree.root, show_status=True)

        if print_blackboard:
            print(py_trees.display.unicode_blackboard())
