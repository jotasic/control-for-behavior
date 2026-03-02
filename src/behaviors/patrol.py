"""순찰 시나리오: BT 노드 클래스 모음.

실제 상태와 로직은 PatrolTask에 위임하고,
각 노드는 결과를 BT 상태(Status)로 변환하는 역할만 담당한다.
"""

import py_trees

from src.tasks.patrol_task import PatrolTask, Waypoint


class IsEnemyDetected(py_trees.behaviour.Behaviour):
    """조건 노드: PatrolTask에 적 감지 여부를 묻고 상태를 반환한다."""

    def __init__(self, task: PatrolTask, name: str = "적 감지 확인") -> None:
        """노드를 초기화한다.

        Args:
            task: 상태와 로직을 담당하는 순찰 태스크.
            name: 노드 표시 이름.
        """
        super().__init__(name=name)
        self.task = task

    def update(self) -> py_trees.common.Status:
        """적 감지 여부를 확인하여 BT 상태로 반환한다.

        Returns:
            적이 감지되면 SUCCESS, 아니면 FAILURE.
        """
        if self.task.is_enemy_detected():
            return py_trees.common.Status.SUCCESS
        return py_trees.common.Status.FAILURE


class MoveToWaypoint(py_trees.behaviour.Behaviour):
    """액션 노드: PatrolTask에 이동을 위임하고 도착 여부로 상태를 반환한다."""

    def __init__(self, task: PatrolTask, name: str = "웨이포인트 이동") -> None:
        """노드를 초기화한다.

        Args:
            task: 상태와 로직을 담당하는 순찰 태스크.
            name: 노드 표시 이름.
        """
        super().__init__(name=name)
        self.task = task

    def update(self) -> py_trees.common.Status:
        """한 틱 이동을 실행하고 도착 여부를 BT 상태로 반환한다.

        Returns:
            도착하면 SUCCESS, 이동 중이면 RUNNING.
        """
        arrived = self.task.move_to_waypoint()
        pos = self.task.current_position()
        self.logger.debug(f"현재 위치: ({pos.x:.2f}, {pos.y:.2f})")

        return py_trees.common.Status.SUCCESS if arrived else py_trees.common.Status.RUNNING


def build_patrol_tree(task: PatrolTask) -> py_trees.behaviour.Behaviour:
    """PatrolTask를 주입받아 순찰 행동 트리를 조합하여 반환한다.

    트리 구조:
        Selector (순찰 루트)
        ├── IsEnemyDetected  [조건 — 적 감지 시 SUCCESS로 탈출]
        └── MoveToWaypoint   [액션 — 이동 중 RUNNING, 도착 시 SUCCESS]

    Args:
        task: 상태와 로직을 담당하는 순찰 태스크.

    Returns:
        순찰 트리의 루트 노드.
    """
    root = py_trees.composites.Selector(name="순찰", memory=False)
    root.add_children([
        IsEnemyDetected(task),
        MoveToWaypoint(task),
    ])
    return root
