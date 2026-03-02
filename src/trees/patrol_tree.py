"""순찰 트리 팩토리.

트리 구조:
    Parallel (SuccessOnAll)
    ├── PatrolSensorPublisher      ← 항상 RUNNING
    └── Selector (memory=False)
        ├── Sequence (침입자 대응, memory=False)
        │   ├── IsEnemyDetected
        │   └── Sequence (알람 액션, memory=True)
        │       ├── StopMovement
        │       └── TriggerAlarm
        └── Sequence (순찰 이동, memory=False)
            ├── PatrolNavigate     ← BB_POSITION read, BB_TARGET write, 항상 SUCCESS
            └── MoveToTarget       ← BB_TARGET read → send_move(), 항상 RUNNING
"""

import py_trees

from src.behaviors.detection import IsEnemyDetected, TriggerAlarm
from src.behaviors.navigation import MoveToTarget, PatrolNavigate, StopMovement
from src.behaviors.sensors import PatrolSensorPublisher
from src.core.robot.robot import Robot, Waypoint


def build_patrol_tree(
    robot: Robot,
    waypoints: list[Waypoint] | None = None,
) -> py_trees.behaviour.Behaviour:
    """로봇을 주입받아 순찰 행동 트리를 조합하여 반환한다.

    Args:
        robot: 알람/정지/이동 명령에 사용할 로봇.
        waypoints: 순찰 웨이포인트 목록. None이면 기본값 사용.

    Returns:
        순찰 트리의 루트 노드.
    """
    alarm_actions = py_trees.composites.Sequence(name="알람 액션", memory=True)
    alarm_actions.add_children([StopMovement(robot), TriggerAlarm(robot)])

    enemy_response = py_trees.composites.Sequence(name="침입자 대응", memory=False)
    enemy_response.add_children([IsEnemyDetected(), alarm_actions])

    patrol_movement = py_trees.composites.Sequence(name="순찰 이동", memory=False)
    patrol_movement.add_children([PatrolNavigate(waypoints), MoveToTarget(robot)])

    logic = py_trees.composites.Selector(name="순찰 로직", memory=False)
    logic.add_children([enemy_response, patrol_movement])

    root = py_trees.composites.Parallel(
        name="순찰",
        policy=py_trees.common.ParallelPolicy.SuccessOnAll(),
    )
    root.add_children([PatrolSensorPublisher(robot), logic])

    return root
