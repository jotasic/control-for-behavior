"""미로 탐색 트리 팩토리: detection + maze navigation behaviors를 조합하여 미로 탐색 트리를 생성한다.

트리 구조:
    Selector (루트, memory=False)
    ├── Sequence (침입자 대응, memory=False)  ← Guard
    │   ├── IsEnemyDetected                   ← BB read
    │   └── Sequence (알람 액션, memory=True) ← Commit
    │       ├── StopMovement
    │       └── TriggerAlarm
    └── MazeNavigate                          ← BFS 미로 탐색

상태(enemy_detected, maze_position, goal, maze_size)는 Robot 구현체가 Blackboard에 직접 기록한다.
"""

import py_trees

from src.behaviors.detection import IsEnemyDetected, TriggerAlarm
from src.behaviors.navigation import MazeNavigate, StopMovement
from src.core.robot.robot import Robot


def build_maze_tree(robot: Robot) -> py_trees.behaviour.Behaviour:
    """로봇을 주입받아 미로 탐색 행동 트리를 조합하여 반환한다.

    Args:
        robot: 알람/정지/이동 명령에 사용할 로봇.

    Returns:
        미로 탐색 트리의 루트 노드.
    """
    alarm_actions = py_trees.composites.Sequence(name="알람 액션", memory=True)
    alarm_actions.add_children([StopMovement(robot), TriggerAlarm(robot)])

    enemy_response = py_trees.composites.Sequence(name="침입자 대응", memory=False)
    enemy_response.add_children([IsEnemyDetected(), alarm_actions])

    root = py_trees.composites.Selector(name="미로 탐색", memory=False)
    root.add_children([enemy_response, MazeNavigate(robot)])

    return root
