"""Pygame 2D 순찰 시뮬레이터.

독립 프로세스로 실행되며 ZMQ로 Python BT 프로세스와 통신한다.
- PULL 소켓: BT로부터 명령 수신 (move, stop, alarm)
- PUB 소켓: BT에 상태 발행 (position, enemy_detected)

실행:
    uv run python -m src.simulators.patrol_sim
"""

import json

import pygame
import zmq

from src.core.network.zmq_bridge import CMD_PORT, STATE_PORT


class PygameSim:
    """Pygame 기반 순찰 시뮬레이터.

    Attributes:
        WORLD_SCALE: BT 좌표 1유닛 = 픽셀 수.
        ORIGIN_PX: BT 원점(0,0)의 화면 픽셀 좌표.
        AGENT_SPEED: 에이전트 이동 속도 (픽셀/초).
        ENEMY_SPEED: 적 이동 속도 (픽셀/초).
        ARRIVAL_PX: 시뮬레이터 도착 판정 반경 (픽셀).
        DETECTION_RADIUS_PX: 적 감지 반경 (픽셀).
    """

    WORLD_SCALE: float = 45.0
    ORIGIN_PX: tuple[int, int] = (150, 120)
    AGENT_SPEED: float = 150.0
    ENEMY_SPEED: float = 100.0
    ARRIVAL_PX: float = 6.0
    DETECTION_RADIUS_PX: float = 130.0
    SCREEN_W: int = 700
    SCREEN_H: int = 600

    def __init__(self) -> None:
        """시뮬레이터를 초기화한다."""
        ox, oy = self.ORIGIN_PX
        self._agent_px = pygame.Vector2(ox, oy)
        self._target_px = pygame.Vector2(ox, oy)
        self._moving = False
        self._enemy_px = pygame.Vector2(self.SCREEN_W - 150, self.SCREEN_H // 2)
        self._enemy_detected = False
        self._alarm_active = False

    def run(self) -> None:
        """Pygame 메인 루프를 실행한다.

        ZMQ 소켓을 초기화하고 게임 루프에서 명령 수신/상태 발행을 처리한다.
        macOS 제약으로 반드시 메인 스레드에서 호출해야 한다.
        창을 닫으면 루프가 종료된다.
        """
        ctx = zmq.Context()
        cmd_sock = ctx.socket(zmq.PULL)
        cmd_sock.setsockopt(zmq.LINGER, 0)
        cmd_sock.bind(f"tcp://*:{CMD_PORT}")

        state_sock = ctx.socket(zmq.PUB)
        state_sock.setsockopt(zmq.LINGER, 0)
        state_sock.bind(f"tcp://*:{STATE_PORT}")

        pygame.init()
        screen = pygame.display.set_mode((self.SCREEN_W, self.SCREEN_H))
        pygame.display.set_caption("Patrol Simulator")
        font = pygame.font.SysFont(None, 24)
        clock = pygame.time.Clock()
        running = True

        while running:
            dt = clock.tick(60) / 1000.0

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

            self._process_commands(cmd_sock)
            self._update(dt)
            self._publish_state(state_sock)

            snapshot = {
                "agent": pygame.Vector2(self._agent_px),
                "enemy": pygame.Vector2(self._enemy_px),
                "target": pygame.Vector2(self._target_px),
                "enemy_detected": self._enemy_detected,
                "alarm_active": self._alarm_active,
            }
            self._render(screen, font, snapshot)

        cmd_sock.close()
        state_sock.close()
        ctx.term()
        pygame.quit()

    def _process_commands(self, sock: zmq.Socket) -> None:
        """ZMQ PULL 소켓에서 명령을 비블로킹으로 수신하여 처리한다.

        Args:
            sock: 명령 수신 ZMQ PULL 소켓.
        """
        while True:
            try:
                raw = sock.recv_string(zmq.NOBLOCK)
                cmd = json.loads(raw)
                self._apply_command(cmd)
            except zmq.Again:
                break

    def _apply_command(self, cmd: dict) -> None:
        """수신한 명령을 적용한다.

        Args:
            cmd: 명령 딕셔너리. type 필드로 구분.
        """
        cmd_type = cmd.get("type")
        if cmd_type == "move":
            target = cmd.get("target", {})
            ox, oy = self.ORIGIN_PX
            self._target_px = pygame.Vector2(
                ox + target.get("x", 0.0) * self.WORLD_SCALE,
                oy + target.get("y", 0.0) * self.WORLD_SCALE,
            )
            self._moving = True
        elif cmd_type == "stop":
            self._target_px = pygame.Vector2(self._agent_px)
            self._moving = False
        elif cmd_type == "alarm":
            self._alarm_active = cmd.get("action") == "start"

    def _publish_state(self, sock: zmq.Socket) -> None:
        """현재 상태를 ZMQ PUB 소켓으로 발행한다.

        Args:
            sock: 상태 발행 ZMQ PUB 소켓.
        """
        ox, oy = self.ORIGIN_PX
        state = {
            "type": "state",
            "position": {
                "x": (self._agent_px.x - ox) / self.WORLD_SCALE,
                "y": (self._agent_px.y - oy) / self.WORLD_SCALE,
            },
            "enemy_detected": self._enemy_detected,
        }
        sock.send_string(json.dumps(state))

    def _update(self, dt: float) -> None:
        """물리 상태를 한 프레임 갱신한다.

        Args:
            dt: 프레임 경과 시간 (초).
        """
        keys = pygame.key.get_pressed()
        dx, dy = 0.0, 0.0
        if keys[pygame.K_RIGHT]:
            dx += 1
        if keys[pygame.K_LEFT]:
            dx -= 1
        if keys[pygame.K_DOWN]:
            dy += 1
        if keys[pygame.K_UP]:
            dy -= 1

        if dx or dy:
            self._enemy_px += pygame.Vector2(dx, dy).normalize() * self.ENEMY_SPEED * dt

        if self._moving:
            diff = self._target_px - self._agent_px
            if diff.length() <= self.ARRIVAL_PX:
                self._agent_px = pygame.Vector2(self._target_px)
            else:
                self._agent_px += diff.normalize() * self.AGENT_SPEED * dt

        dist = (self._agent_px - self._enemy_px).length()
        self._enemy_detected = dist <= self.DETECTION_RADIUS_PX

    def _render(self, screen: pygame.Surface, font: pygame.font.Font, s: dict) -> None:
        """화면을 렌더링한다.

        Args:
            screen: Pygame 화면 서피스.
            font: 텍스트 렌더링용 폰트.
            s: 렌더링할 상태 스냅샷.
        """
        screen.fill((20, 20, 20))

        if s["alarm_active"]:
            overlay = pygame.Surface((self.SCREEN_W, self.SCREEN_H), pygame.SRCALPHA)
            overlay.fill((255, 0, 0, 50))
            screen.blit(overlay, (0, 0))

        ox, oy = self.ORIGIN_PX
        waypoints_px = [
            (int(ox + x * self.WORLD_SCALE), int(oy + y * self.WORLD_SCALE))
            for x, y in [(5, 0), (5, 5), (0, 5), (0, 0)]
        ]
        pygame.draw.lines(screen, (50, 50, 50), True, waypoints_px, 1)
        for wx, wy in waypoints_px:
            pygame.draw.circle(screen, (80, 80, 80), (wx, wy), 6)

        pygame.draw.circle(
            screen,
            (80, 180, 80),
            (int(s["target"].x), int(s["target"].y)),
            5,
            1,
        )

        sensor_color = (200, 80, 80) if s["enemy_detected"] else (80, 80, 200)
        pygame.draw.circle(
            screen,
            sensor_color,
            (int(s["agent"].x), int(s["agent"].y)),
            int(self.DETECTION_RADIUS_PX),
            1,
        )

        pygame.draw.rect(
            screen,
            (50, 150, 255),
            pygame.Rect(s["agent"].x - 10, s["agent"].y - 10, 20, 20),
        )
        pygame.draw.rect(
            screen,
            (255, 80, 80),
            pygame.Rect(s["enemy"].x - 10, s["enemy"].y - 10, 20, 20),
        )

        if s["alarm_active"]:
            screen.blit(font.render("ALARM!", True, (255, 80, 80)), (10, 10))
        if s["enemy_detected"]:
            screen.blit(font.render("Enemy Detected", True, (255, 180, 0)), (10, 34))

        screen.blit(
            font.render("Arrow keys: move enemy", True, (70, 70, 70)),
            (10, self.SCREEN_H - 25),
        )

        pygame.display.flip()


if __name__ == "__main__":
    PygameSim().run()
