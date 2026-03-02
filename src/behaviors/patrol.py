"""순찰 시나리오: 단순 순찰 행동 트리를 구성하는 노드 클래스 모음."""

import py_trees


class IsEnemyDetected(py_trees.behaviour.Behaviour):
    """조건 노드: 적이 감지 범위 안에 있는지 확인한다.

    Returns:
        적이 감지되면 SUCCESS, 아니면 FAILURE.
    """

    def __init__(self, name: str = "IsEnemyDetected") -> None:
        """노드를 초기화한다.

        Args:
            name: 노드 표시 이름.
        """
        super().__init__(name=name)

    def update(self) -> py_trees.common.Status:
        """적 감지 상태를 확인한다.

        Returns:
            FAILURE (스텁 — 실제 센서/블랙보드 로직으로 교체 필요).
        """
        # TODO: 실제 센서 또는 블랙보드 값으로 교체
        return py_trees.common.Status.FAILURE


class MoveToWaypoint(py_trees.behaviour.Behaviour):
    """액션 노드: 다음 웨이포인트를 향해 에이전트를 이동시킨다.

    Returns:
        이동 중에는 RUNNING, 도착하면 SUCCESS.
    """

    def __init__(self, name: str = "MoveToWaypoint") -> None:
        """노드를 초기화한다.

        Args:
            name: 노드 표시 이름.
        """
        super().__init__(name=name)

    def update(self) -> py_trees.common.Status:
        """웨이포인트를 향한 이동을 한 틱 실행한다.

        Returns:
            RUNNING (스텁 — 실제 이동 로직으로 교체 필요).
        """
        # TODO: 실제 이동 로직 구현
        return py_trees.common.Status.RUNNING


def build_patrol_tree() -> py_trees.behaviour.Behaviour:
    """순찰 행동 트리를 조합하여 반환한다.

    트리 구조:
        Sequence (Root)
        ├── IsEnemyDetected  [조건]
        └── MoveToWaypoint   [액션]

    Returns:
        순찰 트리의 루트 노드.
    """
    root = py_trees.composites.Sequence(name="Patrol", memory=True)
    root.add_children([
        IsEnemyDetected(),
        MoveToWaypoint(),
    ])
    return root
