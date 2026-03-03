"""이동 BT 노드: 경로 계획과 이동 실행을 분리한다.

단일 책임 원칙:
- 경로 계획 노드 (PatrolNavigate, MazeNavigate): robot 파라미터 없음. BB write.
- 이동 실행 노드 (MoveToTarget, StepMove): BB read → robot 명령 전송.
- 보조 노드 (StopMovement, IsMazeGoalReached): 단순 동작.
"""

import math

import py_trees

from src.behaviors.bb_keys import (
    BB_GOAL,
    BB_GOAL_REACHED,
    BB_MAZE_POSITION,
    BB_MAZE_SIZE,
    BB_NEXT_STEP,
    BB_POSITION,
    BB_TARGET,
    BB_WALLS,
)
from src.core.pathfinding.bfs import bfs
from src.core.robot.robot import Robot, Waypoint

_ARRIVAL_THRESHOLD: float = 0.20

_DIRS: dict[str, tuple[int, int]] = {
    "north": (0, -1),
    "south": (0, 1),
    "east": (1, 0),
    "west": (-1, 0),
}


class StopMovement(py_trees.behaviour.Behaviour):
    """액션 노드: 에이전트 이동을 즉시 중단한다."""

    def __init__(self, robot: Robot, name: str = "이동 중단") -> None:
        """노드를 초기화한다.

        Args:
            robot: 정지 명령을 전송할 로봇.
            name: 노드 표시 이름.
        """
        super().__init__(name=name)
        self._robot = robot

    def update(self) -> py_trees.common.Status:
        """이동 중단 명령을 보내고 즉시 SUCCESS를 반환한다.

        Returns:
            항상 SUCCESS.
        """
        self._robot.send_stop()
        return py_trees.common.Status.SUCCESS


class PatrolNavigate(py_trees.behaviour.Behaviour):
    """경로 계획 노드: 현재 위치 기반으로 다음 웨이포인트를 Blackboard에 기록한다.

    이동 명령은 전송하지 않는다. 항상 SUCCESS를 반환한다.
    """

    def __init__(
        self,
        waypoints: list[Waypoint] | None = None,
        name: str = "순찰 경로 계획",
    ) -> None:
        """노드를 초기화한다.

        Args:
            waypoints: 순찰할 웨이포인트 목록. None이면 기본 4개 사용.
            name: 노드 표시 이름.
        """
        super().__init__(name=name)
        self._waypoints = waypoints or [
            Waypoint(5.0, 0.0),
            Waypoint(5.0, 5.0),
            Waypoint(0.0, 5.0),
            Waypoint(0.0, 0.0),
        ]
        self._current_index = 0
        self._bb = self.attach_blackboard_client(name=self.name)
        self._bb.register_key(BB_POSITION, access=py_trees.common.Access.READ)
        self._bb.register_key(BB_TARGET, access=py_trees.common.Access.WRITE)
        self._bb.target = self._waypoints[0]

    def update(self) -> py_trees.common.Status:
        """현재 위치를 읽어 도착 여부를 확인하고 다음 목표를 BB에 기록한다.

        Returns:
            항상 SUCCESS.
        """
        pos = self._bb.position
        target = self._waypoints[self._current_index]
        dist = math.hypot(target.x - pos.x, target.y - pos.y)

        if dist < _ARRIVAL_THRESHOLD:
            self._current_index = (self._current_index + 1) % len(self._waypoints)

        self._bb.target = self._waypoints[self._current_index]
        self.logger.debug(f"현재 위치: ({pos.x:.2f}, {pos.y:.2f}) → 목표: #{self._current_index}")
        return py_trees.common.Status.SUCCESS


class MoveToTarget(py_trees.behaviour.Behaviour):
    """이동 실행 노드: Blackboard의 목표를 향해 이동 명령을 전송한다.

    항상 RUNNING. 선점 시 정지 명령 전송.
    """

    def __init__(self, robot: Robot, name: str = "목표 이동") -> None:
        """노드를 초기화한다.

        Args:
            robot: 이동 명령을 전송할 로봇.
            name: 노드 표시 이름.
        """
        super().__init__(name=name)
        self._robot = robot
        self._bb = self.attach_blackboard_client(name=self.name)
        self._bb.register_key(BB_TARGET, access=py_trees.common.Access.READ)

    def update(self) -> py_trees.common.Status:
        """목표 좌표로 이동 명령을 전송한다.

        Returns:
            항상 RUNNING.
        """
        self._robot.send_move(self._bb.target)
        return py_trees.common.Status.RUNNING

    def terminate(self, new_status: py_trees.common.Status) -> None:
        """선점 시 이동을 중단한다.

        Args:
            new_status: 전환되는 상태.
        """
        if new_status == py_trees.common.Status.INVALID:
            self._robot.send_stop()


