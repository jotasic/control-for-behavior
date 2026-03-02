"""ZeroMQ 클라이언트: Unity PUB/SUB 소켓에 연결하여 상태를 수신하고 명령을 송신한다.

Unity가 서버(bind)이고 Python이 클라이언트(connect)이다.

소켓 구성:
    SUB socket → Unity PUB (포트 5555): Unity에서 push하는 상태 수신
    PUB socket → Unity SUB (포트 5556): Unity에 명령 송신
"""

import json
import threading

import zmq

from core.network.protocol import StateMessage

# Unity가 bind하는 기본 주소
DEFAULT_STATE_ADDR = "tcp://localhost:5555"  # Unity PUB → Python SUB
DEFAULT_CMD_ADDR = "tcp://localhost:5556"  # Python PUB → Unity SUB


class ZmqClient:
    """ZeroMQ pub/sub 클라이언트.

    별도 스레드에서 Unity 상태를 수신하여 state_buffer를 갱신한다.
    메인 스레드(BT 틱 루프)는 state_buffer를 읽어 Blackboard에 반영한다.

    Attributes:
        state_buffer: 최신 Unity 상태를 담는 공유 딕셔너리.
    """

    def __init__(
        self,
        state_addr: str = DEFAULT_STATE_ADDR,
        cmd_addr: str = DEFAULT_CMD_ADDR,
    ) -> None:
        """클라이언트를 초기화한다.

        Args:
            state_addr: Unity PUB 소켓 주소 (상태 수신).
            cmd_addr: Unity SUB 소켓 주소 (명령 송신).
        """
        self._context = zmq.Context()
        self.state_buffer: dict = {}
        self._lock = threading.Lock()
        self._running = False

        # 상태 수신용 SUB 소켓
        self._sub = self._context.socket(zmq.SUB)
        self._sub.connect(state_addr)
        self._sub.setsockopt(zmq.SUBSCRIBE, b"")  # 모든 메시지 수신

        # 명령 송신용 PUB 소켓
        self._pub = self._context.socket(zmq.PUB)
        self._pub.connect(cmd_addr)

    def start(self) -> None:
        """백그라운드 수신 스레드를 시작한다."""
        self._running = True
        self._thread = threading.Thread(target=self._receive_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """수신 스레드를 중단하고 소켓을 닫는다."""
        self._running = False
        self._sub.close()
        self._pub.close()
        self._context.term()

    def publish(self, message: dict) -> None:
        """Unity에 명령 메시지를 송신한다.

        Args:
            message: 송신할 명령 딕셔너리.
        """
        self._pub.send_string(json.dumps(message))

    def get_state(self) -> dict:
        """최신 상태 버퍼의 복사본을 반환한다.

        Returns:
            현재 state_buffer 딕셔너리.
        """
        with self._lock:
            return dict(self.state_buffer)

    def _receive_loop(self) -> None:
        """백그라운드에서 Unity 상태 메시지를 수신하여 버퍼를 갱신한다."""
        self._sub.setsockopt(zmq.RCVTIMEO, 100)  # 100ms 타임아웃으로 종료 감지

        while self._running:
            try:
                raw = self._sub.recv_string()
                data = json.loads(raw)
                if data.get("type") == "state":
                    msg = StateMessage.from_dict(data)
                    with self._lock:
                        self.state_buffer = {
                            "position": {"x": msg.position.x, "y": msg.position.y},
                            "enemy_detected": msg.enemy_detected,
                            "arrived": msg.arrived,
                        }
            except zmq.Again:
                # 타임아웃: 루프 계속
                continue
            except zmq.ZMQError:
                break
