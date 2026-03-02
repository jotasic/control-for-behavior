# Project Context

## Goal

py-trees를 활용해 Behavior Tree(행동 트리) 개념을 학습하기 위한 프로젝트.
ROS2의 pub/sub 구조와 유사하게 설계하여, 행동 트리의 핵심 개념을 실제로 구현하고 이해하는 것이 목표.

## Tech Stack

| Category     | Tool / Library          | Notes                                    |
|--------------|-------------------------|------------------------------------------|
| Language     | Python 3.11+            |                                          |
| Package Manager | uv                   | `uv run`, `uv add` 사용                  |
| Behavior Tree | py-trees               | Blackboard, Behaviour, Tree 등 핵심 API  |
| Data Modeling | dataclasses, Pydantic  | 상황에 따라 혼용                          |
| Async        | asyncio                 | 비동기 패턴 적용                          |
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

    Args:
        None

    Returns:
        이번 틱 이후의 행동 상태.

    Raises:
        RuntimeError: 블랙보드가 초기화되지 않은 경우.
    """
```

### Testing
- 새 기능 추가 시 pytest 테스트 필수
- **테스트하기 쉬운 코드** 작성: 의존성 주입(DI), 순수 함수 선호, 전역 상태 최소화
- 테스트 파일 위치: `tests/` 디렉토리, 파일명 `test_*.py`

## Design Pattern — ROS2 pub/sub 모방

모든 시나리오는 아래 구조를 표준으로 따른다.

```
Parallel (루트, synchronise=False)
├── XxxToBlackboard     [pub] Task/센서 → Blackboard write, 항상 SUCCESS
└── Selector / Sequence [sub] Blackboard read → 행동 결정
    ├── ConditionNode       ← Blackboard read
    └── ActionNode          ← Task에 직접 위임
```

| 레이어 | 역할 | ROS2 대응 |
|--------|------|-----------|
| `XxxToBlackboard` | 센서/상태를 BB에 기록 | topic subscriber → BB write |
| `ConditionNode` | BB 값으로 분기 결정 | BB read |
| `ActionNode` | Task 메서드 호출, Status 반환 | action client |
| `Task 클래스` | 실제 상태·로직 보유 | ROS node / sensor driver |

### 파일 구조 규칙

```
src/
├── behaviors/<scenario>.py   # BT 노드 + build_<scenario>_tree()
└── tasks/<scenario>_task.py  # Task 클래스 (상태 + 로직)
```

## Commands

```bash
uv run python main.py       # 실행
uv run pytest               # 테스트
uv run mypy .               # 타입 체크
uv run black .              # 포매팅
uv run isort .              # import 정렬
uv run pylint core/         # 린트
```
