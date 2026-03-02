# control_for_behavior

py-trees 기반 Behavior Tree를 Python으로 구현하고, ZeroMQ를 통해 Godot 가상 환경과 연동하는 프로젝트.

Python이 두뇌(의사결정 / BT)를, Godot가 몸체(시뮬레이션 / 렌더링)를 담당한다.

---

## 시나리오

**순찰 에이전트 (PatrolSimulator)**

- 적이 감지되지 않으면 지정된 웨이포인트를 순서대로 순찰
- 적이 감지되면 알람을 N초 동안 울림
- 알람이 끝나면 순찰 재개

---

## 프로젝트 구조

```
control_for_behavior/
├── python/                         # Python BT 엔진 (두뇌)
│   ├── main.py                     # 진입점 (--unity 플래그로 모드 전환)
│   ├── core/
│   │   ├── bt/
│   │   │   ├── runner.py           # asyncio 기반 BT 틱 루프
│   │   │   └── visualizer.py       # 트리 출력 / SnapshotVisitor
│   │   └── network/
│   │       ├── protocol.py         # ZMQ 메시지 프로토콜 정의
│   │       └── zmq_client.py       # ZMQ PUB/SUB 클라이언트
│   └── src/
│       ├── behaviors/
│       │   └── patrol.py           # BT 노드 정의 + build_patrol_tree()
│       └── tasks/
│           ├── base/               # ABC 인터페이스
│           │   ├── patrol_task.py
│           │   └── alarm_task.py
│           ├── sim/                # 시뮬레이션 구현체
│           │   ├── patrol_task.py
│           │   └── alarm_task.py
│           └── unity/              # ZMQ 연동 구현체
│               ├── patrol_task.py
│               └── alarm_task.py
└── godot/
    └── PatrolSimulator/            # Godot 4 프로젝트 (몸체)
        ├── project.godot
        ├── addons/
        │   └── godot_zeromq/       # ZMQ GDExtension (별도 설치)
        │       └── INSTALL_GUIDE.txt
        ├── scenes/
        │   └── main.tscn           # 메인 씬
        └── scripts/
            ├── zmq_server.gd       # ZMQ PUB/SUB 서버
            ├── patrol_agent.gd     # 이동 제어 + 상태 송신
            ├── enemy_sensor.gd     # Area2D 적 감지
            ├── alarm_effect.gd     # 알람 화면 점멸
            └── game_manager.gd     # Autoload 싱글톤
```

---

## ZMQ 통신 구조

```
Godot (서버 / bind)          Python (클라이언트 / connect)
─────────────────────────────────────────────────────────
PUB tcp://*:5555  ──상태──▶  SUB tcp://localhost:5555
SUB tcp://*:5556  ◀──명령──  PUB tcp://localhost:5556
```

### 메시지 포맷

**Godot → Python (상태, 포트 5555)**
```json
{"type": "state", "position": {"x": 0.0, "y": 0.0}, "enemy_detected": false, "arrived": false}
```

**Python → Godot (이동 명령, 포트 5556)**
```json
{"type": "cmd_move", "target": {"x": 3.0, "y": 0.0}}
```

**Python → Godot (알람 명령, 포트 5556)**
```json
{"type": "cmd_alarm", "action": "start"}
{"type": "cmd_alarm", "action": "stop"}
```

---

## Python 실행

### 요구사항

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) 패키지 매니저

### 의존성 설치

```bash
cd python
uv sync
```

### 시뮬레이션 모드 (Godot 없이 내부 로직으로 동작 확인)

```bash
cd python
uv run python main.py
```

### Godot 연동 모드

Godot 씬을 먼저 실행한 뒤:

```bash
cd python
uv run python main.py --unity
```

---

## Godot 설정

### 1. godot_zeromq GDExtension 설치 (필수)

`godot/PatrolSimulator/addons/godot_zeromq/INSTALL_GUIDE.txt` 참조.

요약:

1. [godot_zeromq_bin](https://github.com/funatsufumiya/godot_zeromq_bin) 릴리즈에서 최신 버전 다운로드
2. `addons/godot_zeromq/` 디렉터리에 압축 해제
3. macOS는 ZeroMQ 시스템 라이브러리 설치 필요: `brew install zeromq`
4. Godot Editor 재시작

### 2. Godot 버전

- Godot **4.4** 권장 (MIT 라이센스, 상업 시연 무제한)

### 3. 씬 구성

`godot/PatrolSimulator/` 폴더를 Godot Editor로 열면 `scenes/main.tscn`에 씬이 구성되어 있다.

| 노드 이름 | 타입 | 스크립트 |
|---|---|---|
| `ZmqServer` | Node | `zmq_server.gd` |
| `Agent` | CharacterBody2D | `patrol_agent.gd` |
| `Agent/EnemySensor` | Area2D | `enemy_sensor.gd` |
| `AlarmEffect` | CanvasLayer | `alarm_effect.gd` |
| `GameManager` | Autoload | `game_manager.gd` |

### 4. Enemy 노드 설정

씬의 `Enemy` 노드를 선택한 후 Node 탭 → Groups에서 `Enemy` 그룹을 추가한다.
`EnemySensor`가 이 그룹으로 적을 구분한다.

---

## BT 설계 패턴

### Task 위임 패턴

BT 노드는 얇게 유지하고, 실제 로직은 Task 클래스에 위임한다.

```
BT 노드 (py_trees.behaviour.Behaviour)
    └── task.some_method() 호출 → Status 반환
```

### Blackboard 패턴 (ROS2 pub/sub 모방)

```
EnemyStateToBlackboard  →  Blackboard에 write  (publisher)
IsEnemyDetected         ←  Blackboard에서 read (subscriber)
```

### 트리 구조

```
Parallel (SuccessOnSelected: [priorities])
├── [sensor_layer] EnemyStateToBlackboard   ← 매 틱 항상 실행
└── [priorities] Selector
    ├── Sequence (적 대응)
    │   ├── IsEnemyDetected
    │   └── TriggerAlarm
    └── MoveToWaypoint
```
