"""순찰 태스크 추상 기반 클래스."""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class Waypoint:
    """웨이포인트 좌표.

    Attributes:
        x: X축 위치.
        y: Y축 위치.
    """

    x: float
    y: float


class PatrolTaskBase(ABC):
    """순찰 태스크 인터페이스.

    BT 노드는 이 인터페이스에만 의존한다.
    시뮬레이션/Unity 구현체를 자유롭게 교체할 수 있다.
    """

    @abstractmethod
    def is_enemy_detected(self) -> bool:
        """적 감지 여부를 반환한다.

        Returns:
            적이 감지되면 True, 아니면 False.
        """

    @abstractmethod
    def move_to_waypoint(self) -> bool:
        """웨이포인트를 향해 한 스텝 이동한다.

        Returns:
            목표 웨이포인트에 도착하면 True, 이동 중이면 False.
        """

    @abstractmethod
    def current_position(self) -> Waypoint:
        """현재 에이전트 위치를 반환한다.

        Returns:
            현재 위치의 Waypoint.
        """
