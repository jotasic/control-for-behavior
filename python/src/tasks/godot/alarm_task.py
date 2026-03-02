"""알람 태스크 Godot 연동 구현체: 내부 ZMQ 토픽으로 알람 명령을 송신한다."""

import json
import time

import zmq

from core.network.zmq_topics import CMD_PUSH_ADDR
from src.tasks.base.alarm_task import AlarmTaskBase


class GodotAlarmTask(AlarmTaskBase):
    """알람 태스크의 Godot 연동 구현체.

    start() 시 내부 ZMQ PUB으로 알람 트리거 명령을 송신한다.
    GodotBridge가 이를 수신하여 Godot TCP로 전달한다.
    is_active()는 로컬 시간 기반으로 판단한다.

    Attributes:
        ring_duration_sec: 알람이 울리는 시간 (초).
    """

    def __init__(self, ring_duration_sec: float = 3.0) -> None:
        """태스크를 초기화하고 내부 ZMQ PUB 소켓에 연결한다.

        Args:
            ring_duration_sec: 알람이 울리는 시간 (초).
        """
        self.ring_duration_sec = ring_duration_sec
        self._end_time: float = 0.0

        ctx = zmq.Context.instance()
        self._pub = ctx.socket(zmq.PUSH)
        self._pub.connect(CMD_PUSH_ADDR)

    def _send(self, message: dict) -> None:
        """내부 ZMQ PUB으로 명령을 송신한다.

        Args:
            message: 송신할 명령 딕셔너리.
        """
        self._pub.send_string(json.dumps(message))

    def start(self) -> None:
        """알람을 시작하고 내부 ZMQ로 트리거 명령을 송신한다."""
        self._end_time = time.time() + self.ring_duration_sec
        self._send({"type": "cmd_alarm", "action": "start"})

    def is_active(self) -> bool:
        """알람이 현재 울리는 중인지 확인한다.

        Returns:
            종료 시각 이전이면 True.
        """
        return time.time() < self._end_time

    def stop(self) -> None:
        """알람을 강제 종료하고 내부 ZMQ로 중단 명령을 송신한다."""
        self._end_time = 0.0
        self._send({"type": "cmd_alarm", "action": "stop"})
