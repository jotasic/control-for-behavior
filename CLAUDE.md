# Project Context

## Goal

py-trees를 활용해 Behavior Tree(행동 트리) 개념을 학습하기 위한 프로젝트.
ROS2의 pub/sub 구조와 유사하게 설계하여, 행동 트리의 핵심 개념을 실제로 구현하고 이해하는 것이 목표.

**핵심 컨셉**: Python이 두뇌(BT 로직), 외부 시뮬레이터가 몸체(렌더링/물리)를 담당한다.
두 프로세스는 ZMQ로 통신하며, 몸체(시뮬레이터)는 교체 가능하다.

**시뮬레이터 로드맵**: Pygame(현재) → Isaac Sim(향후 회사 환경)

## Tech Stack

| Category     | Tool / Library          | Notes                                    |
|--------------|-------------------------|------------------------------------------|
| Language     | Python 3.11+            |                                          |
| Package Manager | uv                   | `uv run`, `uv add` 사용                  |
| Behavior Tree | py-trees               | Blackboard, Behaviour, Tree 등 핵심 API  |
| Data Modeling | dataclasses            |                                          |
| IPC          | pyzmq                   | 시뮬레이터 ↔ Python BT 프로세스 간 통신  |
| Simulator    | pygame                  | 현재 몸체 (교체 가능)                    |
| Formatter    | black                   | line-length = 100                        |
| Import Sort  | isort                   | black 호환 profile                       |
| Type Check   | mypy                    |                                          |
| Linter       | pylint                  |                                          |
| Test         | pytest                  |                                          |

## Coding Rules

### General
- **타입 힌트 필수**: 모든 함수/메서드에 parameter 및 return type annotation 작성
- **line length**: 100자 (black 설정 기준)
- **docstring 필수**: 모든 public 함수, 클래스, 메서드에 작성 (아래 스타일 참고)
- **언어**: 주석, docstring, 커밋 메시지 모두 **한국어**로 작성

### Docstring Style — Google Style

```python
def update(self) -> py_trees.common.Status:
    """한 틱을 실행하고 행동 상태를 반환한다.

    Returns:
        이번 틱 이후의 행동 상태.
    """
```

### Testing
- 새 기능 추가 시 pytest 테스트 필수
- **테스트하기 쉬운 코드** 작성: 의존성 주입(DI), 순수 함수 선호, 전역 상태 최소화
- 테스트 파일 위치: `tests/` 디렉토리, 파일명 `test_*.py`

---

## 아키텍처 원칙 (핵심)

### Robot(ABC) = 명령 인터페이스 + 연결 관리

Robot은 **명령 수행 및 연결 관리 주체**다. 아래 원칙을 반드시 지킨다.

- **명령 메서드**: `send_move`, `send_step`, `send_stop`, `send_alarm`
- **센서 메서드**: `get_enemy_detected()`, `get_walls()`, `get_sensor(name)`
- **Blackboard 코드 절대 금지**: BB 키 상수, BB 클라이언트, `_set_*` 메서드 모두 불가
- **시나리오 특화 코드 절대 금지**: `_set_maze_state` 같은 메서드 불가
- 로봇 구현체 이름에 기술 스택 이름 사용 금지: `ZmqRobot` ❌, `PygameRobot` ❌ → `BasicRobot` ✓
- 시나리오 이름으로 로봇 분리 금지: `PatrolRobot` ❌, `MazeRobot` ❌ → `BasicRobot` ✓ (하나의 로봇)

```python
class Robot(ABC):
    def send_move(self, target: Waypoint) -> None: ...
    def send_step(self, direction: str) -> None: ...
    def send_stop(self) -> None: ...
    def send_alarm(self, action: str) -> None: ...
    def get_enemy_detected(self) -> bool: ...
    def get_walls(self) -> dict[str, bool]: ...
    def get_sensor(self, name: str) -> Any: ...
```

### BT 노드 단일 책임 원칙

- **경로 계획과 이동 실행은 반드시 분리한다**
- 경로 계획 노드: `robot` 파라미터 없음. BB에 다음 목표/방향만 기록. 항상 SUCCESS.
- 이동 실행 노드: BB에서 목표 읽기 → `robot.send_*()` 호출. RUNNING 유지.

| 노드 | robot | BB read | BB write | 반환값 |
|------|-------|---------|----------|--------|
| `PatrolNavigate` | ❌ | BB_POSITION | BB_TARGET | SUCCESS |
| `MoveToTarget` | ✓ | BB_TARGET | — | RUNNING |
| `MazeNavigate` | ❌ | BB_MAZE_POSITION, BB_WALLS, BB_GOAL | BB_NEXT_STEP | SUCCESS |
| `StepMove` | ✓ | BB_NEXT_STEP | — | RUNNING |

### SensorPublisher 패턴

센서 값 파이프라인: `robot.get_*()` → SensorPublisher → Blackboard → BT 노드

SensorPublisher는 매 틱 센서를 읽어 BB에 기록하고 **항상 RUNNING**을 반환한다.

### Blackboard 키 소유권

BB 키 상수는 **`src/behaviors/bb_keys.py`에만** 정의한다. `robot.py`에 절대 두지 않는다.

