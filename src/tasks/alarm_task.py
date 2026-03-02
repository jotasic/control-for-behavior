"""알람 태스크: 적 감지 시 알람을 울리는 로직을 관리한다."""


class AlarmTask:
    """알람 상태와 로직을 담당하는 태스크.

    BT의 TriggerAlarm 노드가 이 클래스에 위임하여 알람을 제어한다.

    Attributes:
        ring_duration: 알람이 울리는 틱 수.
    """

    def __init__(self, ring_duration: int = 3) -> None:
        """태스크를 초기화한다.

        Args:
            ring_duration: 알람이 울리는 총 틱 수.
        """
        self.ring_duration = ring_duration
        self._ticks_remaining = 0

    def start(self) -> None:
        """알람을 시작한다. 틱 카운터를 초기화한다."""
        self._ticks_remaining = self.ring_duration
        print(f"\n🚨 알람 시작 — {self.ring_duration}틱 동안 울립니다.")

    def tick(self) -> bool:
        """알람을 한 틱 진행한다.

        Returns:
            알람이 완료되면 True, 아직 울리는 중이면 False.
        """
        if self._ticks_remaining > 0:
            self._ticks_remaining -= 1
            print(f"🔔 알람 울리는 중... (남은 틱: {self._ticks_remaining})")
        return self._ticks_remaining == 0

    def is_active(self) -> bool:
        """알람이 현재 울리는 중인지 확인한다.

        Returns:
            알람이 활성화되어 있으면 True.
        """
        return self._ticks_remaining > 0
