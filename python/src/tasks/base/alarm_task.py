"""알람 태스크 추상 기반 클래스."""

from abc import ABC, abstractmethod


class AlarmTaskBase(ABC):
    """알람 태스크 인터페이스.

    BT 노드는 이 인터페이스에만 의존한다.
    시뮬레이션/Unity 구현체를 자유롭게 교체할 수 있다.
    """

    @abstractmethod
    def start(self) -> None:
        """알람을 시작한다."""

    @abstractmethod
    def is_active(self) -> bool:
        """알람이 현재 울리는 중인지 확인한다.

        Returns:
            알람이 활성화되어 있으면 True.
        """

    @abstractmethod
    def stop(self) -> None:
        """알람을 강제로 종료한다."""
