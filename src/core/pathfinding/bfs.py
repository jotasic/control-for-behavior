"""BFS 경로 탐색: 2D 그리드에서 시작점 → 목표점 최단 경로를 반환한다."""

from collections import deque


def bfs(
    grid: list[list[int]],
    start: tuple[int, int],
    goal: tuple[int, int],
) -> list[tuple[int, int]] | None:
    """BFS로 그리드에서 최단 경로를 탐색한다.

    Args:
        grid: 2D 정수 그리드. 0=통로, 1=벽.
        start: 시작 좌표 (col, row).
        goal: 목표 좌표 (col, row).

    Returns:
        시작점부터 목표점까지의 좌표 리스트. 경로가 없으면 None.
    """
    rows = len(grid)
    cols = len(grid[0])
    visited = set()
    queue: deque[tuple[tuple[int, int], list[tuple[int, int]]]] = deque()
    queue.append((start, [start]))
    visited.add(start)

    while queue:
        (cx, cy), path = queue.popleft()

        if (cx, cy) == goal:
            return path

        for dx, dy in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
            nx, ny = cx + dx, cy + dy
            if (
                0 <= nx < cols
                and 0 <= ny < rows
                and grid[ny][nx] == 0
                and (nx, ny) not in visited
            ):
                visited.add((nx, ny))
                queue.append(((nx, ny), path + [(nx, ny)]))

    return None
