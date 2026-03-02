"""ZMQ 로봇 구현체: ZMQ로 시뮬레이터와 통신하고 상태를 Blackboard에 기록한다."""

from src.core.network.zmq_bridge import ZmqBridge
from src.core.robot.robot import MazeCell, Robot, Waypoint


class ZmqRobot(Robot):
    """ZMQ 기반 로봇 구현체.

    ZmqBridge를 내부에서 생성하고 상태 수신 시 부모 클래스의 _set_* 메서드로
    Blackboard에 기록한다. BT 노드는 Blackboard를 통해 상태를 읽는다.
    """

    def __init__(self) -> None:
        """로봇을 초기화하고 ZMQ 브리지를 생성한다."""
        super().__init__()
        self._bridge = ZmqBridge(on_state=self._on_state)

    def _on_state(self, state: dict) -> None:
        """시뮬레이터 상태를 수신하면 Blackboard에 기록한다.

        ZMQ 백그라운드 스레드에서 호출된다.
        순찰 포맷(x/y)과 미로 포맷(col/row)을 모두 처리한다.

        Args:
            state: 시뮬레이터로부터 수신한 상태 딕셔너리.
        """
        pos = state.get("position", {})
        self._set_enemy_detected(state.get("enemy_detected", False))

        if "x" in pos:
            self._set_position(Waypoint(x=pos.get("x", 0.0), y=pos.get("y", 0.0)))
        elif "col" in pos:
            self._set_maze_state(
                pos=MazeCell(col=pos["col"], row=pos["row"]),
                goal=state.get("goal", {}),
                maze_size=state.get("maze_size", {}),
            )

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
