"""로봇 추상 기반 클래스 및 공유 Blackboard 키 정의."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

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
    """로봇 인터페이스.

    상태(position, enemy_detected)는 구현체가 Blackboard에 직접 기록한다.
    BT 노드는 명령 전송에만 Robot을 사용하고, 상태는 Blackboard에서 읽는다.
    """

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
