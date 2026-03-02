"""미로 탐색 시뮬레이터.

독립 프로세스로 실행되며 ZMQ로 Python BT 프로세스와 통신한다.
- PULL 소켓: BT로부터 step 명령 수신 (north/south/east/west)
- PUB 소켓: BT에 상태 발행 (position, goal, maze_size)

실행:
    uv run python -m src.simulators.maze_sim
"""

import json

import pygame
import zmq

from src.core.network.zmq_bridge import CMD_PORT, STATE_PORT
from src.core.pathfinding.maze import generate_maze

MAZE_COLS: int = 15
MAZE_ROWS: int = 11
CELL_SIZE: int = 44
PADDING: int = 20
SCREEN_W: int = MAZE_COLS * CELL_SIZE + PADDING * 2
SCREEN_H: int = MAZE_ROWS * CELL_SIZE + PADDING * 2

_DIR_DELTA: dict[str, tuple[int, int]] = {
    "north": (0, -1),
    "south": (0, 1),
    "east": (1, 0),
    "west": (-1, 0),
}


class MazeSim:
    """Pygame 기반 미로 탐색 시뮬레이터.

    랜덤 미로를 생성하고 에이전트가 step 명령으로 한 칸씩 이동한다.
    """

    def __init__(self, seed: int | None = None) -> None:
        """시뮬레이터를 초기화한다.

        Args:
            seed: 미로 생성 랜덤 시드. None이면 매번 다른 미로.
        """
        self._maze = generate_maze(MAZE_COLS, MAZE_ROWS, seed=seed)
        self._agent_col = 0
        self._agent_row = 0
        self._goal_col = MAZE_COLS - 1
        self._goal_row = MAZE_ROWS - 1
        self._maze[self._goal_row][self._goal_col] = 0

    def run(self) -> None:
        """Pygame 메인 루프를 실행한다."""
        ctx = zmq.Context()
        cmd_sock = ctx.socket(zmq.PULL)
        cmd_sock.setsockopt(zmq.LINGER, 0)
        cmd_sock.bind(f"tcp://*:{CMD_PORT}")

        state_sock = ctx.socket(zmq.PUB)
        state_sock.setsockopt(zmq.LINGER, 0)
        state_sock.bind(f"tcp://*:{STATE_PORT}")

        pygame.init()
        screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        pygame.display.set_caption("Maze Navigator")
        font = pygame.font.SysFont(None, 22)
        clock = pygame.time.Clock()
        running = True

        while running:
            clock.tick(60)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

            self._process_commands(cmd_sock)
            self._publish_state(state_sock)
            self._render(screen, font)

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
                self._apply_command(json.loads(raw))
            except zmq.Again:
                break

    def _apply_command(self, cmd: dict) -> None:
        """수신한 명령을 적용한다.

        step 명령: 지정 방향으로 한 칸 이동. 벽이면 그 자리 유지.

        Args:
            cmd: 명령 딕셔너리.
        """
        if cmd.get("type") == "step":
            direction = cmd.get("direction", "")
            if direction in _DIR_DELTA:
                dc, dr = _DIR_DELTA[direction]
                nc, nr = self._agent_col + dc, self._agent_row + dr
                if (
                    0 <= nc < MAZE_COLS
                    and 0 <= nr < MAZE_ROWS
                    and self._maze[nr][nc] == 0
                ):
                    self._agent_col = nc
                    self._agent_row = nr

    def _get_walls(self) -> dict[str, bool]:
        """현재 에이전트 위치에서 각 방향의 벽 정보를 반환한다.

        경계 밖은 벽으로 처리한다.

        Returns:
            방향별 벽 존재 여부 딕셔너리.
        """
        result: dict[str, bool] = {}
        for direction, (dc, dr) in _DIR_DELTA.items():
            nc, nr = self._agent_col + dc, self._agent_row + dr
            if 0 <= nc < MAZE_COLS and 0 <= nr < MAZE_ROWS:
                result[direction] = self._maze[nr][nc] == 1
            else:
                result[direction] = True
        return result

    def _publish_state(self, sock: zmq.Socket) -> None:
        """현재 상태를 ZMQ PUB 소켓으로 발행한다.

        Args:
            sock: 상태 발행 ZMQ PUB 소켓.
        """
        state = {
            "type": "state",
            "position": {"col": self._agent_col, "row": self._agent_row},
            "enemy_detected": False,
            "goal": {"col": self._goal_col, "row": self._goal_row},
            "maze_size": {"cols": MAZE_COLS, "rows": MAZE_ROWS},
            "walls": self._get_walls(),
            "goal_reached": self._agent_col == self._goal_col and self._agent_row == self._goal_row,
        }
        sock.send_string(json.dumps(state))

    def _render(self, screen: pygame.Surface, font: pygame.font.Font) -> None:
        """화면을 렌더링한다.

        Args:
            screen: Pygame 화면 서피스.
            font: 텍스트 렌더링용 폰트.
        """
        screen.fill((10, 10, 15))

        for r in range(MAZE_ROWS):
            for c in range(MAZE_COLS):
                x = PADDING + c * CELL_SIZE
                y = PADDING + r * CELL_SIZE
                color = (55, 55, 70) if self._maze[r][c] == 1 else (25, 25, 35)
                pygame.draw.rect(screen, color, (x, y, CELL_SIZE, CELL_SIZE))

        # 목표 지점 (초록)
        gx = PADDING + self._goal_col * CELL_SIZE + CELL_SIZE // 2
        gy = PADDING + self._goal_row * CELL_SIZE + CELL_SIZE // 2
        pygame.draw.circle(screen, (60, 200, 80), (gx, gy), CELL_SIZE // 3)

        # 에이전트 (파랑)
        ax = PADDING + self._agent_col * CELL_SIZE + 5
        ay = PADDING + self._agent_row * CELL_SIZE + 5
        pygame.draw.rect(screen, (80, 140, 255), (ax, ay, CELL_SIZE - 10, CELL_SIZE - 10))

        pos_text = f"Agent: ({self._agent_col}, {self._agent_row})"
        screen.blit(font.render(pos_text, True, (120, 120, 160)), (8, SCREEN_H - 24))

        pygame.display.flip()


if __name__ == "__main__":
    MazeSim().run()
