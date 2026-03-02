"""알람 태스크 Unity 연동 구현체: ZeroMQ를 통해 Unity에 알람 명령을 송신한다."""

import time

from src.tasks.base.alarm_task import AlarmTaskBase


class UnityAlarmTask(AlarmTaskBase):
    """알람 태스크의 Unity 연동 구현체.

    start() 시 ZMQ PUB으로 Unity에 알람 트리거 명령을 송신한다.
    is_active()는 로컬 시간 기반으로 판단한다 (Unity 응답 불필요).

    Attributes:
        ring_duration_sec: 알람이 울리는 시간 (초).
        _pub_callback: ZMQ 메시지 송신 콜백 (zmq_client에서 주입).
    """

    def __init__(self, ring_duration_sec: float = 3.0, pub_callback=None) -> None:
        """태스크를 초기화한다.

        Args:
            ring_duration_sec: 알람이 울리는 시간 (초).
            pub_callback: ZMQ PUB 송신 함수. 시그니처: (dict) -> None.
        """
        self.ring_duration_sec = ring_duration_sec
        self._pub_callback = pub_callback
        self._end_time: float = 0.0

    def start(self) -> None:
        """알람을 시작하고 Unity에 트리거 명령을 송신한다."""
        self._end_time = time.time() + self.ring_duration_sec
        if self._pub_callback:
            self._pub_callback({"type": "alarm", "action": "start"})

    def is_active(self) -> bool:
        """알람이 현재 울리는 중인지 확인한다.

        Returns:
            종료 시각 이전이면 True, 종료되었으면 False.
        """
        return time.time() < self._end_time

    def stop(self) -> None:
        """알람을 강제 종료하고 Unity에 중단 명령을 송신한다."""
        self._end_time = 0.0
        if self._pub_callback:
            self._pub_callback({"type": "alarm", "action": "stop"})
