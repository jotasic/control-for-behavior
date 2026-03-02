"""알람 태스크 시뮬레이션 구현체: 시간 기반으로 알람 상태를 관리한다."""

import time

from src.tasks.base.alarm_task import AlarmTaskBase


class SimAlarmTask(AlarmTaskBase):
    """알람 태스크의 시뮬레이션 구현체.

    Unity 없이 time.time() 기반으로 알람 지속 시간을 관리한다.

    Attributes:
        ring_duration_sec: 알람이 울리는 시간 (초).
    """

    def __init__(self, ring_duration_sec: float = 3.0) -> None:
        """태스크를 초기화한다.

        Args:
            ring_duration_sec: 알람이 울리는 시간 (초).
        """
        self.ring_duration_sec = ring_duration_sec
        self._end_time: float = 0.0

    def start(self) -> None:
        """알람을 시작한다. 현재 시각 기준으로 종료 시각을 설정한다."""
        self._end_time = time.time() + self.ring_duration_sec
        print(f"\n🚨 알람 시작 — {self.ring_duration_sec}초 동안 울립니다.")

    def is_active(self) -> bool:
        """알람이 현재 울리는 중인지 확인한다.

        Returns:
            종료 시각 이전이면 True, 종료되었으면 False.
        """
        return time.time() < self._end_time

    def stop(self) -> None:
        """알람을 강제로 종료한다."""
        self._end_time = 0.0
        print("\n🔕 알람 강제 종료.")
