"""이동 BT 노드: Blackboard에서 위치를 읽고 Robot에 이동 명령을 전송한다.

- StopMovement   : Robot에 정지 명령
- PatrolWaypoint : Blackboard에서 현재 위치 읽기 + 웨이포인트 순환 이동
"""

import math

import py_trees

from src.core.pathfinding.bfs import bfs
from src.core.robot.robot import BB_GOAL, BB_MAZE_POSITION, BB_MAZE_SIZE, BB_POSITION, Robot, Waypoint

_ARRIVAL_THRESHOLD: float = 0.20


class StopMovement(py_trees.behaviour.Behaviour):
    """액션 노드: 에이전트 이동을 즉시 중단한다."""

    def __init__(self, robot: Robot, name: str = "이동 중단") -> None:
        """노드를 초기화한다.

        Args:
            robot: 정지 명령을 전송할 로봇.
            name: 노드 표시 이름.
        """
        super().__init__(name=name)
        self.robot = robot

    def update(self) -> py_trees.common.Status:
        """이동 중단 명령을 보내고 즉시 SUCCESS를 반환한다.

        Returns:
            항상 SUCCESS.
        """
        self.robot.send_stop()
        return py_trees.common.Status.SUCCESS


class PatrolWaypoint(py_trees.behaviour.Behaviour):
    """액션 노드: Blackboard의 현재 위치를 기반으로 웨이포인트를 순환하며 이동한다.

    위치는 Blackboard에서 읽고, 이동 명령은 Robot에 전송한다.
    도착하면 SUCCESS, 이동 중이면 RUNNING, 선점 시 terminate()로 정지.
    """

    def __init__(
        self,
        robot: Robot,
        waypoints: list[Waypoint] | None = None,
        name: str = "웨이포인트 순찰",
    ) -> None:
        """노드를 초기화한다.

        Args:
            robot: 이동 명령을 전송할 로봇.
            waypoints: 순찰할 웨이포인트 목록. None이면 기본 4개 사용.
            name: 노드 표시 이름.
        """
        super().__init__(name=name)
        self.robot = robot
        self.waypoints = waypoints or [
            Waypoint(5.0, 0.0),
            Waypoint(5.0, 5.0),
            Waypoint(0.0, 5.0),
            Waypoint(0.0, 0.0),
        ]
        self._current_index = 0
        self._bb = self.attach_blackboard_client(name=self.name)
        self._bb.register_key(BB_POSITION, access=py_trees.common.Access.READ)

    def update(self) -> py_trees.common.Status:
        """Blackboard에서 현재 위치를 읽어 웨이포인트를 향해 이동한다.

        Returns:
            도착하면 SUCCESS, 이동 중이면 RUNNING.
        """
        pos = self._bb.position
        target = self.waypoints[self._current_index]
        dist = math.hypot(target.x - pos.x, target.y - pos.y)
        arrived = dist < _ARRIVAL_THRESHOLD

        if arrived:
            self._current_index = (self._current_index + 1) % len(self.waypoints)

        self.robot.send_move(self.waypoints[self._current_index])
        self.logger.debug(f"현재 위치: ({pos.x:.2f}, {pos.y:.2f})")

        return py_trees.common.Status.SUCCESS if arrived else py_trees.common.Status.RUNNING

    def terminate(self, new_status: py_trees.common.Status) -> None:
        """선점 시 이동을 중단한다.

        Args:
            new_status: 전환되는 상태.
        """
        if new_status == py_trees.common.Status.INVALID:
            self.robot.send_stop()


class MazeNavigate(py_trees.behaviour.Behaviour):
    """액션 노드: BFS로 미로 목표 지점까지 탐색하며 이동한다.

    벽 정보를 직접 수신하지 않고, 이동 시도 후 위치 변화 여부로 벽을 감지한다.
    내부 맵을 점진적으로 구축하며 BFS 경로를 재계산한다.
    도착 시 SUCCESS, 이동 중이면 RUNNING, 경로가 막히면 RUNNING 유지.
    """

    _DIRS: dict[str, tuple[int, int]] = {
        "north": (0, -1),
        "south": (0, 1),
        "east": (1, 0),
        "west": (-1, 0),
    }

    def __init__(self, robot: Robot, name: str = "미로 탐색") -> None:
        """노드를 초기화한다.

        Args:
            robot: 이동 명령을 전송할 로봇.
            name: 노드 표시 이름.
        """
        super().__init__(name=name)
        self.robot = robot
        self._bb = self.attach_blackboard_client(name=self.name)
        self._bb.register_key(BB_MAZE_POSITION, access=py_trees.common.Access.READ)
        self._bb.register_key(BB_GOAL, access=py_trees.common.Access.READ)
        self._bb.register_key(BB_MAZE_SIZE, access=py_trees.common.Access.READ)
        self._grid: list[list[int]] | None = None
        self._path: list[tuple[int, int]] = []
        self._last_pos: tuple[int, int] | None = None
        self._last_dir: str | None = None

    def initialise(self) -> None:
        """탐색 상태를 초기화한다."""
        self._grid = None
        self._path = []
        self._last_pos = None
        self._last_dir = None

    def update(self) -> py_trees.common.Status:
        """현재 위치에서 목표를 향해 한 스텝 이동 명령을 전송한다.

        Returns:
            목표 도착 시 SUCCESS, 이동 중이면 RUNNING.
        """
        try:
            pos = self._bb.maze_position
            goal = self._bb.goal
            maze_size = self._bb.maze_size
        except KeyError:
            return py_trees.common.Status.RUNNING

        col, row = pos.col, pos.row
        g_col, g_row = goal["col"], goal["row"]

        if col == g_col and row == g_row:
            return py_trees.common.Status.SUCCESS

        if self._grid is None:
            cols, rows = maze_size["cols"], maze_size["rows"]
            self._grid = [[0] * cols for _ in range(rows)]

        # 이전 스텝 결과 확인: 위치 변화 없으면 벽 감지
        if self._last_pos is not None and self._last_dir is not None:
            if (col, row) == self._last_pos:
                dc, dr = self._DIRS[self._last_dir]
                wc, wr = col + dc, row + dr
                if 0 <= wr < len(self._grid) and 0 <= wc < len(self._grid[0]):
                    self._grid[wr][wc] = 1
                self._path = []

        self._last_pos = (col, row)

        # 경로 유효성 확인 및 재계산
        if not self._path or self._path[0] != (col, row):
            path = bfs(self._grid, (col, row), (g_col, g_row))
            if path is None or len(path) < 2:
                return py_trees.common.Status.RUNNING
            self._path = path

        # 다음 스텝 방향 결정
        nc, nr = self._path[1]
        dc, dr = nc - col, nr - row
        direction = next((d for d, (c, r) in self._DIRS.items() if c == dc and r == dr), None)
        if direction is None:
            return py_trees.common.Status.RUNNING

        self._last_dir = direction
        self.logger.debug(f"현재: ({col}, {row}) → 다음: ({nc}, {nr}) [{direction}]")
        self.robot.send_step(direction)
        return py_trees.common.Status.RUNNING

    def terminate(self, new_status: py_trees.common.Status) -> None:
        """선점 시 이동을 중단한다.

        Args:
            new_status: 전환되는 상태.
        """
        if new_status == py_trees.common.Status.INVALID:
            self.robot.send_stop()
