"""순찰 태스크 Unity 연동 구현체: ZeroMQ를 통해 Unity와 통신한다."""

from src.tasks.base.patrol_task import PatrolTaskBase, Waypoint


class UnityPatrolTask(PatrolTaskBase):
    """순찰 태스크의 Unity 연동 구현체.

    ZeroMQ SUB 소켓으로 Unity에서 수신한 상태 버퍼를 읽는다.
    ZeroMQ PUB 소켓으로 Unity에 이동 명령을 송신한다.

    Attributes:
        _state_buffer: ZMQ 수신 스레드가 갱신하는 최신 상태 딕셔너리.
    """

    def __init__(self, state_buffer: dict) -> None:
        """태스크를 초기화한다.

        Args:
            state_buffer: ZMQ 클라이언트가 공유하는 최신 상태 버퍼.
        """
        self._state_buffer = state_buffer

    def is_enemy_detected(self) -> bool:
        """Unity 상태 버퍼에서 적 감지 여부를 읽는다.

        Returns:
            버퍼의 enemy_detected 값. 버퍼가 비어있으면 False.
        """
        return self._state_buffer.get("enemy_detected", False)

    def move_to_waypoint(self) -> bool:
        """Unity 상태 버퍼에서 도착 여부를 읽는다.

        실제 이동 명령은 ZMQ 클라이언트가 별도로 송신한다.

        Returns:
            버퍼의 arrived 값. 버퍼가 비어있으면 False.
        """
        return self._state_buffer.get("arrived", False)

    def current_position(self) -> Waypoint:
        """Unity 상태 버퍼에서 현재 위치를 읽는다.

        Returns:
            버퍼의 position 값. 버퍼가 비어있으면 원점.
        """
        pos = self._state_buffer.get("position", {"x": 0.0, "y": 0.0})
        return Waypoint(x=pos["x"], y=pos["y"])
