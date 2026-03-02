"""Godot TCP ↔ 내부 ZMQ 브리지.

Godot와의 TCP 통신을 Python 내부 ZMQ 토픽으로 변환한다.
이 브리지가 ZMQ 허브(bind) 역할을 하며, BT Task들이 connect한다.

흐름:
    Godot TCP → (상태 수신) → ZMQ PUB :5557 → BT Task SUB
    BT Task PUB :5558 → ZMQ SUB → (명령 송신) → Godot TCP
"""

import threading

import zmq

from core.network.protocol import cmd_alarm, cmd_move
from core.network.tcp_client import TcpClient
from core.network.zmq_topics import CMD_SUB_ADDR, STATE_PUB_ADDR


class GodotBridge:
    """Godot TCP ↔ 내부 ZMQ 브리지.

    백그라운드 스레드에서 실행되며:
    - Godot에서 수신한 상태를 내부 ZMQ PUB으로 브로드캐스트
    - 내부 ZMQ SUB에서 수신한 명령을 Godot TCP로 전달

    Attributes:
        tcp: Godot TCP 클라이언트.
    """

    def __init__(self, host: str = "localhost", port: int = 6000) -> None:
        """브리지를 초기화한다.

        Args:
            host: Godot 서버 호스트.
            port: Godot 서버 포트.
        """
        self._context = zmq.Context()

        # 상태 브로드캐스트용 PUB 소켓 (BT Task들이 subscribe)
        self._state_pub = self._context.socket(zmq.PUB)
        self._state_pub.bind(STATE_PUB_ADDR)

        # 명령 수집용 SUB 소켓 (BT Task들이 publish)
        self._cmd_sub = self._context.socket(zmq.SUB)
        self._cmd_sub.bind(CMD_SUB_ADDR)
        self._cmd_sub.setsockopt(zmq.SUBSCRIBE, b"")

        self.tcp = TcpClient(
            host=host,
            port=port,
            on_state_received=self._on_state,
        )
        self._running = False

    def start(self) -> None:
        """TCP 연결 및 명령 포워딩 스레드를 시작한다."""
        self.tcp.connect()
        self._running = True
        thread = threading.Thread(target=self._cmd_forward_loop, daemon=True)
        thread.start()
        print("[GodotBridge] 시작 완료")

    def stop(self) -> None:
        """브리지를 종료한다."""
        self._running = False
        self.tcp.stop()
        self._state_pub.close()
        self._cmd_sub.close()
        self._context.term()

    def _on_state(self, state: dict) -> None:
        """Godot TCP에서 상태를 수신하면 내부 ZMQ PUB으로 브로드캐스트한다.

        Args:
            state: Godot에서 수신한 상태 딕셔너리.
        """
        import json
        self._state_pub.send_string(json.dumps(state))

    def _cmd_forward_loop(self) -> None:
        """내부 ZMQ SUB에서 명령을 수신하여 Godot TCP로 전달하는 루프."""
        self._cmd_sub.setsockopt(zmq.RCVTIMEO, 100)
        while self._running:
            try:
                import json
                raw = self._cmd_sub.recv_string()
                msg = json.loads(raw)
                self.tcp.send(msg)
            except zmq.Again:
                continue
            except zmq.ZMQError:
                break
