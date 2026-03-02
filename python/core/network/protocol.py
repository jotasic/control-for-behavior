"""ZeroMQ 통신 메시지 프로토콜 정의.

Unity ↔ Python 간 주고받는 JSON 메시지 스키마를 정의한다.

Unity → Python (상태 토픽):
    {"type": "state", "position": {"x": 0.0, "y": 0.0}, "enemy_detected": false, "arrived": false}

Python → Unity (명령 토픽):
    {"type": "cmd_move",  "target": {"x": 3.0, "y": 0.0}}
    {"type": "cmd_alarm", "action": "start"}
    {"type": "cmd_alarm", "action": "stop"}
"""

from dataclasses import dataclass


# ── Unity → Python ──────────────────────────────────────────

@dataclass
class Position:
    """에이전트 위치 데이터.

    Attributes:
        x: X축 위치.
        y: Y축 위치.
    """

    x: float
    y: float

    @staticmethod
    def from_dict(d: dict) -> "Position":
        """딕셔너리에서 Position을 생성한다.

        Args:
            d: x, y 키를 포함한 딕셔너리.

        Returns:
            Position 인스턴스.
        """
        return Position(x=d.get("x", 0.0), y=d.get("y", 0.0))


@dataclass
class StateMessage:
    """Unity에서 Python으로 전송하는 상태 메시지.

    Attributes:
        position: 에이전트 현재 위치.
        enemy_detected: 적 감지 여부.
        arrived: 현재 웨이포인트 도착 여부.
    """

    position: Position
    enemy_detected: bool
    arrived: bool

    @staticmethod
    def from_dict(d: dict) -> "StateMessage":
        """딕셔너리에서 StateMessage를 생성한다.

        Args:
            d: 상태 메시지 딕셔너리.

        Returns:
            StateMessage 인스턴스.
        """
        return StateMessage(
            position=Position.from_dict(d.get("position", {})),
            enemy_detected=d.get("enemy_detected", False),
            arrived=d.get("arrived", False),
        )


# ── Python → Unity ──────────────────────────────────────────

def cmd_move(target_x: float, target_y: float) -> dict:
    """이동 명령 메시지를 생성한다.

    Args:
        target_x: 목표 X 위치.
        target_y: 목표 Y 위치.

    Returns:
        이동 명령 딕셔너리.
    """
    return {"type": "cmd_move", "target": {"x": target_x, "y": target_y}}


def cmd_alarm(action: str) -> dict:
    """알람 명령 메시지를 생성한다.

    Args:
        action: "start" 또는 "stop".

    Returns:
        알람 명령 딕셔너리.
    """
    return {"type": "cmd_alarm", "action": action}
