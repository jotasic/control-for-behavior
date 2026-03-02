"""시뮬레이션 로봇 구현체: 좌표를 직접 계산하고 상태를 Blackboard에 기록한다."""

import py_trees

from src.core.robot.robot import BB_ENEMY_DETECTED, BB_POSITION, Robot, Waypoint


class SimRobot(Robot):
    """in-process 시뮬레이션 로봇 구현체.

    명령을 받으면 즉시 좌표를 계산하고 Blackboard에 상태를 기록한다.

    Attributes:
        enemy_detected: 적 감지 여부. 설정 시 Blackboard에도 자동 반영된다.
    """

    def __init__(self, move_speed: float = 1.0) -> None:
        """로봇을 초기화하고 Blackboard 클라이언트를 설정한다.

        Args:
            move_speed: 한 스텝당 이동 거리.
        """
        self._position = Waypoint(0.0, 0.0)
        self._move_speed = move_speed
        self._enemy_detected = False

        self._bb = py_trees.blackboard.Client(name="SimRobot")
        self._bb.register_key(BB_ENEMY_DETECTED, access=py_trees.common.Access.WRITE)
        self._bb.register_key(BB_POSITION, access=py_trees.common.Access.WRITE)
        self._bb.enemy_detected = False
        self._bb.position = self._position

    @property
    def enemy_detected(self) -> bool:
        """적 감지 여부를 반환한다."""
        return self._enemy_detected

    @enemy_detected.setter
    def enemy_detected(self, value: bool) -> None:
        """적 감지 여부를 설정하고 Blackboard에 즉시 반영한다.

        Args:
            value: 설정할 적 감지 여부.
        """
        self._enemy_detected = value
        self._bb.enemy_detected = value

    def send_move(self, target: Waypoint) -> None:
        """목표 방향으로 한 스텝 이동하고 Blackboard에 위치를 기록한다.

        Args:
            target: 이동할 목표 좌표.
        """
        dx = target.x - self._position.x
        dy = target.y - self._position.y
        distance = (dx**2 + dy**2) ** 0.5

        if distance <= self._move_speed:
            self._position = Waypoint(target.x, target.y)
        else:
            ratio = self._move_speed / distance
            self._position = Waypoint(
                self._position.x + dx * ratio,
                self._position.y + dy * ratio,
            )
        self._bb.position = self._position

    def send_step(self, direction: str) -> None:
        """순수 시뮬레이션에서는 step 명령을 지원하지 않는다. (no-op)

        Args:
            direction: 이동 방향 (사용되지 않음).
        """

    def send_stop(self) -> None:
        """순수 시뮬레이션에서는 stop이 필요 없다. (no-op)"""

    def send_alarm(self, action: str) -> None:
        """알람을 콘솔에 출력한다.

        Args:
            action: 알람 동작 ("start", "stop").
        """
        print(f"\n[SimRobot] 알람 {action}")
