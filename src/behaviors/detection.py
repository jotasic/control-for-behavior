"""감지/대응 BT 노드: Blackboard에서 적 감지 상태를 읽고 알람을 제어한다.

상태(enemy_detected)는 Robot 구현체가 Blackboard에 직접 기록한다.
BT 노드는 Blackboard read와 알람 명령 전송만 담당한다.

- IsEnemyDetected : Blackboard read → Status 반환
- TriggerAlarm    : Robot에 알람 명령 전송
"""

import py_trees

from src.core.robot.robot import BB_ENEMY_DETECTED, Robot


class IsEnemyDetected(py_trees.behaviour.Behaviour):
    """조건 노드: Blackboard에서 적 감지 여부를 읽어 상태를 반환한다."""

    def __init__(self, name: str = "침입자 감지 확인") -> None:
        """노드를 초기화하고 Blackboard read 권한을 등록한다.

        Args:
            name: 노드 표시 이름.
        """
        super().__init__(name=name)
        self.blackboard = self.attach_blackboard_client(name=self.name)
        self.blackboard.register_key(BB_ENEMY_DETECTED, access=py_trees.common.Access.READ)

    def update(self) -> py_trees.common.Status:
        """Blackboard에서 적 감지 여부를 읽어 BT 상태로 반환한다.

        Returns:
            적이 감지되면 SUCCESS, 아니면 FAILURE.
        """
        if self.blackboard.enemy_detected:
            return py_trees.common.Status.SUCCESS
        return py_trees.common.Status.FAILURE


class TriggerAlarm(py_trees.behaviour.Behaviour):
    """액션 노드: 알람을 울리고 적이 사라질 때까지 RUNNING을 유지한다.

    - initialise(): 알람 시작
    - update(): RUNNING 유지
    - terminate(): 알람 중단
    """

    def __init__(self, robot: Robot, name: str = "알람 울리기") -> None:
        """노드를 초기화한다.

        Args:
            robot: 알람 명령을 전송할 로봇.
            name: 노드 표시 이름.
        """
        super().__init__(name=name)
        self.robot = robot

    def initialise(self) -> None:
        """알람을 시작한다."""
        self.robot.send_alarm("start")

    def update(self) -> py_trees.common.Status:
        """알람이 진행되는 동안 RUNNING을 유지한다.

        Returns:
            항상 RUNNING.
        """
        return py_trees.common.Status.RUNNING

    def terminate(self, new_status: py_trees.common.Status) -> None:
        """알람을 중단한다.

        Args:
            new_status: 전환되는 상태.
        """
        self.robot.send_alarm("stop")
