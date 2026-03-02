"""미로 탐색 트리 팩토리.

트리 구조:
    Parallel (SuccessOnAll)
    ├── MazeSensorPublisher        ← 항상 RUNNING
    └── Selector (memory=False)
        ├── IsMazeGoalReached      ← BB_GOAL_REACHED read (시뮬레이터 트리거)
        └── Sequence (memory=False)
            ├── MazeNavigate       ← 벽 센서 + BFS → BB_NEXT_STEP write, 항상 SUCCESS
            └── StepMove           ← BB_NEXT_STEP read → send_step(), 항상 RUNNING
"""

import py_trees

from src.behaviors.navigation import IsMazeGoalReached, MazeNavigate, StepMove
from src.behaviors.sensors import MazeSensorPublisher
from src.core.robot.robot import Robot


def build_maze_tree(robot: Robot) -> py_trees.behaviour.Behaviour:
    """로봇을 주입받아 미로 탐색 행동 트리를 반환한다.

    Args:
        robot: 스텝 이동/정지 명령에 사용할 로봇.

    Returns:
        미로 탐색 트리의 루트 노드.
    """
    nav_sequence = py_trees.composites.Sequence(name="미로 이동", memory=False)
    nav_sequence.add_children([MazeNavigate(), StepMove(robot)])

    logic = py_trees.composites.Selector(name="미로 로직", memory=False)
    logic.add_children([IsMazeGoalReached(), nav_sequence])

    root = py_trees.composites.Parallel(
        name="미로 탐색",
        policy=py_trees.common.ParallelPolicy.SuccessOnAll(),
    )
    root.add_children([MazeSensorPublisher(robot), logic])

    return root
