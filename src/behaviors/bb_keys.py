"""Blackboard 키 상수: behavior 레이어에서 시나리오별 BB 키를 정의한다.

Robot(ABC)는 BB를 모른다. BT 노드(SensorPublisher, 조건, 액션)만 이 상수를 사용한다.
"""

# 순찰 시나리오
BB_ENEMY_DETECTED: str = "enemy_detected"
BB_POSITION: str = "position"       # Waypoint(x, y)
BB_TARGET: str = "target"           # 다음 이동 목표 Waypoint

# 미로 시나리오
BB_MAZE_POSITION: str = "maze_position"  # MazeCell(col, row)
BB_WALLS: str = "walls"                  # {north, south, east, west: bool}
BB_GOAL_REACHED: str = "goal_reached"    # bool — 시뮬레이터 트리거
BB_GOAL: str = "goal"                    # {col, row}
BB_MAZE_SIZE: str = "maze_size"          # {cols, rows}
BB_NEXT_STEP: str = "next_step"          # 다음 이동 방향 문자열
