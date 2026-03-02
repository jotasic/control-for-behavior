"""로봇 추상 기반 클래스: 명령 인터페이스와 센서 인터페이스를 정의한다.

로봇은 명령 수행 및 연결 관리 주체다.
Blackboard 관련 코드는 일절 포함하지 않는다.
시나리오 특화 코드도 포함하지 않는다.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class Waypoint:
    """순찰 좌표.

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

    명령 인터페이스(이동, 알람)와 센서 인터페이스(적 감지, 벽 감지)를 정의한다.
    구현체는 transport(ZMQ 등) 연결 관리와 실제 명령 전송만 담당한다.

    BT 노드는 Robot을 통해 명령을 전송하고 센서 값을 읽는다.
    BB 기록은 SensorPublisher BT 노드가 담당한다.
    """

    def open(self) -> None:
        """연결을 연다. 필요한 구현체에서 오버라이드한다."""

    def close(self) -> None:
        """연결을 종료한다. 필요한 구현체에서 오버라이드한다."""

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

    @abstractmethod
    def get_enemy_detected(self) -> bool:
        """적 감지 여부를 반환한다.

        Returns:
            적이 감지되면 True.
        """

    @abstractmethod
    def get_walls(self) -> dict[str, bool]:
        """현재 위치의 인접 방향별 벽 정보를 반환한다.

        Returns:
            방향별 벽 존재 여부 딕셔너리.
            예: {"north": True, "south": False, "east": False, "west": True}
        """

    @abstractmethod
    def get_sensor(self, name: str) -> Any:
        """이름으로 센서 값을 반환한다.

        Args:
            name: 센서 이름 (예: "position", "goal", "maze_size", "goal_reached").

        Returns:
            해당 센서의 현재 값. 없으면 None.
        """