### 트리 구조 표준

```
Parallel (SuccessOnAll)              ← BT 루프 유지 (SensorPublisher가 RUNNING이므로)
├── XxxSensorPublisher               ← robot.get_*() → BB write, 항상 RUNNING
└── Selector / Sequence              ← BB read → 행동 결정
    ├── ConditionNode                ← BB read → SUCCESS/FAILURE
    └── ActionNode                   ← robot.send_*() → RUNNING
```

### 미로 시나리오 구조

```
Parallel (SuccessOnAll)
├── MazeSensorPublisher    ← walls, goal_reached, position, goal, maze_size → BB
└── Selector
    ├── IsMazeGoalReached  ← BB_GOAL_REACHED read (시뮬레이터 트리거)
    └── Sequence
        ├── MazeNavigate   ← 벽 센서 읽기 + BFS → BB_NEXT_STEP write (항상 SUCCESS)
        └── StepMove       ← BB_NEXT_STEP read → send_step() (항상 RUNNING)
```

**MazeNavigate 주의사항**:
- 미로 전체 크기는 사전에 알 수 없다 → `maze_size`는 시뮬레이터가 전송
- 벽은 위치 변화 추론이 아니라 **센서 데이터**로 판단 (시뮬레이터가 벽 정보 전송)
- `_grid`는 틱 간에 유지 (벽 지식 축적). `initialise()`에서 초기화 금지.
- `IsMazeGoalReached`는 좌표 비교 안 함 → 시뮬레이터가 `goal_reached` bool 전송

### 순찰 시나리오 구조

```
Parallel (SuccessOnAll)
├── PatrolSensorPublisher  ← enemy_detected, position → BB
└── Selector
    ├── Sequence (침입자 대응)
    │   ├── IsEnemyDetected
    │   └── Sequence (알람 액션)
    │       ├── StopMovement
    │       └── TriggerAlarm
    └── Sequence (순찰 이동)
        ├── PatrolNavigate   ← BB_POSITION read, BB_TARGET write (항상 SUCCESS)
        └── MoveToTarget     ← BB_TARGET read → send_move() (항상 RUNNING)
```

---

## 파일 구조

```
src/
├── core/
│   ├── network/zmq_bridge.py       # ZMQ 브리지 (PUSH/SUB)
│   ├── pathfinding/bfs.py          # BFS 경로 탐색
│   ├── robot/
│   │   ├── robot.py                # Robot(ABC): 명령 + 센서 인터페이스
│   │   └── basic_robot.py          # BasicRobot: ZMQ 기반 구현체
│   └── utils/
│       ├── runner.py
│       └── visualizer.py
├── behaviors/
│   ├── bb_keys.py                  # BB 키 상수 (behavior 레이어에서만 정의)
│   ├── sensors.py                  # SensorPublisher BT 노드
│   ├── detection.py                # IsEnemyDetected, TriggerAlarm
│   └── navigation.py               # PatrolNavigate, MoveToTarget, MazeNavigate, StepMove 등
├── trees/
│   ├── patrol_tree.py              # build_patrol_tree()
│   └── maze_tree.py                # build_maze_tree()
├── scenarios/
│   ├── patrol.py                   # 순찰 시나리오 실행
│   └── maze.py                     # 미로 탐색 시나리오 실행
└── simulators/
    ├── patrol_sim.py               # Pygame 순찰 시뮬레이터
    └── maze_sim.py                 # Pygame 미로 탐색 시뮬레이터
```

---

## 시뮬레이터 ↔ BT 프로세스 통신

```
시뮬레이터 프로세스                Python BT 프로세스
──────────────────────────────────────────────────
렌더링 / 물리 시뮬레이션
에이전트 이동 실행    ←── 명령 ── BasicRobot.send_move()
센서 데이터 전송      ──── 상태 → SensorPublisher → BB
알람 이펙트 재생      ←── 명령 ── BasicRobot.send_alarm()
              ZMQ (JSON 프로토콜)
              PUSH/PULL: 명령 (5555)
              PUB/SUB:   상태 (5556)
```

### 메시지 프로토콜 (JSON)

**Python → 시뮬레이터 (명령)**:
```json
{"type": "move",  "target": {"x": 3.0, "y": 0.0}}
{"type": "step",  "direction": "north"}
{"type": "stop"}
{"type": "alarm", "action": "start"}
```

**시뮬레이터 → Python (상태)**:
```json
// 순찰
{"type": "state", "position": {"x": 1.2, "y": 0.0}, "enemy_detected": false}

// 미로
{"type": "state",
 "position": {"col": 3, "row": 2},
 "goal": {"col": 14, "row": 10},
 "maze_size": {"cols": 15, "rows": 11},
 "walls": {"north": true, "south": false, "east": false, "west": true},
 "goal_reached": false}
```

---

## Commands

```bash
uv run python main.py --scenario patrol    # 순찰 시나리오 (Pygame)
uv run python main.py --scenario maze      # 미로 탐색 시나리오 (Pygame)
uv run pytest               # 테스트
uv run mypy .               # 타입 체크
uv run black .              # 포매팅
uv run isort .              # import 정렬
uv run pylint src/ core/    # 린트
```
