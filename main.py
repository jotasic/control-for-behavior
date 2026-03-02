"""진입점: 시나리오 모드로 BT를 실행한다.

사용법:
    uv run python main.py --scenario patrol    # 순찰 시나리오 (Pygame)
    uv run python main.py --scenario maze      # 미로 탐색 시나리오 (Pygame)
"""

import argparse
import importlib


def main() -> None:
    """실행 시나리오를 파싱하고 해당 모드로 BT를 실행한다."""
    parser = argparse.ArgumentParser(description="Behavior Tree 실행")
    parser.add_argument(
        "--scenario",
        metavar="SCENARIO",
        required=True,
        help="실행할 시나리오 이름 (예: patrol, maze)",
    )
    args = parser.parse_args()
    module = importlib.import_module(f"src.scenarios.{args.scenario}")
    module.run()


if __name__ == "__main__":
    main()
