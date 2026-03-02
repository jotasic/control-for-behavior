"""랜덤 미로 생성기: Recursive Backtracking 알고리즘으로 완전 연결 미로를 생성한다.

미로는 2D 정수 그리드로 표현한다:
    0 = 통로
    1 = 벽
"""

import random


def generate_maze(cols: int, rows: int, seed: int | None = None) -> list[list[int]]:
    """Recursive Backtracking으로 랜덤 미로를 생성한다.

    홀수 크기의 셀 그리드(cols x rows)를 기반으로 벽을 뚫어 미로를 만든다.
    항상 (0, 0) → (cols-1, rows-1) 경로가 존재함을 보장한다.

    Args:
        cols: 미로의 가로 셀 수 (홀수 권장).
        rows: 미로의 세로 셀 수 (홀수 권장).
        seed: 랜덤 시드. None이면 매번 다른 미로 생성.

    Returns:
        rows × cols 크기의 2D 그리드. 0=통로, 1=벽.
    """
    rng = random.Random(seed)

    # 전체를 벽으로 초기화
    grid = [[1] * cols for _ in range(rows)]

    def carve(cx: int, cy: int) -> None:
        """현재 셀에서 인접 셀로 재귀적으로 통로를 뚫는다."""
        grid[cy][cx] = 0
        directions = [(0, -2), (0, 2), (-2, 0), (2, 0)]
        rng.shuffle(directions)
        for dx, dy in directions:
            nx, ny = cx + dx, cy + dy
            if 0 <= nx < cols and 0 <= ny < rows and grid[ny][nx] == 1:
                grid[cy + dy // 2][cx + dx // 2] = 0  # 사이 벽 제거
                carve(nx, ny)

    carve(0, 0)

    # 시작(0,0)과 끝(cols-1, rows-1)은 항상 통로
    grid[0][0] = 0
    grid[rows - 1][cols - 1] = 0

    return grid
