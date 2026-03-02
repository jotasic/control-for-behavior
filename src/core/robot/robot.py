"""로봇 추상 기반 클래스 및 공유 Blackboard 키 정의."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

import py_trees

# BT 노드와 Robot 구현체가 공유하는 Blackboard 키
BB_ENEMY_DETECTED: str = "enemy_detected"
BB_POSITION: str = "position"

# 미로 시나리오 Blackboard 키
BB_MAZE_POSITION: str = "maze_position"
BB_GOAL: str = "goal"
BB_MAZE_SIZE: str = "maze_size"


@dataclass
class Waypoint:
    """웨이포인트 좌표.

    Attributes:
        x: X축 위치.
        y: Y축 위치.
    """

    x: float
    y: float


@dataclass
class MazeCell:
    """미로 격자 좌표.

    Attributes:
        col: 열(column) 인덱스.
        row: 행(row) 인덱스.
    """

    col: int
    row: int


class Robot(ABC):
    """로봇 추상 기반 클래스.

    Blackboard 클라이언트를 소유하고, 상태 기록 메서드를 제공한다.
    서브클래스는 transport(ZMQ, 시뮬레이션 등)만 구현하고,
    상태가 바뀔 때 부모의 _set_* 메서드를 호출하여 BB에 기록한다.

    BT 노드는 명령 전송에만 Robot을 사용하고, 상태는 Blackboard에서 읽는다.
    """

    def __init__(self) -> None:
        """Blackboard 클라이언트를 생성하고 모든 상태 키를 등록한다."""
        self._bb = py_trees.blackboard.Client(name=self.__class__.__name__)
        self._bb.register_key(BB_ENEMY_DETECTED, access=py_trees.common.Access.WRITE)
        self._bb.register_key(BB_POSITION, access=py_trees.common.Access.WRITE)
        self._bb.register_key(BB_MAZE_POSITION, access=py_trees.common.Access.WRITE)
        self._bb.register_key(BB_GOAL, access=py_trees.common.Access.WRITE)
        self._bb.register_key(BB_MAZE_SIZE, access=py_trees.common.Access.WRITE)
        self._bb.enemy_detected = False
        self._bb.position = Waypoint(0.0, 0.0)

    def _set_position(self, pos: Waypoint) -> None:
        """순찰 위치를 Blackboard에 기록한다.

        Args:
            pos: 기록할 위치 좌표.
        """
        self._bb.position = pos

    def _set_enemy_detected(self, detected: bool) -> None:
        """적 감지 여부를 Blackboard에 기록한다.

        Args:
            detected: 적 감지 여부.
        """
        self._bb.enemy_detected = detected

    def _set_maze_state(self, pos: MazeCell, goal: dict, maze_size: dict) -> None:
        """미로 상태를 Blackboard에 기록한다.

        Args:
            pos: 현재 격자 좌표.
            goal: 목표 격자 좌표 딕셔너리.
            maze_size: 미로 크기 딕셔너리.
        """
        self._bb.maze_position = pos
        self._bb.goal = goal
        self._bb.maze_size = maze_size

    @abstractmethod
    def send_move(self, target: Waypoint) -> None:
        """목표 좌표로 이동 명령을 전송한다.

        Args:
            target: 이동할 목표 좌표.
        """

    @abstractmethod
    def send_step(self, direction: str) -> None:
        """방향 기반 한 스텝 이동 명령을 전송한다.

        Args:
            direction: 이동 방향 ("north", "south", "east", "west").
        """

    @abstractmethod
    def send_stop(self) -> None:
        """이동 중단 명령을 전송한다."""

    @abstractmethod
    def send_alarm(self, action: str) -> None:
        """알람 명령을 전송한다.

        Args:
            action: 알람 동작 ("start", "stop").
        """

    def close(self) -> None:
        """로봇 연결을 종료한다. 필요한 구현체에서 오버라이드한다."""
