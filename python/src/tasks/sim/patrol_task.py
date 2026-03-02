"""순찰 태스크 시뮬레이션 구현체: 내부 좌표 계산으로 이동을 시뮬레이션한다."""

from src.tasks.base.patrol_task import PatrolTaskBase, Waypoint


class SimPatrolTask(PatrolTaskBase):
    """순찰 태스크의 시뮬레이션 구현체.

    Unity 없이 내부적으로 위치를 계산하여 동작을 시뮬레이션한다.

    Attributes:
        waypoints: 순찰할 웨이포인트 목록.
        detection_range: 적 감지 범위.
        enemy_detected: 현재 적 감지 여부 (외부에서 주입).
    """

    def __init__(
        self,
        waypoints: list[Waypoint] | None = None,
        detection_range: float = 5.0,
        enemy_detected: bool = False,
    ) -> None:
        """태스크를 초기화한다.

        Args:
            waypoints: 순찰할 웨이포인트 목록.
            detection_range: 적 감지 범위.
            enemy_detected: 초기 적 감지 여부.
        """
        self.waypoints = waypoints or []
        self.detection_range = detection_range
        self.enemy_detected = enemy_detected

        self._current_index = 0
        self._position = Waypoint(0.0, 0.0)
        self._move_speed = 1.0

    def is_enemy_detected(self) -> bool:
        """적 감지 여부를 반환한다.

        Returns:
            enemy_detected 플래그 값.
        """
        return self.enemy_detected

    def move_to_waypoint(self) -> bool:
        """현재 목표 웨이포인트를 향해 한 스텝 이동한다.

        Returns:
            목표 웨이포인트에 도착하면 True, 이동 중이면 False.
        """
        if not self.waypoints:
            return True

        target = self.waypoints[self._current_index]
        dx = target.x - self._position.x
        dy = target.y - self._position.y
        distance = (dx**2 + dy**2) ** 0.5

        if distance <= self._move_speed:
            self._position = Waypoint(target.x, target.y)
            self._current_index = (self._current_index + 1) % len(self.waypoints)
            return True

        ratio = self._move_speed / distance
        self._position = Waypoint(
            self._position.x + dx * ratio,
            self._position.y + dy * ratio,
        )
        return False

    def current_position(self) -> Waypoint:
        """현재 에이전트 위치를 반환한다.

        Returns:
            현재 위치의 Waypoint.
        """
        return self._position
