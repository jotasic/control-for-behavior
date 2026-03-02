"""ZMQ 로봇 구현체: ZMQ로 시뮬레이터와 통신하고 상태를 Blackboard에 기록한다."""

import py_trees

from src.core.network.zmq_bridge import ZmqBridge
from src.core.robot.robot import (
    BB_ENEMY_DETECTED,
    BB_GOAL,
    BB_MAZE_POSITION,
    BB_MAZE_SIZE,
    BB_POSITION,
    MazeCell,
    Robot,
    Waypoint,
)


class ZmqRobot(Robot):
    """ZMQ 기반 로봇 구현체.

    ZmqBridge를 내부에서 생성하고 상태 수신 시 Blackboard에 직접 기록한다.
    BT 노드는 Blackboard를 통해 상태를 읽는다.
    """

    def __init__(self) -> None:
        """로봇을 초기화하고 ZMQ 브리지와 Blackboard 클라이언트를 설정한다."""
        self._bb = py_trees.blackboard.Client(name="ZmqRobot")
        self._bb.register_key(BB_ENEMY_DETECTED, access=py_trees.common.Access.WRITE)
        self._bb.register_key(BB_POSITION, access=py_trees.common.Access.WRITE)
        self._bb.register_key(BB_MAZE_POSITION, access=py_trees.common.Access.WRITE)
        self._bb.register_key(BB_GOAL, access=py_trees.common.Access.WRITE)
        self._bb.register_key(BB_MAZE_SIZE, access=py_trees.common.Access.WRITE)
        self._bb.enemy_detected = False
        self._bb.position = Waypoint(0.0, 0.0)

        # 브리지는 내부 구현 디테일, 상태 수신 즉시 BB에 기록
        self._bridge = ZmqBridge(on_state=self._on_state)

    def _on_state(self, state: dict) -> None:
        """시뮬레이터 상태를 수신하면 Blackboard에 기록한다.

        ZMQ 백그라운드 스레드에서 호출된다.
        순찰 포맷(x/y)과 미로 포맷(col/row)을 모두 처리한다.

        Args:
            state: 시뮬레이터로부터 수신한 상태 딕셔너리.
        """
        pos = state.get("position", {})
        self._bb.enemy_detected = state.get("enemy_detected", False)

        if "x" in pos:
            # 순찰 시뮬레이터 포맷: 연속 좌표 (x, y)
            self._bb.position = Waypoint(x=pos.get("x", 0.0), y=pos.get("y", 0.0))
        elif "col" in pos:
            # 미로 시뮬레이터 포맷: 격자 좌표 (col, row)
            self._bb.maze_position = MazeCell(col=pos["col"], row=pos["row"])
            if "goal" in state:
                self._bb.goal = state["goal"]
            if "maze_size" in state:
                self._bb.maze_size = state["maze_size"]

    def send_move(self, target: Waypoint) -> None:
        """목표 좌표로 이동 명령을 전송한다.

        Args:
            target: 이동할 목표 좌표.
        """
        self._bridge.send_command({"type": "move", "target": {"x": target.x, "y": target.y}})

    def send_step(self, direction: str) -> None:
        """방향 기반 한 스텝 이동 명령을 전송한다.

        Args:
            direction: 이동 방향.
        """
        self._bridge.send_command({"type": "step", "direction": direction})

    def send_stop(self) -> None:
        """이동 중단 명령을 전송한다."""
        self._bridge.send_command({"type": "stop"})

    def send_alarm(self, action: str) -> None:
        """알람 명령을 전송한다.

        Args:
            action: 알람 동작 ("start", "stop").
        """
        self._bridge.send_command({"type": "alarm", "action": action})

    def close(self) -> None:
        """ZMQ 브리지를 종료하고 자원을 해제한다."""
        self._bridge.close()
