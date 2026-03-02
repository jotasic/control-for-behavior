"""미로 탐색 트리 팩토리: MazeNavigate 노드로 미로 탐색 트리를 생성한다."""

import py_trees

from src.behaviors.navigation import MazeNavigate
from src.core.robot.robot import Robot


def build_maze_tree(robot: Robot) -> py_trees.behaviour.Behaviour:
    """로봇을 주입받아 미로 탐색 행동 트리를 반환한다.

    Args:
        robot: 이동 명령에 사용할 로봇.

    Returns:
        미로 탐색 트리의 루트 노드.
    """
    return MazeNavigate(robot)
