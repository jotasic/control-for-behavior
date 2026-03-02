# control_for_behavior

py-trees 기반 Behavior Tree를 Python으로 구현하고, ZeroMQ(NetMQ)를 통해 Unity 가상 환경과 연동하는 프로젝트.

Python이 두뇌(의사결정 / BT)를, Unity가 몸체(시뮬레이션 / 렌더링)를 담당한다.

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
└── unity/
    └── PatrolSimulator/            # Unity 프로젝트 (몸체)
        ├── Assets/
        │   ├── Plugins/            # NetMQ.dll, AsyncIO.dll 위치
        │   └── Scripts/
        │       ├── Network/
        │       │   ├── ZmqServer.cs        # ZMQ PUB/SUB 서버
        │       │   └── MessageProtocol.cs  # JSON 프로토콜 정의
        │       ├── Agent/
        │       │   ├── PatrolAgent.cs      # 이동 제어 + 상태 송신
        │       │   └── EnemySensor.cs      # 적 감지 센서
        │       ├── Effects/
        │       │   └── AlarmEffect.cs      # 알람 Light 점멸
        │       └── GameManager.cs          # 싱글톤 씬 매니저
        ├── Packages/
        │   ├── manifest.json
        │   └── NUGET_INSTALL_GUIDE.txt     # NetMQ 설치 안내
        └── ProjectSettings/
            └── ProjectVersion.txt          # Unity 2022.3.20f1
```

---

## ZMQ 통신 구조

```
Unity (서버 / bind)          Python (클라이언트 / connect)
─────────────────────────────────────────────────────────
PUB tcp://*:5555  ──상태──▶  SUB tcp://localhost:5555
SUB tcp://*:5556  ◀──명령──  PUB tcp://localhost:5556
```

### 메시지 포맷

**Unity → Python (상태, 포트 5555)**
```json
{"type": "state", "position": {"x": 0.0, "y": 0.0}, "enemy_detected": false, "arrived": false}
```

**Python → Unity (이동 명령, 포트 5556)**
```json
{"type": "cmd_move", "target": {"x": 3.0, "y": 0.0}}
```

**Python → Unity (알람 명령, 포트 5556)**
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

### 시뮬레이션 모드 (Unity 없이 내부 로직으로 동작 확인)

```bash
cd python
uv run python main.py
```

### Unity 연동 모드

Unity 씬을 먼저 실행한 뒤:

```bash
cd python
uv run python main.py --unity
```

---

## Unity 설정

### 1. NetMQ DLL 설치 (필수)

`unity/PatrolSimulator/Packages/NUGET_INSTALL_GUIDE.txt` 참조.

요약:

1. [NuGet Gallery - NetMQ](https://www.nuget.org/packages/NetMQ/)에서 `.nupkg` 다운로드
2. 확장자를 `.zip`으로 변경 후 압축 해제
3. `lib/netstandard2.0/NetMQ.dll` 추출
4. [NuGet Gallery - AsyncIO](https://www.nuget.org/packages/AsyncIO/)에서 동일하게 `AsyncIO.dll` 추출
5. 두 DLL을 `unity/PatrolSimulator/Assets/Plugins/`에 복사

### 2. Unity 버전

- Unity **2022.3.20f1** (LTS) 권장

### 3. 씬 구성

Unity Editor에서 새 씬을 생성하고 다음 GameObject를 추가한다:

| GameObject 이름 | 부착 컴포넌트 |
|---|---|
| `ZmqServer` | `ZmqServer` |
| `Agent` | `PatrolAgent`, `EnemySensor` |
| `AlarmLight` | `Light`, `AlarmEffect` |
| `GameManager` | `GameManager` |

### 4. 태그 설정

Edit > Project Settings > Tags and Layers에서 `Enemy` 태그를 추가한다.
`EnemySensor`의 `enemyTag` 필드가 이 태그를 사용한다.

### 5. Inspector 연결

`GameManager`의 Inspector에서 `ZmqServer`, `PatrolAgent`, `EnemySensor`, `AlarmEffect` 필드를 씬의 오브젝트에 연결한다.
연결하지 않으면 `FindObjectOfType<T>()`로 자동 탐색한다.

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
