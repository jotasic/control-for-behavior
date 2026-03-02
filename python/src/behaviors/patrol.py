"""순찰 시나리오: BT 노드 클래스 모음.

ROS2 pub/sub 구조를 모방한 Blackboard 패턴을 사용한다.
- EnemyStateToBlackboard : Task(센서) → Blackboard write  [pub 역할]
- IsEnemyDetected        : Blackboard read → Status 반환  [sub 역할]
- TriggerAlarm           : AlarmTask 위임 — 적 감지 시 알람
- MoveToWaypoint         : PatrolTask 위임 — 웨이포인트 순찰
"""

import py_trees

from src.tasks.base.alarm_task import AlarmTaskBase
from src.tasks.base.patrol_task import PatrolTaskBase


class EnemyStateToBlackboard(py_trees.behaviour.Behaviour):
    """데이터 수집 노드: Task에서 적 감지 상태를 읽어 Blackboard에 기록한다.

    ROS2의 ToBlackboard(topic subscriber → BB write) 역할에 해당한다.
    트리 최상단 Parallel 아래에 위치하여 매 틱 항상 실행된다.
    """

    BB_KEY = "enemy_detected"

    def __init__(self, task: PatrolTaskBase, name: str = "적 상태 → BB") -> None:
        """노드를 초기화하고 Blackboard write 권한을 등록한다.

        Args:
            task: 센서 데이터를 제공하는 순찰 태스크.
            name: 노드 표시 이름.
        """
        super().__init__(name=name)
        self.task = task
        self.blackboard = self.attach_blackboard_client(name=self.name)
        self.blackboard.register_key(self.BB_KEY, access=py_trees.common.Access.WRITE)

    def update(self) -> py_trees.common.Status:
        """Task에서 센서 값을 읽어 Blackboard에 기록한다.

        Returns:
            항상 SUCCESS (데이터 수집 노드는 실패하지 않는다).
        """
        self.blackboard.enemy_detected = self.task.is_enemy_detected()
        return py_trees.common.Status.SUCCESS


class IsEnemyDetected(py_trees.behaviour.Behaviour):
    """조건 노드: Blackboard에서 적 감지 여부를 읽어 상태를 반환한다.

    ROS2의 topic subscriber가 BB 값을 읽는 역할에 해당한다.
    Task에 직접 의존하지 않고 Blackboard를 통해 데이터를 수신한다.
    """

    BB_KEY = "enemy_detected"

    def __init__(self, name: str = "침입자 감지 확인") -> None:
        """노드를 초기화하고 Blackboard read 권한을 등록한다.

        Args:
            name: 노드 표시 이름.
        """
        super().__init__(name=name)
        self.blackboard = self.attach_blackboard_client(name=self.name)
        self.blackboard.register_key(self.BB_KEY, access=py_trees.common.Access.READ)

    def update(self) -> py_trees.common.Status:
        """Blackboard에서 적 감지 여부를 읽어 BT 상태로 반환한다.

        Returns:
            적이 감지되면 SUCCESS, 아니면 FAILURE.
        """
        if self.blackboard.enemy_detected:
            return py_trees.common.Status.SUCCESS
        return py_trees.common.Status.FAILURE


class TriggerAlarm(py_trees.behaviour.Behaviour):
    """액션 노드: AlarmTask에 알람 실행을 위임한다.

    이 노드의 역할:
    - initialise(): AlarmTask에 "N초 동안 알람 울려라" 명령
    - update(): AlarmTask에 "아직 울리고 있나?" 조회 후 BT 상태 반환
    알람의 진행과 시간 관리는 AlarmTask가 전담한다.
    """

    def __init__(self, task: AlarmTaskBase, name: str = "알람 울리기") -> None:
        """노드를 초기화한다.

        Args:
            task: 알람 로직을 담당하는 알람 태스크.
            name: 노드 표시 이름.
        """
        super().__init__(name=name)
        self.task = task

    def initialise(self) -> None:
        """Sequence가 이 노드를 처음 진입할 때 AlarmTask에 알람 시작을 명령한다."""
        self.task.start()

    def update(self) -> py_trees.common.Status:
        """AlarmTask에 활성 여부를 조회하여 BT 상태로 반환한다.

        알람 진행은 AlarmTask가 시간 기반으로 자체 관리한다.
        이 노드는 상태 조회만 담당한다.

        Returns:
            알람이 울리는 중이면 RUNNING, 종료되었으면 SUCCESS.
        """
        if self.task.is_active():
            return py_trees.common.Status.RUNNING
        return py_trees.common.Status.SUCCESS


