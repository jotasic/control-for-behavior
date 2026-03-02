"""Python 내부 ZMQ 토픽 주소 상수.

GodotBridge(허브)가 양쪽 소켓을 bind하고,
BT Task들이 connect하는 구조.

토픽 흐름:
    Bridge PUB :5557 ─상태──▶ Task SUB
    Bridge SUB :5558 ◀─명령── Task PUB
"""

# Bridge → Task: Godot에서 수신한 상태 브로드캐스트
STATE_PUB_ADDR = "tcp://*:5557"
STATE_SUB_ADDR = "tcp://localhost:5557"

# Task → Bridge: BT가 생성한 명령 수집
CMD_SUB_ADDR = "tcp://*:5558"
CMD_PUB_ADDR = "tcp://localhost:5558"
