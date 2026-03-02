"""순찰 트리 팩토리: detection + navigation behaviors를 조합하여 순찰 트리를 생성한다.

트리 구조:
    Selector (루트, memory=False)
    ├── Sequence (침입자 대응, memory=False)  ← Guard
    │   ├── IsEnemyDetected                   ← BB read
    │   └── Sequence (알람 액션, memory=True) ← Commit
    │       ├── StopMovement
    │       └── TriggerAlarm
    └── <move_action>                         ← PatrolWaypoint 등 교체 가능

상태(enemy_detected, position)는 Robot 구현체가 Blackboard에 직접 기록한다.
EnemyStateToBlackboard 노드는 불필요하다.
"""

import py_trees

from src.behaviors.detection import IsEnemyDetected, TriggerAlarm
from src.behaviors.navigation import StopMovement
from src.core.robot.robot import Robot


def build_patrol_tree(
    robot: Robot,
    move_action: py_trees.behaviour.Behaviour,
) -> py_trees.behaviour.Behaviour:
    """로봇과 이동 노드를 주입받아 순찰 행동 트리를 조합하여 반환한다.

    Args:
        robot: 알람/정지 명령에 사용할 로봇.
        move_action: 순찰 이동을 담당하는 BT 노드 (PatrolWaypoint 등).

    Returns:
        순찰 트리의 루트 노드.
    """
    alarm_actions = py_trees.composites.Sequence(name="알람 액션", memory=True)
    alarm_actions.add_children([StopMovement(robot), TriggerAlarm(robot)])

    enemy_response = py_trees.composites.Sequence(name="침입자 대응", memory=False)
    enemy_response.add_children([IsEnemyDetected(), alarm_actions])

    root = py_trees.composites.Selector(name="순찰", memory=False)
    root.add_children([enemy_response, move_action])

    return root
