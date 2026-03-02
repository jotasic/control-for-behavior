"""순찰 태스크 Godot 연동 구현체: 내부 ZMQ 토픽으로 상태를 읽고 이동 명령을 송신한다."""

import json
import threading

import zmq

from core.network.zmq_topics import CMD_PUSH_ADDR, STATE_SUB_ADDR
from src.tasks.base.patrol_task import PatrolTaskBase, Waypoint


class GodotPatrolTask(PatrolTaskBase):
    """순찰 태스크의 Godot 연동 구현체.

    웨이포인트를 내부적으로 관리하고, move_to_waypoint() 호출 시
    현재 목표 웨이포인트를 cmd_move 명령으로 Godot에 송신한다.
    Godot가 arrived: true를 보내면 다음 웨이포인트로 전진한다.

    흐름:
        move_to_waypoint()
            → ZMQ PUB cmd_move (목표 웨이포인트)
            → GodotBridge → Godot TCP
            → Godot 에이전트 이동
            → Godot TCP → GodotBridge → ZMQ PUB state
            → GodotPatrolTask SUB (arrived 확인)

    Attributes:
        waypoints: 순찰할 웨이포인트 목록.
    """

    def __init__(self, waypoints: list[Waypoint] | None = None) -> None:
        """태스크를 초기화하고 내부 ZMQ 소켓에 연결한다.

        Args:
            waypoints: 순찰할 웨이포인트 목록. None이면 기본 4개 웨이포인트 사용.
        """
        self.waypoints = waypoints or [
            Waypoint(5.0, 0.0),
            Waypoint(5.0, 5.0),
            Waypoint(0.0, 5.0),
            Waypoint(0.0, 0.0),
        ]
        self._current_index = 0

        ctx = zmq.Context.instance()

        # 상태 수신용 SUB (GodotBridge PUB에 연결)
        self._sub = ctx.socket(zmq.SUB)
        self._sub.connect(STATE_SUB_ADDR)
        self._sub.setsockopt(zmq.SUBSCRIBE, b"")

        # 명령 송신용 PUSH (GodotBridge PULL에 연결)
        self._pub = ctx.socket(zmq.PUSH)
        self._pub.connect(CMD_PUSH_ADDR)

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

    def _send_move_command(self) -> None:
        """현재 목표 웨이포인트로의 이동 명령을 ZMQ로 송신한다."""
        target = self.waypoints[self._current_index]
        cmd = {
            "type": "cmd_move",
            "target": {"x": target.x, "y": target.y},
        }
        self._pub.send_string(json.dumps(cmd))

    def is_enemy_detected(self) -> bool:
        """내부 ZMQ 상태에서 적 감지 여부를 읽는다.

        Returns:
            최신 상태의 enemy_detected 값.
        """
        self._poll()
        with self._lock:
            return self._state.get("enemy_detected", False)

    def move_to_waypoint(self) -> bool:
        """현재 목표 웨이포인트로 cmd_move를 송신하고 도착 여부를 반환한다.

        매 틱 호출되므로, Godot가 아직 이동 중이면 같은 목표를 반복 송신한다.
        Godot가 arrived: true를 보내면 다음 웨이포인트로 전진하고 True를 반환한다.

        순서:
            1. 상태 폴링
            2. 도착 확인 → 도착 시 인덱스 전진 + 로컬 상태 초기화
            3. (전진된) 현재 목표로 cmd_move 송신
            4. 도착 여부 반환

        Returns:
            도착하면 True, 이동 중이면 False.
        """
        self._poll()

        with self._lock:
            arrived = self._state.get("arrived", False)

        if arrived:
            self._current_index = (self._current_index + 1) % len(self.waypoints)
            # 로컬 상태 초기화: 다음 틱에 stale arrived=true를 읽지 않도록 방지
            with self._lock:
                self._state["arrived"] = False

        # 인덱스 전진 후 새 목표로 cmd_move 송신
        self._send_move_command()
        return arrived

    def current_position(self) -> Waypoint:
        """내부 ZMQ 상태에서 현재 위치를 읽는다.

        Returns:
            최신 상태의 position 값. 비어있으면 원점.
        """
        with self._lock:
            pos = self._state.get("position", {"x": 0.0, "y": 0.0})
        return Waypoint(x=pos["x"], y=pos["y"])