class MoveToWaypoint(py_trees.behaviour.Behaviour):
    """액션 노드: PatrolTask에 이동을 위임하고 도착 여부로 상태를 반환한다."""

    def __init__(self, task: PatrolTaskBase, name: str = "웨이포인트 이동") -> None:
        """노드를 초기화한다.

        Args:
            task: 이동 로직을 담당하는 순찰 태스크.
            name: 노드 표시 이름.
        """
        super().__init__(name=name)
        self.task = task

    def update(self) -> py_trees.common.Status:
        """한 틱 이동을 실행하고 도착 여부를 BT 상태로 반환한다.

        Returns:
            도착하면 SUCCESS, 이동 중이면 RUNNING.
        """
        arrived = self.task.move_to_waypoint()
        pos = self.task.current_position()
        self.logger.debug(f"현재 위치: ({pos.x:.2f}, {pos.y:.2f})")
        return py_trees.common.Status.SUCCESS if arrived else py_trees.common.Status.RUNNING


def build_patrol_tree(
    patrol_task: PatrolTaskBase,
    alarm_task: AlarmTaskBase,
) -> py_trees.behaviour.Behaviour:
    """태스크를 주입받아 순찰 행동 트리를 조합하여 반환한다.

    ROS2 BT 표준 구조를 모방한다:
    - 최상단 Parallel: 센서 수집과 우선순위 로직을 매 틱 동시에 실행
    - 센서 수집 레이어: Task → Blackboard write (pub 역할)
    - 우선순위 Selector: 적 대응이 순찰보다 높은 우선순위

    트리 구조:
        Parallel (순찰 루트, synchronise=False)
        ├── EnemyStateToBlackboard      [pub: Task → BB]
        └── Selector (우선순위)
            ├── Sequence (적 대응)
            │   ├── IsEnemyDetected     [sub: BB read — 조건]
            │   └── TriggerAlarm        [action: 알람 N틱 울리기]
            └── MoveToWaypoint          [action: 적 없을 때 순찰]

    Args:
        patrol_task: 이동 상태와 로직을 담당하는 순찰 태스크.
        alarm_task: 알람 상태와 로직을 담당하는 알람 태스크.

    Returns:
        순찰 트리의 루트 노드.
    """
    # 센서 수집 레이어 (pub 역할)
    # Selector 안에 두지 않는 이유:
    # MoveToWaypoint가 RUNNING 중이면 Selector는 그 틱에서 멈추기 때문에
    # Selector 하위의 EnemyStateToBlackboard는 실행되지 않아 BB 값이 갱신되지 않는다.
    # Parallel 최상단에 두면 트리의 어느 브랜치가 실행 중이든 매 틱 항상 실행되어
    # "센서는 항상 살아있다"는 것을 구조로 보장한다. (ROS2 subscriber와 동일한 원리)
    sensor_layer = EnemyStateToBlackboard(patrol_task)

    # 적 대응 시퀀스 (높은 우선순위)
    enemy_response = py_trees.composites.Sequence(name="침입자 대응", memory=False)
    enemy_response.add_children(
        [
            IsEnemyDetected(),
            TriggerAlarm(alarm_task),
        ]
    )

    # 우선순위 Selector
    priorities = py_trees.composites.Selector(name="우선순위", memory=False)
    priorities.add_children(
        [
            enemy_response,
            MoveToWaypoint(patrol_task),
        ]
    )

    # 루트 Parallel: 센서 수집 + 우선순위 로직 동시 실행
    # SuccessOnSelected(priorities): priorities의 결과만 Parallel의 성공 조건으로 사용.
    # sensor_layer는 선택 대상에서 제외되어 매 틱 항상 실행된다.
    # SuccessOnAll을 쓰면 sensor_layer가 첫 틱에 SUCCESS 후 재실행되지 않아
    # BB 값이 갱신되지 않는 문제가 발생한다.
    root = py_trees.composites.Parallel(
        name="순찰",
        policy=py_trees.common.ParallelPolicy.SuccessOnSelected(children=[priorities]),
    )
    root.add_children([sensor_layer, priorities])

    return root
