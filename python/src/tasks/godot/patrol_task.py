"""순찰 태스크 Godot 연동 구현체: 내부 ZMQ 토픽에서 상태를 읽는다."""

import json
import threading

import zmq

from core.network.zmq_topics import STATE_SUB_ADDR
from src.tasks.base.patrol_task import PatrolTaskBase, Waypoint


class GodotPatrolTask(PatrolTaskBase):
    """순찰 태스크의 Godot 연동 구현체.

    GodotBridge가 PUB으로 브로드캐스트하는 내부 ZMQ 상태 토픽을
    SUB 소켓으로 구독하여 Godot 에이전트의 상태를 읽는다.

    Attributes:
        _state: 최신 Godot 상태 딕셔너리.
    """

    def __init__(self) -> None:
        """태스크를 초기화하고 내부 ZMQ SUB 소켓에 연결한다."""
        ctx = zmq.Context.instance()
        self._sub = ctx.socket(zmq.SUB)
        self._sub.connect(STATE_SUB_ADDR)
        self._sub.setsockopt(zmq.SUBSCRIBE, b"")
        self._sub.setsockopt(zmq.RCVTIMEO, 0)  # 비블로킹

        self._state: dict = {}
        self._lock = threading.Lock()

    def _poll(self) -> None:
        """ZMQ 소켓을 비블로킹으로 폴링하여 최신 상태로 갱신한다."""
        try:
            while True:
                raw = self._sub.recv_string(zmq.NOBLOCK)
                with self._lock:
                    self._state = json.loads(raw)
        except zmq.Again:
            pass

    def is_enemy_detected(self) -> bool:
        """내부 ZMQ 상태에서 적 감지 여부를 읽는다.

        Returns:
            최신 상태의 enemy_detected 값.
        """
        self._poll()
        with self._lock:
            return self._state.get("enemy_detected", False)

    def move_to_waypoint(self) -> bool:
        """내부 ZMQ 상태에서 도착 여부를 읽는다.

        Returns:
            최신 상태의 arrived 값.
        """
        self._poll()
        with self._lock:
            return self._state.get("arrived", False)

    def current_position(self) -> Waypoint:
        """내부 ZMQ 상태에서 현재 위치를 읽는다.

        Returns:
            최신 상태의 position 값. 비어있으면 원점.
        """
        with self._lock:
            pos = self._state.get("position", {"x": 0.0, "y": 0.0})
        return Waypoint(x=pos["x"], y=pos["y"])