class IsMazeGoalReached(py_trees.behaviour.Behaviour):
    """조건 노드: 시뮬레이터가 보낸 goal_reached 신호를 확인한다.

    좌표 비교를 하지 않는다. 시뮬레이터가 직접 도착 여부를 판단하여 BB에 기록한다.
    """

    def __init__(self, name: str = "목표 도착 확인") -> None:
        """노드를 초기화하고 Blackboard read 권한을 등록한다.

        Args:
            name: 노드 표시 이름.
        """
        super().__init__(name=name)
        self._bb = self.attach_blackboard_client(name=self.name)
        self._bb.register_key(BB_GOAL_REACHED, access=py_trees.common.Access.READ)

    def update(self) -> py_trees.common.Status:
        """goal_reached 값을 읽어 BT 상태로 반환한다.

        Returns:
            목표에 도착했으면 SUCCESS, 아니면 FAILURE.
        """
        if self._bb.goal_reached:
            return py_trees.common.Status.SUCCESS
        return py_trees.common.Status.FAILURE


class MazeNavigate(py_trees.behaviour.Behaviour):
    """경로 계획 노드: 센서 데이터를 축적하여 BFS로 다음 이동 방향을 결정한다.

    robot 파라미터 없음 — 이동 명령은 전송하지 않는다.
    매 틱마다 현재 위치의 벽 센서 데이터로 내부 그리드를 갱신하고 BFS를 실행한다.
    결과(다음 방향)를 BB_NEXT_STEP에 기록하고 항상 SUCCESS를 반환한다.

    _grid는 틱 간에 유지된다 (벽 지식 축적). initialise()에서 초기화하지 않는다.
    """

    def __init__(self, name: str = "미로 경로 계획") -> None:
        """노드를 초기화한다.

        Args:
            name: 노드 표시 이름.
        """
        super().__init__(name=name)
        self._bb = self.attach_blackboard_client(name=self.name)
        self._bb.register_key(BB_MAZE_POSITION, access=py_trees.common.Access.READ)
        self._bb.register_key(BB_WALLS, access=py_trees.common.Access.READ)
        self._bb.register_key(BB_GOAL, access=py_trees.common.Access.READ)
        self._bb.register_key(BB_MAZE_SIZE, access=py_trees.common.Access.READ)
        self._bb.register_key(BB_NEXT_STEP, access=py_trees.common.Access.WRITE)
        self._bb.next_step = ""
        self._grid: list[list[int]] | None = None

    def update(self) -> py_trees.common.Status:
        """벽 센서 데이터를 갱신하고 BFS로 다음 방향을 BB에 기록한다.

        Returns:
            항상 SUCCESS.
        """
        try:
            pos = self._bb.maze_position
            walls = self._bb.walls
            goal = self._bb.goal
            maze_size = self._bb.maze_size
        except KeyError:
            return py_trees.common.Status.SUCCESS

        # 시뮬레이터 상태 아직 미도착
        if maze_size is None:
            return py_trees.common.Status.SUCCESS

        col, row = pos.col, pos.row
        g_col, g_row = goal["col"], goal["row"]

        cols, rows = maze_size["cols"], maze_size["rows"]
        if self._grid is None or len(self._grid) != rows or len(self._grid[0]) != cols:
            self._grid = [[0] * cols for _ in range(rows)]

        # 현재 위치 센서 데이터로 인접 벽 갱신
        for direction, (dc, dr) in _DIRS.items():
            nc, nr = col + dc, row + dr
            if walls.get(direction, False):
                if 0 <= nr < len(self._grid) and 0 <= nc < len(self._grid[0]):
                    self._grid[nr][nc] = 1

        path = bfs(self._grid, (col, row), (g_col, g_row))
        if path is None or len(path) < 2:
            return py_trees.common.Status.SUCCESS

        nc, nr = path[1]
        dc, dr = nc - col, nr - row
        direction = next((d for d, (c, r) in _DIRS.items() if c == dc and r == dr), None)
        if direction:
            self._bb.next_step = direction
            self.logger.info(f"현재: ({col}, {row}) → 다음: ({nc}, {nr}) [{direction}]")

        return py_trees.common.Status.SUCCESS


class StepMove(py_trees.behaviour.Behaviour):
    """이동 실행 노드: Blackboard의 다음 방향으로 한 스텝 이동 명령을 전송한다.

    항상 RUNNING. 선점 시 정지 명령 전송.
    """

    def __init__(self, robot: Robot, name: str = "스텝 이동") -> None:
        """노드를 초기화한다.

        Args:
            robot: 이동 명령을 전송할 로봇.
            name: 노드 표시 이름.
        """
        super().__init__(name=name)
        self._robot = robot
        self._bb = self.attach_blackboard_client(name=self.name)
        self._bb.register_key(BB_NEXT_STEP, access=py_trees.common.Access.READ)

    def update(self) -> py_trees.common.Status:
        """다음 방향으로 스텝 이동 명령을 전송한다.

        Returns:
            항상 RUNNING.
        """
        direction = self._bb.next_step
        if direction:
            self._robot.send_step(direction)
        return py_trees.common.Status.RUNNING

    def terminate(self, new_status: py_trees.common.Status) -> None:
        """선점 시 이동을 중단한다.

        Args:
            new_status: 전환되는 상태.
        """
        if new_status == py_trees.common.Status.INVALID:
            self._robot.send_stop()
