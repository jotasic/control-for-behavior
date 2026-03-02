"""비동기 BT 틱 러너: asyncio 기반으로 BT를 일정 주기로 실행한다."""

import asyncio

import py_trees

from src.core.utils.visualizer import print_tree


async def run_bt_loop(
    tree: py_trees.trees.BehaviourTree,
    tick_hz: float = 10.0,
    print_blackboard: bool = False,
) -> None:
    """BT 틱 루프를 비동기로 실행한다.

    Ctrl+C로 중단할 수 있다.

    Args:
        tree: 실행할 행동 트리.
        tick_hz: 초당 틱 횟수.
        print_blackboard: True이면 매 틱 Blackboard 내용을 출력한다.
    """
    interval = 1.0 / tick_hz

    try:
        while True:
            print(f"\n--- Tick {tree.count + 1} ---")
            tree.tick()
            print_tree(tree.root, show_status=True)

            if print_blackboard:
                print(py_trees.display.unicode_blackboard())

            await asyncio.sleep(interval)
    except asyncio.CancelledError:
        pass
