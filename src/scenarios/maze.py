"""미로 탐색 시나리오: Pygame 미로 시뮬레이터 + 미로 탐색 트리를 조합하여 실행한다.

Pygame 창을 닫으면 BT 루프가 종료된다.
"""

import subprocess
import time
from pathlib import Path

from src.core.robot.zmq_robot import ZmqRobot
from src.core.utils.visualizer import create_snapshot_tree, print_tree
from src.trees.maze_tree import build_maze_tree

_SIM_MODULE = "src.simulators.maze_sim"


def run() -> None:
    """미로 탐색 시나리오를 실행한다.

    Pygame 미로 시뮬레이터를 별도 프로세스로 기동하고,
    ZMQ 로봇이 상태를 Blackboard에 기록하며 미로 탐색 트리를 실행한다.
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
    root = build_maze_tree(robot)

    print("=== 트리 구조 ===")
    print_tree(root)

    tree, _ = create_snapshot_tree(root)

    print("\n=== 미로 탐색 중 (Pygame 창 닫으면 종료) ===")
    try:
        while sim_proc.poll() is None:
            tree.tick()
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        robot.close()
        sim_proc.terminate()
