"""BasicRobot 구현체: ZMQ로 시뮬레이터와 통신하는 범용 로봇."""

from typing import Any

from src.core.network.zmq_bridge import ZmqBridge
from src.core.robot.robot import Robot, Waypoint


class BasicRobot(Robot):
    """ZMQ 기반 범용 로봇 구현체.

    ZmqBridge를 내부에서 생성하고 명령을 전송하거나 센서 데이터를 읽는다.
    시나리오에 무관하게 동일한 인터페이스로 동작한다.
    """

    def __init__(self) -> None:
        """로봇을 초기화하고 ZMQ 브리지를 생성한다."""
        self._bridge = ZmqBridge()

    def close(self) -> None:
        """ZMQ 브리지를 종료하고 자원을 해제한다."""
        self._bridge.close()

    def send_move(self, target: Waypoint) -> None:
        """목표 좌표로 이동 명령을 전송한다.

        Args:
            target: 이동할 목표 좌표.
        """
        self._bridge.send_command({"type": "move", "target": {"x": target.x, "y": target.y}})

    def send_step(self, direction: str) -> None:
        """방향 기반 한 스텝 이동 명령을 전송한다.

        Args:
            direction: 이동 방향 ("north", "south", "east", "west").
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

    def get_enemy_detected(self) -> bool:
        """적 감지 여부를 반환한다.

        Returns:
            적이 감지되면 True.
        """
        return self._bridge.get_state().get("enemy_detected", False)

    def get_walls(self) -> dict[str, bool]:
        """현재 위치의 인접 방향별 벽 정보를 반환한다.

        Returns:
            방향별 벽 존재 여부 딕셔너리.
        """
        return self._bridge.get_state().get(
            "walls", {"north": False, "south": False, "east": False, "west": False}
        )

    def get_sensor(self, name: str) -> Any:
        """이름으로 센서 값을 반환한다.

        Args:
            name: 센서 이름.

        Returns:
            해당 센서의 현재 값. 없으면 None.
        """
        return self._bridge.get_state().get(name)
