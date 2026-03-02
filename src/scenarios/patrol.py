"""순찰 시나리오: Pygame 순찰 시뮬레이터 + 순찰 트리를 조합하여 실행한다."""

import subprocess
import time
from pathlib import Path

from src.core.robot.zmq_robot import ZmqRobot
from src.core.utils.visualizer import create_snapshot_tree, print_tree
from src.behaviors.navigation import PatrolWaypoint
from src.trees.patrol_tree import build_patrol_tree

_SIM_MODULE = "src.simulators.patrol_sim"


def run() -> None:
    """순찰 시나리오를 실행한다.

    Pygame 순찰 시뮬레이터를 별도 프로세스로 기동하고,
    ZMQ 로봇이 상태를 Blackboard에 기록하며 순찰 트리를 실행한다.
    Pygame 창을 닫으면 BT 루프가 종료된다.
    """
    import py_trees

    py_trees.logging.level = py_trees.logging.Level.DEBUG

    root_dir = Path(__file__).parent.parent.parent
    sim_proc = subprocess.Popen(
        ["uv", "run", "python", "-m", _SIM_MODULE],
        cwd=root_dir,
    )
    time.sleep(1.0)

    robot = ZmqRobot()
    move_action = PatrolWaypoint(robot)
    root = build_patrol_tree(robot, move_action)

    print("=== 트리 구조 ===")
    print_tree(root)

    tree, _ = create_snapshot_tree(root)

    print("\n=== BT 실행 중 (Pygame 창 닫으면 종료) ===")
    try:
        while sim_proc.poll() is None:
            tree.tick()
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        robot.close()
        sim_proc.terminate()
