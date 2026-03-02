"""ZMQ 브리지: BT 프로세스 ↔ 시뮬레이터 프로세스 간 통신을 담당한다.

명령은 PUSH(BT) → PULL(시뮬레이터), 상태는 PUB(시뮬레이터) → SUB(BT)로 전달한다.
"""

import json
import threading
from collections.abc import Callable

import zmq

CMD_PORT: int = 5555
STATE_PORT: int = 5556


class ZmqBridge:
    """ZMQ 기반 시뮬레이터 브리지.

    BT 프로세스에서 사용하는 클라이언트 측 브리지.
    - PUSH 소켓으로 시뮬레이터에 명령을 전송한다.
    - SUB 소켓으로 시뮬레이터 상태를 수신한다 (백그라운드 스레드).
    - 상태 수신 시 on_state 콜백을 호출한다.

    Attributes:
        CMD_ADDR: 명령 전송 주소.
        STATE_ADDR: 상태 수신 주소.
    """

    CMD_ADDR: str = f"tcp://localhost:{CMD_PORT}"
    STATE_ADDR: str = f"tcp://localhost:{STATE_PORT}"

    def __init__(self, on_state: Callable[[dict], None] | None = None) -> None:
        """브리지를 초기화하고 백그라운드 상태 수신 스레드를 시작한다.

        Args:
            on_state: 새 상태 수신 시 호출할 콜백. 상태 딕셔너리를 인자로 받는다.
        """
        self._on_state = on_state
        self._ctx = zmq.Context()

        self._cmd_sock = self._ctx.socket(zmq.PUSH)
        self._cmd_sock.setsockopt(zmq.LINGER, 0)
        self._cmd_sock.connect(self.CMD_ADDR)

        self._state_sock = self._ctx.socket(zmq.SUB)
        self._state_sock.setsockopt(zmq.LINGER, 0)
        self._state_sock.setsockopt(zmq.RCVTIMEO, 100)
        self._state_sock.connect(self.STATE_ADDR)
        self._state_sock.setsockopt_string(zmq.SUBSCRIBE, "")

        self._lock = threading.Lock()
        self._state: dict = {}
        self._running = True

        threading.Thread(target=self._state_loop, daemon=True).start()

    def send_command(self, cmd: dict) -> None:
        """시뮬레이터에 명령을 전송한다.

        Args:
            cmd: 전송할 명령 딕셔너리.
        """
        self._cmd_sock.send_string(json.dumps(cmd))

    def get_state(self) -> dict:
        """마지막으로 수신한 시뮬레이터 상태를 반환한다.

        Returns:
            상태 딕셔너리. 아직 수신 전이면 빈 딕셔너리.
        """
        with self._lock:
            return dict(self._state)

    def close(self) -> None:
        """브리지를 종료하고 ZMQ 자원을 해제한다."""
        self._running = False
        self._cmd_sock.close()
        self._state_sock.close()
        self._ctx.term()

    def _state_loop(self) -> None:
        """백그라운드에서 시뮬레이터 상태를 지속적으로 수신한다."""
        while self._running:
            try:
                raw = self._state_sock.recv_string()
                state = json.loads(raw)
                with self._lock:
                    self._state = state
                if self._on_state:
                    self._on_state(state)
            except zmq.Again:
                continue
            except zmq.ZMQError:
                break
