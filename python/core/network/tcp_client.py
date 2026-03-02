"""Godot TCP 클라이언트: Godot TCP 서버에 연결하여 상태를 수신하고 명령을 송신한다.

프로토콜: 개행 구분 JSON (Newline-delimited JSON)
    수신: {"type": "state", ...}\n
    송신: {"type": "cmd_move", ...}\n
"""

import json
import socket
import threading


class TcpClient:
    """Godot TCP 서버와 통신하는 클라이언트.

    별도 스레드에서 수신 루프를 실행하고,
    수신된 상태는 on_state_received 콜백으로 전달한다.

    Attributes:
        host: Godot 서버 호스트.
        port: Godot 서버 포트.
    """

    def __init__(
        self,
        host: str = "localhost",
        port: int = 6000,
        on_state_received=None,
    ) -> None:
        """클라이언트를 초기화한다.

        Args:
            host: Godot 서버 호스트.
            port: Godot 서버 포트.
            on_state_received: 상태 수신 시 호출할 콜백 (dict) → None.
        """
        self.host = host
        self.port = port
        self._on_state_received = on_state_received
        self._sock: socket.socket | None = None
        self._running = False
        self._send_lock = threading.Lock()

    def connect(self) -> None:
        """Godot TCP 서버에 연결하고 수신 스레드를 시작한다."""
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.connect((self.host, self.port))
        self._running = True
        thread = threading.Thread(target=self._receive_loop, daemon=True)
        thread.start()
        print(f"[TcpClient] Godot 연결 완료: {self.host}:{self.port}")

    def stop(self) -> None:
        """연결을 종료한다."""
        self._running = False
        if self._sock:
            self._sock.close()

    def send(self, message: dict) -> None:
        """Godot에 명령 메시지를 송신한다.

        Args:
            message: 송신할 명령 딕셔너리.
        """
        if not self._sock or not self._running:
            return
        data = (json.dumps(message) + "\n").encode("utf-8")
        with self._send_lock:
            try:
                self._sock.sendall(data)
            except OSError:
                pass

    def _receive_loop(self) -> None:
        """백그라운드에서 Godot 상태 메시지를 수신하여 콜백을 호출한다."""
        buffer = ""
        try:
            file = self._sock.makefile("r", encoding="utf-8")
            for line in file:
                if not self._running:
                    break
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    if self._on_state_received and data.get("type") == "state":
                        self._on_state_received(data)
                except json.JSONDecodeError:
                    pass
        except OSError:
            pass
