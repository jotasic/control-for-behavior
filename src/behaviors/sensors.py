"""센서 퍼블리셔 BT 노드: 로봇 센서 값을 Blackboard에 기록한다.

매 틱마다 robot.get_*() 메서드로 센서 값을 읽어 Blackboard에 쓴다.
항상 RUNNING을 반환하여 Parallel 루트의 BT 루프를 유지한다.
"""

import py_trees

from src.behaviors.bb_keys import (
    BB_ENEMY_DETECTED,
    BB_GOAL,
    BB_GOAL_REACHED,
    BB_MAZE_POSITION,
    BB_MAZE_SIZE,
    BB_POSITION,
    BB_WALLS,
)
from src.core.robot.robot import MazeCell, Robot, Waypoint


class PatrolSensorPublisher(py_trees.behaviour.Behaviour):
    """순찰 시나리오 센서 퍼블리셔.

    로봇에서 적 감지 여부와 현재 위치를 읽어 Blackboard에 기록한다.
    항상 RUNNING을 반환한다.
    """

    def __init__(self, robot: Robot, name: str = "순찰 센서 퍼블리셔") -> None:
        """노드를 초기화하고 Blackboard write 권한을 등록한다.

        Args:
            robot: 센서 데이터를 읽을 로봇.
            name: 노드 표시 이름.
        """
        super().__init__(name=name)
        self._robot = robot
        self._bb = self.attach_blackboard_client(name=self.name)
        self._bb.register_key(BB_ENEMY_DETECTED, access=py_trees.common.Access.WRITE)
        self._bb.register_key(BB_POSITION, access=py_trees.common.Access.WRITE)
        self._bb.enemy_detected = False
        self._bb.position = Waypoint(0.0, 0.0)

    def update(self) -> py_trees.common.Status:
        """센서 값을 읽어 Blackboard에 기록한다.

        Returns:
            항상 RUNNING.
        """
        self._bb.enemy_detected = self._robot.get_enemy_detected()
        raw_pos = self._robot.get_sensor("position")
        if raw_pos and "x" in raw_pos:
            self._bb.position = Waypoint(x=raw_pos["x"], y=raw_pos["y"])
        return py_trees.common.Status.RUNNING


class MazeSensorPublisher(py_trees.behaviour.Behaviour):
    """미로 시나리오 센서 퍼블리셔.

    로봇에서 위치, 벽 정보, 목표 도착 여부 등을 읽어 Blackboard에 기록한다.
    항상 RUNNING을 반환한다.
    """

    def __init__(self, robot: Robot, name: str = "미로 센서 퍼블리셔") -> None:
        """노드를 초기화하고 Blackboard write 권한을 등록한다.

        Args:
            robot: 센서 데이터를 읽을 로봇.
            name: 노드 표시 이름.
        """
        super().__init__(name=name)
        self._robot = robot
        self._bb = self.attach_blackboard_client(name=self.name)
        self._bb.register_key(BB_MAZE_POSITION, access=py_trees.common.Access.WRITE)
        self._bb.register_key(BB_WALLS, access=py_trees.common.Access.WRITE)
        self._bb.register_key(BB_GOAL_REACHED, access=py_trees.common.Access.WRITE)
        self._bb.register_key(BB_GOAL, access=py_trees.common.Access.WRITE)
        self._bb.register_key(BB_MAZE_SIZE, access=py_trees.common.Access.WRITE)
        self._bb.maze_position = MazeCell(col=0, row=0)
        self._bb.walls = {"north": False, "south": False, "east": False, "west": False}
        self._bb.goal_reached = False
        self._bb.goal = {"col": 0, "row": 0}
        self._bb.maze_size = {"cols": 1, "rows": 1}

    def update(self) -> py_trees.common.Status:
        """센서 값을 읽어 Blackboard에 기록한다.

        Returns:
            항상 RUNNING.
        """
        raw_pos = self._robot.get_sensor("position")
        if raw_pos and "col" in raw_pos:
            self._bb.maze_position = MazeCell(col=raw_pos["col"], row=raw_pos["row"])

        self._bb.walls = self._robot.get_walls()
        self._bb.goal_reached = bool(self._robot.get_sensor("goal_reached"))

        raw_goal = self._robot.get_sensor("goal")
        if raw_goal:
            self._bb.goal = raw_goal

        raw_size = self._robot.get_sensor("maze_size")
        if raw_size:
            self._bb.maze_size = raw_size

        return py_trees.common.Status.RUNNING
