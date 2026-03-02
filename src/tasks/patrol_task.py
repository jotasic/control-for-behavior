"""순찰 태스크: 순찰 시나리오의 실제 상태와 로직을 관리한다."""

from dataclasses import dataclass, field


@dataclass
class Waypoint:
    """웨이포인트 좌표.

    Attributes:
        x: X축 위치.
        y: Y축 위치.
    """

    x: float
    y: float


@dataclass
class PatrolTask:
    """순찰 시나리오의 상태와 로직을 담당하는 태스크.

    BT 노드는 이 클래스의 메서드를 호출하여 실제 동작을 위임한다.

    Attributes:
        waypoints: 순찰할 웨이포인트 목록.
        detection_range: 적 감지 범위.
        enemy_detected: 현재 적 감지 여부 (외부에서 주입).
        _current_index: 현재 목표 웨이포인트 인덱스.
        _position: 현재 에이전트 위치.
        _move_speed: 틱당 이동 거리.
    """

    waypoints: list[Waypoint] = field(default_factory=list)
    detection_range: float = 5.0
    enemy_detected: bool = False
    _current_index: int = field(default=0, init=False, repr=False)
    _position: Waypoint = field(default_factory=lambda: Waypoint(0.0, 0.0), init=False, repr=False)
    _move_speed: float = field(default=1.0, init=False, repr=False)

    def is_enemy_detected(self) -> bool:
        """적이 감지 범위 안에 있는지 확인한다.

        Returns:
            적이 감지되면 True, 아니면 False.
        """
        return self.enemy_detected

    def move_to_waypoint(self) -> bool:
        """현재 목표 웨이포인트를 향해 한 틱 이동한다.

        웨이포인트에 도착하면 다음 웨이포인트로 인덱스를 전진시킨다.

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
            # 웨이포인트 도착
            self._position = Waypoint(target.x, target.y)
            self._current_index = (self._current_index + 1) % len(self.waypoints)
            return True

        # 목표 방향으로 한 스텝 이동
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
